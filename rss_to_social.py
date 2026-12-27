#!/usr/bin/env python3
"""Post new items from an RSS or Atom feed to your social accounts through Feedkeeping.

Standard library only. Settings come from environment variables:

  FEEDKEEPING_KEY      API key (required)
  FEED_URL             RSS or Atom feed (required)
  PLATFORMS            comma-separated networks, default "linkedin,x,bluesky,mastodon"
  PROFILE              Feedkeeping brand slug, default "default"
  TEMPLATE             post text, default "{title}\n\n{link}". Placeholders: {title} {link} {summary}
  MAX_POSTS            most items to post in one run, default 3 (oldest first)
  BACKFILL             on the very first run, also post the newest N items (default 0: only remember them)
  REQUIRE_APPROVAL     "true" to hold each post for approval in the dashboard
  STATE_FILE           where seen item ids are kept, default "state/seen.json"
  DRY_RUN              "true" to print what would be posted and change nothing
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

API = os.environ.get("FEEDKEEPING_API_URL", "https://feedkeeping.com/api")
ATOM = "{http://www.w3.org/2005/Atom}"


def env(name, default=None):
    v = os.environ.get(name, "").strip()
    return v if v else default


def truthy(name):
    return env(name, "").lower() in ("1", "true", "yes")


def text(el):
    return (el.text or "").strip() if el is not None else ""


def clean(s, limit=280):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[: limit - 1].rsplit(" ", 1)[0] + "…"


def read_feed(url):
    req = urllib.request.Request(url, headers={"User-Agent": "feedkeeping-rss-to-social"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    items = []
    if root.tag == f"{ATOM}feed":
        for e in root.findall(f"{ATOM}entry"):
            link = next((l.get("href") for l in e.findall(f"{ATOM}link") if l.get("rel", "alternate") == "alternate"), "")
            items.append({"id": text(e.find(f"{ATOM}id")) or link, "title": text(e.find(f"{ATOM}title")), "link": link,
                          "summary": text(e.find(f"{ATOM}summary")) or text(e.find(f"{ATOM}content"))})
    else:
        for e in root.iter("item"):
            link = text(e.find("link"))
            items.append({"id": text(e.find("guid")) or link, "title": text(e.find("title")), "link": link,
                          "summary": text(e.find("description"))})
    return [i for i in items if i["id"]]  # feeds list newest first


def publish(caption, platforms, profile, require_approval):
    body = {"caption": caption, "platforms": platforms, "profile": profile}
    if require_approval:
        body["require_approval"] = True
    req = urllib.request.Request(f"{API}/v1/posts", data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {env('FEEDKEEPING_KEY')}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        err = json.load(e).get("error", {})
        raise RuntimeError(f"{e.code} {err.get('code')}: {err.get('message')}") from None


def main():
    feed = env("FEED_URL")
    if not feed or not env("FEEDKEEPING_KEY"):
        sys.exit("Set FEED_URL and FEEDKEEPING_KEY.")
    platforms = [p.strip() for p in env("PLATFORMS", "linkedin,x,bluesky,mastodon").split(",") if p.strip()]
    template = env("TEMPLATE", "{title}\n\n{link}").replace("\\n", "\n")
    state_file = env("STATE_FILE", "state/seen.json")
    dry = truthy("DRY_RUN")

    first_run = not os.path.exists(state_file)
    seen = set() if first_run else set(json.load(open(state_file)))
    items = read_feed(feed)
    new = [i for i in items if i["id"] not in seen]

    if first_run:
        backfill = int(env("BACKFILL", "0"))
        print(f"First run: remembering {len(items)} item(s) already in the feed" + (f", posting the newest {backfill}" if backfill else ""))
        to_post = new[:backfill]
        seen |= {i["id"] for i in new[backfill:]}
    else:
        to_post = new
    to_post = list(reversed(to_post))[: int(env("MAX_POSTS", "3"))]  # oldest first

    failed = False
    for item in to_post:
        caption = template.format(title=clean(item["title"], 200), link=item["link"], summary=clean(item["summary"]))
        if dry:
            print(f"[dry run] would post to {', '.join(platforms)}:\n{caption}\n")
            continue
        try:
            post = publish(caption, platforms, env("PROFILE", "default"), truthy("REQUIRE_APPROVAL"))
        except RuntimeError as e:
            print(f"✗ {item['title']}: {e}")
            failed = True
            continue  # not marked as seen, so the next run tries again
        seen.add(item["id"])
        if "approval_id" in post:
            print(f"… {item['title']}: waiting for approval ({post['approval_id']})")
        else:
            print(f"✓ {item['title']}: {post['status']}")
            for network, r in post.get("results", {}).items():
                print(f"    {network:<9} {r['url'] or r['error'] or r['status']}")

    if not to_post:
        print("Nothing new.")
    if not dry:
        os.makedirs(os.path.dirname(state_file) or ".", exist_ok=True)
        with open(state_file, "w") as f:
            json.dump(sorted(seen), f, indent=0)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
