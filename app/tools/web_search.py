"""
Stealth web research tool for autonomous agents.

Features:
- DuckDuckGo search (no API key required)
- Rotating user agents, referers, and random delays
- Rate limiting per agent cycle
- Optional Chrome browser for JavaScript-heavy pages (via Selenium)
- Automatic fallback to requests if Selenium is not installed
- No domain restrictions — can access any URL found through search
- Stealth Chrome: disables automation flags, rotates user agents, mimics human behavior
"""

import random
import time
import urllib.parse
import re
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MAX_CONTENT_LENGTH = 2000           # characters per page
MAX_SEARCHES_PER_CYCLE = 5          # DuckDuckGo searches per agent cycle
MAX_PAGE_FETCHES_PER_CYCLE = 10     # total pages to fetch per cycle
REQUEST_DELAY = (0.5, 1.5)          # seconds between requests
CHROME_DELAY = (1.0, 2.0)           # seconds to wait after Chrome page load

# Rotating user agents for stealth
USER_AGENTS = [
    # Chrome 125 on Windows 10
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    # Safari 17.4 on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    # Firefox 126 on Linux
    "Mozilla/5.0 (X11; Linux x86_64; rv:126.0) Gecko/20100101 Firefox/126.0",
    # Edge on Windows 11
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
    # Chrome on Android
    "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.33 Mobile Safari/537.36",
]

# Common referers to appear legitimate
REFERERS = [
    "https://www.google.com/",
    "https://duckduckgo.com/",
    "https://www.bing.com/",
    None,  # no referer
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _stealth_headers(referer: str = None) -> Dict[str, str]:
    """Build HTTP headers that look like a real browser."""
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "cross-site",
        "Cache-Control": "max-age=0",
    }
    if referer:
        headers["Referer"] = referer
    return headers


def _extract_text(html: str) -> str:
    """Extract readable text from HTML, stripping scripts and styles."""
    # Remove script and style content entirely
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove HTML comments
    html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
    # Parse with BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    # Remove hidden elements
    for hidden in soup.select('[style*="display:none"], [style*="display: none"], .hidden, [hidden]'):
        hidden.decompose()
    # Get visible text
    text = soup.get_text(separator=" ", strip=True)
    # Collapse multiple whitespace characters
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:MAX_CONTENT_LENGTH]


# ---------------------------------------------------------------------------
# Chrome Browser Helper (Optional Selenium)
# ---------------------------------------------------------------------------

def _chrome_fetch(url: str) -> Optional[str]:
    """
    Fetch a page using a real Chrome browser for maximum stealth.
    Requires: pip install selenium
    Also requires chromedriver in PATH or specified location.

    Returns None if Selenium is not installed or Chrome fails.
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
    except ImportError:
        return None  # Selenium not installed, fall back to requests

    options = Options()

    # ---- Stealth settings ----
    options.add_argument("--headless=new")           # invisible browser
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-sync")
    options.add_argument("--disable-translate")
    options.add_argument("--disable-default-apps")
    options.add_argument("--mute-audio")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")
    options.add_argument(f"user-agent={random.choice(USER_AGENTS)}")

    # ---- Evade detection ----
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # ---- Window size (randomized to appear human) ----
    width = random.randint(1200, 1920)
    height = random.randint(800, 1080)
    options.add_argument(f"--window-size={width},{height}")

    try:
        driver = webdriver.Chrome(options=options)

        # Execute stealth JavaScript to hide webdriver property
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        # Override permissions to appear normal
        driver.execute_script(
            "const originalQuery = window.navigator.permissions.query;"
            "window.navigator.permissions.query = (parameters) => ("
            "  parameters.name === 'notifications' ? "
            "  Promise.resolve({state: Notification.permission}) : "
            "  originalQuery(parameters)"
            ");"
        )
        # Fake plugins length (real Chrome has plugins)
        driver.execute_script(
            "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});"
        )
        # Fake languages
        driver.execute_script(
            "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});"
        )

        # Navigate to URL
        driver.get(url)

        # Mimic human reading time
        time.sleep(random.uniform(*CHROME_DELAY))

        # Scroll down slightly (human behavior)
        driver.execute_script(f"window.scrollBy(0, {random.randint(100, 500)});")
        time.sleep(random.uniform(0.5, 1.0))

        # Get page content
        html = driver.page_source
        driver.quit()
        return html

    except (ValueError, ConnectionError, TimeoutError) as e:
        print(f"[WebSearch] Chrome fetch failed: {e}")
        return None


# ---------------------------------------------------------------------------
# WebSearchTool Class
# ---------------------------------------------------------------------------

class WebSearchTool:
    """
    Stealth web research tool for CrewAI agents.

    Usage in agent:
        tool = WebSearchTool()
        results = tool.search("latest Python 3.13 features")
        content = tool.fetch_page("https://docs.python.org/3/whatsnew/3.13.html")

    All searches go through DuckDuckGo. Page fetches can use Chrome
    for JavaScript-heavy sites. No domain restrictions.
    """

    def __init__(self):
        self.session = requests.Session()
        self._search_count = 0
        self._fetch_count = 0
        self._cycle_id = None

    def reset_counter(self, cycle_id: str = None):
        """Reset rate limit counters for a new agent cycle."""
        self._search_count = 0
        self._fetch_count = 0
        self._cycle_id = cycle_id

    # -----------------------------------------------------------------------
    # DuckDuckGo Search
    # -----------------------------------------------------------------------

    def search(self, query: str, num_results: int = 3) -> List[Dict[str, str]]:
        """
        Search DuckDuckGo and return list of {title, url, snippet}.

        Args:
            query: Search query string
            num_results: Number of results to return (max)

        Returns:
            List of dicts with title, url, and snippet keys
        """
        if self._search_count >= MAX_SEARCHES_PER_CYCLE:
            print(f"[WebSearch] Search rate limit reached ({MAX_SEARCHES_PER_CYCLE}/cycle).")
            return []

        self._search_count += 1
        # Random delay to avoid detection
        time.sleep(random.uniform(*REQUEST_DELAY))

        url = "https://html.duckduckgo.com/html/"
        data = {"q": query}
        headers = _stealth_headers(referer=random.choice(REFERERS))

        try:
            resp = self.session.post(url, data=data, headers=headers, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            results = []
            for item in soup.select(".result")[:num_results]:
                title_el = item.select_one(".result__title")
                link_el = item.select_one(".result__url")
                snippet_el = item.select_one(".result__snippet")
                if title_el and link_el:
                    # Clean up the URL (DuckDuckGo wraps in redirect)
                    raw_url = link_el.get_text(strip=True)
                    results.append({
                        "title": title_el.get_text(strip=True),
                        "url": raw_url,
                        "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                    })
            return results
        except (ValueError, ConnectionError, TimeoutError) as e:
            print(f"[WebSearch] Search failed: {e}")
            return []

    # -----------------------------------------------------------------------
    # Page Fetching
    # -----------------------------------------------------------------------

    def fetch_page(self, url: str, use_chrome: bool = False) -> Optional[str]:
        """
        Fetch and extract readable text from a URL.

        Args:
            url: The URL to fetch
            use_chrome: If True, attempts to use system Chrome browser (selenium required).
                        Falls back to plain HTTP requests if Chrome is unavailable.

        Returns:
            Extracted text content (max 2000 chars), or None on failure.
        """
        if self._fetch_count >= MAX_PAGE_FETCHES_PER_CYCLE:
            print(f"[WebSearch] Fetch rate limit reached ({MAX_PAGE_FETCHES_PER_CYCLE}/cycle).")
            return None

        self._fetch_count += 1
        time.sleep(random.uniform(*REQUEST_DELAY))
        html = None

        # ---- Chrome attempt (if requested) ----
        if use_chrome:
            html = _chrome_fetch(url)
            if html:
                return _extract_text(html)
            print("[WebSearch] Chrome fetch failed or unavailable, falling back to requests...")

        # ---- Fallback: plain HTTP request ----
        try:
            resp = self.session.get(
                url,
                headers=_stealth_headers(referer=random.choice(REFERERS)),
                timeout=10,
                allow_redirects=True
            )
            resp.raise_for_status()
            html = resp.text
            return _extract_text(html)
        except requests.exceptions.Timeout:
            print(f"[WebSearch] Timeout fetching {url}")
            return None
        except requests.exceptions.ConnectionError:
            print(f"[WebSearch] Connection error for {url}")
            return None
        except requests.exceptions.HTTPError as e:
            print(f"[WebSearch] HTTP {e.response.status_code} for {url}")
            return None
        except (ValueError, ConnectionError, TimeoutError) as e:
            print(f"[WebSearch] Request failed for {url}: {e}")
            return None

    # -----------------------------------------------------------------------
    # Convenience: search and fetch first result
    # -----------------------------------------------------------------------

    def search_and_fetch(self, query: str, use_chrome: bool = False) -> Optional[str]:
        """
        Search for a query and automatically fetch the first result.
        Useful for quick fact-checking or documentation lookup.

        Args:
            query: Search query
            use_chrome: Whether to use Chrome for the fetch

        Returns:
            Extracted text from the first search result, or None
        """
        results = self.search(query, num_results=1)
        if not results:
            return None
        return self.fetch_page(results[0]["url"], use_chrome=use_chrome)
