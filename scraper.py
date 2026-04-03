"""
scraper.py

Scrapes the Billboard year-end Hot 100 chart page for a given year
and returns a list of song title strings.
"""

import logging
from typing import Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BILLBOARD_URL_TEMPLATE = (
    "https://www.billboard.com/charts/year-end/{year}/hot-100-songs/"
)
REQUEST_TIMEOUT = 15  # seconds
EXPECTED_SONG_COUNT = 100


def scrape_song_titles(year: str) -> list[str]:
    """Fetch and parse the Billboard year-end Hot 100 for the given year.

    Performs an HTTP GET to Billboard, parses the HTML with BeautifulSoup,
    and extracts song title strings. Logs a warning if fewer than
    EXPECTED_SONG_COUNT titles are found, as that usually indicates a
    page structure change.

    Args:
        year: Four-digit year string, e.g. "1999".

    Returns:
        A list of song title strings (may be shorter than 100 if the page
        structure has changed or some entries lack the expected tag).

    Raises:
        requests.exceptions.ConnectionError: If the host is unreachable.
        requests.exceptions.Timeout: If the server takes too long to respond.
        requests.exceptions.HTTPError: If Billboard returns a non-2xx status.
    """
    url = BILLBOARD_URL_TEMPLATE.format(year=year)
    logger.info("Fetching Billboard chart: %s", url)

    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        logger.error("Request timed out after %ds: %s", REQUEST_TIMEOUT, url)
        raise
    except requests.exceptions.ConnectionError as exc:
        logger.error("Connection error reaching Billboard: %s", exc)
        raise
    except requests.exceptions.HTTPError as exc:
        logger.error(
            "Billboard returned HTTP %d for %s", response.status_code, url
        )
        raise

    titles = _parse_titles(response.text, year)

    if len(titles) < EXPECTED_SONG_COUNT:
        logger.warning(
            "Expected %d songs but found %d. "
            "Billboard's page structure may have changed.",
            EXPECTED_SONG_COUNT,
            len(titles),
        )
    else:
        logger.info("Scraped %d song titles for %s.", len(titles), year)

    return titles


def _parse_titles(html: str, year: str) -> list[str]:
    """Parse song titles from raw Billboard HTML.

    Tries the primary CSS selector first; falls back to a secondary
    selector if the first yields nothing. Both are logged at DEBUG
    level so structure changes are easy to diagnose.

    Args:
        html: Raw HTML string from the Billboard page.
        year: The year being scraped (used only for log messages).

    Returns:
        A list of stripped song title strings, up to 100 entries.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Primary selector — matches the <h3 id="title-of-a-story"> pattern
    # used by Billboard's chart pages as of mid-2023.
    elements = soup.find_all(name="h3", id="title-of-a-story")
    logger.debug(
        "Primary selector (h3#title-of-a-story) found %d elements for %s.",
        len(elements),
        year,
    )

    if not elements:
        # Fallback: try the chart-results-list li > ul > li > h3 pattern
        # used on some archived / redesigned pages.
        elements = soup.select("li.o-chart-results-list__item h3")
        logger.debug(
            "Fallback selector found %d elements for %s.",
            len(elements),
            year,
        )

    titles = [el.get_text(strip=True) for el in elements]
    return titles[:EXPECTED_SONG_COUNT]
