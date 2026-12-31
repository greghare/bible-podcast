# Bible Podcast

Generates a podcast feed with a new reading from the ESV Bible each day

## 1. Deploying

The `Dockerfile` runs nginx on port 80 and rebuilds the feed shortly after midnight (America/New_York) each day. Deploy it with Coolify (or any Docker host).

## 2. Configuration

- Create an API account and an application at https://api.esv.org/account/create-application/ (must wait for approval)
- Set these environment variables on the container:
  - `ESV_API_KEY` (required)
  - `BASE_URL` (default `https://bible-podcast.greghare.me`)
  - `PODCAST_TIMEZONE` (default `America/New_York`)

The feed is served at `/feed.rss`. Until the API key is set, only the home page is served. Restart the container after setting it.

## 3. Running locally

```
pip install -r requirements.txt
ESV_API_KEY=yourApiKey python bible-podcast.py
```

The output is written to `public/`.

## Other notes...

The files in the "util" directory are used to generate the reading_plan.json file. This only needs to be run once to regenerate the reading plan for the year.
These scripts are rough around the edges, and could use some cleaning up, but were they get the job done.

The ESV API terms do not allow locally storing more than 500 consecutive verses at a time, which is why the script caps this at 500 verses.
