# billboard-to-spotify

A Python CLI tool that takes a year as input, scrapes the Billboard
year-end Hot 100 chart for that year via BeautifulSoup, authenticates
with Spotify using OAuth2, searches for each song, and assembles a
private Spotify playlist — all in under 200 lines of well-structured,
logged Python.

---

## What

Enter a year (e.g. `1994`) and the script:

1. Fetches `https://www.billboard.com/charts/year-end/{year}/hot-100-songs/`
2. Parses song titles from the page HTML using `BeautifulSoup`
3. Authenticates with the Spotify Web API via `spotipy.SpotifyOAuth`
4. Searches Spotify for each title (`track:{title} year:{year}`)
5. Collects found URIs; skips songs that don't exist on Spotify
6. Creates a new private playlist named `{year} Billboard Hot 100`
7. Adds all found tracks to that playlist in a single batch call

Songs not found on Spotify are logged individually — you get a clear
report of what made it in and what didn't.

---

## Why

Nostalgia trips are more fun with a playlist. But this project isn't
just about music — it demonstrates the full pipeline of a real-world
data task: scraping an HTML page, authenticating with a third-party
OAuth2 API, mapping scraped strings to API resources, and handling the
inevitable gaps (not every song ever charted is on Spotify).

---

## Skills Showcased

| Skill | Where |
|---|---|
| HTML scraping (`requests` + `BeautifulSoup`) | `scraper.py` — `scrape_song_titles()` |
| OAuth2 flow with token caching (`spotipy`) | `spotify_client.py` — `build_spotify_client()` |
| REST API search + pagination awareness | `spotify_client.py` — `search_track_uri()` |
| Batch API writes | `spotify_client.py` — `add_tracks_to_playlist()` |
| Network error handling (timeouts, HTTP errors) | `scraper.py` |
| Missing-resource graceful degradation | `spotify_client.py` — `search_track_uri()` |
| Structured logging | throughout |
| Env-var credential management | `.env` + `python-dotenv` |

---

## How to Run

### Prerequisites

- Python 3.10+
- A **Spotify Developer** account with a registered app:
  1. Go to https://developer.spotify.com/dashboard
  2. Create an app, set Redirect URI to `http://localhost:8888/callback`
  3. Copy Client ID and Client Secret

### Setup

```bash
git clone https://github.com/JherrerasPY/billboard-to-spotify.git
cd billboard-to-spotify
pip install -r requirements.txt
cp .env.example .env          # then fill in Spotify credentials
```

Edit `.env`:

```
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://localhost:8888/callback
```

### Run

```bash
python main.py
```

The first run opens a browser for Spotify OAuth consent. After you
approve, the token is cached in `.cache` (gitignored) for subsequent
runs.

---

## Key Learnings

**BeautifulSoup selectors are fragile against site redesigns:** The
Billboard HTML structure has changed over the years. The scraper uses
a CSS selector approach with a fallback, and clearly logs when the
expected element count looks wrong — making it obvious when the site
has been updated rather than silently producing an empty playlist.

**OAuth2 token caching with `spotipy`:** `SpotifyOAuth` writes a
`.cache` file after the first browser auth. On subsequent runs no
browser is needed — the library refreshes the token automatically.
Understanding this lifecycle is essential for scripts meant to run
repeatedly.

**Batch vs loop for API writes:** Spotify's `playlist_add_items`
accepts up to 100 URIs per call. Adding tracks in one batch (or
chunked batches of 100) is dramatically faster than one call per song
and avoids hitting rate limits from 100 serial requests.

**Not-found is not an error:** Approximately 5–15% of charted songs
from older years are missing from Spotify. Treating a zero-result
search as a recoverable logged warning (not a crash) is the correct
design — the playlist still gets created with everything that is found.

---

## Next Steps

- Add a `--artist` flag so the search query also includes the artist name
  for higher match accuracy on songs with generic titles
- Chunk large track lists into batches of 100 to handle hypothetical
  multi-chart scenarios
- Write a `pytest` suite using `unittest.mock` to patch `requests.get`
  and `spotipy.Spotify` so the scraper and API logic can be tested
  without live network calls
- Export an unmatched-songs report to `unmatched_{year}.txt` so the
  user can manually add edge cases

---

## Source

This project was built as part of the **100 Days of Python** learning journey
(Days 45–46: Web Scraping + API Integration). See the full course at:
https://github.com/JherrerasPY/100-Days-Python
