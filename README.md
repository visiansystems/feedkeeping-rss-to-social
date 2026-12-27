# RSS to social

Post every new article from your blog's RSS or Atom feed to LinkedIn, X, Bluesky, Mastodon or any other network [Feedkeeping](https://feedkeeping.com) supports. It runs as a scheduled GitHub Action, so there is no server to keep running.

```
How we cut our build time in half

https://example.com/blog/build-time
```

One Python file and one workflow, standard library only.

## Set it up (5 minutes)

1. Click **Use this template** (or fork) to get your own copy of this repo.
2. Sign up at [feedkeeping.com](https://feedkeeping.com) (free plan: 2 brands, 10 posts a month), connect the accounts you want to post to, and create an API key under **Agents and API**.
3. In your repo, go to **Settings → Secrets and variables → Actions**:
   - **Secret** `FEEDKEEPING_KEY`: your API key.
   - **Variable** `FEED_URL`: your feed, e.g. `https://example.com/rss.xml`.
   - **Variable** `PLATFORMS` (optional): e.g. `linkedin,x,bluesky,mastodon` (the default).
4. Open **Actions → RSS to social → Run workflow** once.

The first run only remembers what is already in the feed, so your back catalogue isn't posted all at once. From then on, the workflow checks every hour and posts each new item once. What it has posted is kept in `state/seen.json`, which the workflow commits back to the repo.

## Options

All optional, set as repository variables:

| Variable | Default | |
|---|---|---|
| `PLATFORMS` | `linkedin,x,bluesky,mastodon` | Networks to post to: `linkedin`, `x`, `bluesky`, `mastodon`, `telegram`, `discord`, `slack`, `devto` (`threads` and `facebook` are waiting for the networks' approval, so most accounts can't connect them yet) |
| `TEMPLATE` | `{title}\n\n{link}` | The post text. Placeholders: `{title}`, `{link}`, `{summary}` (HTML stripped, up to 280 characters). |
| `PROFILE` | `default` | Which Feedkeeping brand posts it. |
| `REQUIRE_APPROVAL` | off | `true` holds each post in your Feedkeeping dashboard until you approve it. |

When running it by hand you can also set `MAX_POSTS` (most posts per run, default 3), `BACKFILL` (on the first run, also post the newest N items) and `DRY_RUN=true` (print what would be posted, change nothing).

To change how often it runs, edit the `cron` line in [.github/workflows/rss-to-social.yml](.github/workflows/rss-to-social.yml).

## Run it locally

```bash
export FEEDKEEPING_KEY=fk_live_...
export FEED_URL=https://example.com/rss.xml
DRY_RUN=true python3 rss_to_social.py   # see what it would post
python3 rss_to_social.py
```

## How it works

It reads the feed, finds items whose id (`<guid>` or Atom `<id>`) it hasn't seen, and sends each to the Feedkeeping API:

```bash
curl -X POST https://feedkeeping.com/api/v1/posts \
  -H "Authorization: Bearer $FEEDKEEPING_KEY" \
  -H "Content-Type: application/json" \
  -d '{"caption": "How we cut our build time in half\n\nhttps://…", "platforms": ["linkedin", "x", "bluesky", "mastodon"]}'
```

If a post fails, the item isn't marked as seen, so the next run tries again, and the run is marked as failed so you notice.

## More

- [feedkeeping-examples](https://github.com/visiansystems/feedkeeping-examples): the API in curl, Node, Python, PHP, Go and Ruby
- [feedkeeping-release-announcer](https://github.com/visiansystems/feedkeeping-release-announcer): announce GitHub releases on social media
- [feedkeeping-bulk-scheduler](https://github.com/visiansystems/feedkeeping-bulk-scheduler): schedule a folder of videos from a spreadsheet
- [API docs](https://feedkeeping.com/docs) · support@feedkeeping.com

MIT licensed. Feedkeeping is a hosted service by Visian Systems Ltd.
