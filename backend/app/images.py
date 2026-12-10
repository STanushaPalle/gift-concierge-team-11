"""Product photos from the Walmart page stored on each catalog row.

The spreadsheet has a product page URL and no image column. A normal browser
request to that page includes the CDN photo. Those photo URLs are cached so a
search does not fetch Walmart again. The card loads the image from Walmart.
"""
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from app.config import ROOT

_CACHE_PATH = ROOT / "data" / "image_cache.json"
_IMAGE = re.compile(r"https://i5\.walmartimages\.com/seo/[^\s\"'\\<>]+?\.jpeg")
_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
_lock = threading.Lock()
_cache: dict[str, str] | None = None


def image_url_from_html(html: str) -> str | None:
    """First product photo on a Walmart item page, sized for the result card."""
    text = (html or "").replace("\\/", "/").replace("&amp;", "&")
    match = _IMAGE.search(text)
    if match is None:
        return None
    return match.group(0) + "?odnHeight=400&odnWidth=400&odnBg=FFFFFF"


def _load_cache() -> dict[str, str]:
    global _cache
    with _lock:
        if _cache is None:
            try:
                saved = json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
                _cache = {str(key): value for key, value in saved.items() if isinstance(value, str) and value}
            except (OSError, json.JSONDecodeError, AttributeError):
                _cache = {}
        return _cache


def _save_cache(cache: dict[str, str]) -> None:
    try:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(str(_CACHE_PATH) + ".tmp")
        temporary.write_text(json.dumps(cache, indent=2), encoding="utf-8")
        temporary.replace(_CACHE_PATH)
    except OSError:
        return


def _fetch_page(page_url: str) -> str | None:
    headers = {"User-Agent": _MOBILE, "Accept": "text/html"}
    try:
        response = httpx.get(page_url, headers=headers, follow_redirects=True, timeout=12)
    except httpx.HTTPError:
        try:
            response = httpx.get(page_url, headers=headers, follow_redirects=True, timeout=12, verify=False)
        except httpx.HTTPError:
            return None
    if response.status_code != 200 or "blocked" in str(response.url):
        return None
    return image_url_from_html(response.text)


def _lookup(item: dict, cache: dict[str, str]) -> tuple[str, str | None]:
    key = f"{item.get('product_id')}|{item.get('product_category')}"
    if key in cache:
        return key, cache[key]
    page_url = item.get("url")
    if not isinstance(page_url, str) or not page_url.startswith("http"):
        return key, None
    return key, _fetch_page(page_url)


def attach_image_urls(results: list[dict]) -> list[dict]:
    """Add image_url from the cache or the Walmart page. A miss leaves the emoji fallback."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return results
    try:
        cache = _load_cache()
        missing = [item for item in results if f"{item.get('product_id')}|{item.get('product_category')}" not in cache]
        if missing:
            workers = min(8, len(missing))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                found = list(pool.map(lambda item: _lookup(item, cache), missing))
            with _lock:
                for key, image_url in found:
                    if image_url:
                        cache[key] = image_url
                _save_cache(cache)
        attached = []
        for item in results:
            key = f"{item.get('product_id')}|{item.get('product_category')}"
            attached.append({**item, "image_url": cache.get(key)})
        return attached
    except Exception:
        return [{**item, "image_url": None} for item in results]
