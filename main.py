"""
main.py

Entry point for the billboard-to-spotify tool.

Usage:
    python main.py

Prompts for a year, scrapes Billboard, authenticates with Spotify,
and creates a private playlist of found tracks.
"""

import logging
import os
import sys
from typing import Optional

from dotenv import load_dotenv

from scraper import scrape_song_titles
from spotify_client import (
    add_tracks_to_playlist,
    build_spotify_client,
    create_playlist,
    search_track_uri,
)

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_year_from_user() -> str:
    """Prompt the user for a four-digit year and validate the input.

    Returns:
        A validated four-digit year string (e.g. "1999").
    """
    while True:
        raw = input("Which year's Billboard Hot 100 do you want? (e.g. 1999): ").strip()
        if raw.isdigit() and len(raw) == 4 and 1958 <= int(raw) <= 2024:
            return raw
        print(
            "Please enter a valid year between 1958 (first Billboard Hot 100) "
            "and 2024."
        )


def load_credentials() -> tuple[str, str, str]:
    """Load and validate Spotify credentials from environment variables.

    Returns:
        A tuple of (client_id, client_secret, redirect_uri).

    Raises:
        SystemExit: If any required environment variable is missing.
    """
    load_dotenv()
    client_id: Optional[str] = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret: Optional[str] = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri: Optional[str] = os.getenv("SPOTIFY_REDIRECT_URI")

    missing = [
        name
        for name, val in [
            ("SPOTIFY_CLIENT_ID", client_id),
            ("SPOTIFY_CLIENT_SECRET", client_secret),
            ("SPOTIFY_REDIRECT_URI", redirect_uri),
        ]
        if not val
    ]

    if missing:
        logger.error(
            "Missing required environment variable(s): %s. "
            "Copy .env.example to .env and fill in your Spotify app credentials.",
            ", ".join(missing),
        )
        sys.exit(1)

    return client_id, client_secret, redirect_uri  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------


def main() -> None:
    """Orchestrate the full Billboard-to-Spotify pipeline.

    Steps:
      1. Read credentials from environment.
      2. Prompt user for a year.
      3. Scrape Billboard for that year's chart.
      4. Authenticate with Spotify.
      5. Search each song and collect found URIs.
      6. Create a new private playlist.
      7. Populate the playlist with found tracks.
      8. Log a final summary.
    """
    client_id, client_secret, redirect_uri = load_credentials()
    year = get_year_from_user()

    # --- Scrape ---
    try:
        song_titles = scrape_song_titles(year)
    except Exception as exc:
        logger.error("Scraping failed: %s", exc)
        sys.exit(1)

    if not song_titles:
        logger.error(
            "No song titles found for %s. The page structure may have changed "
            "or the year predates Billboard's digital archive.",
            year,
        )
        sys.exit(1)

    # --- Authenticate ---
    try:
        sp = build_spotify_client(client_id, client_secret, redirect_uri)
        user_id: str = sp.current_user()["id"]
        logger.info("Logged in as Spotify user: %s", user_id)
    except Exception as exc:
        logger.error("Spotify authentication failed: %s", exc)
        sys.exit(1)

    # --- Search ---
    track_uris: list[str] = []
    not_found: list[str] = []

    for title in song_titles:
        uri = search_track_uri(sp, title, year)
        if uri:
            track_uris.append(uri)
        else:
            not_found.append(title)

    logger.info(
        "Search complete. Found: %d / %d. Not found: %d.",
        len(track_uris),
        len(song_titles),
        len(not_found),
    )

    # --- Create playlist ---
    try:
        playlist_id = create_playlist(sp, user_id, year)
    except Exception as exc:
        logger.error("Playlist creation failed: %s", exc)
        sys.exit(1)

    # --- Populate playlist ---
    try:
        add_tracks_to_playlist(sp, playlist_id, track_uris)
    except Exception as exc:
        logger.error("Failed to add tracks to playlist: %s", exc)
        sys.exit(1)

    # --- Summary ---
    logger.info("=" * 60)
    logger.info("Playlist created: %s Billboard Hot 100", year)
    logger.info("Tracks added:     %d", len(track_uris))
    logger.info("Not found:        %d", len(not_found))
    if not_found:
        logger.info("Missing titles:")
        for title in not_found:
            logger.info("  - %s", title)
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
