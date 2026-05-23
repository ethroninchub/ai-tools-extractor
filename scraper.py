import re
import time
import requests
from bs4 import BeautifulSoup

TARGET_URL = "https://www.aixploria.com/en/ultimate-list-ai/"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

_PRICING_MAP = {
    "Freemium": "Freemium",
    "Payant": "Paid",
    "Gratuit": "Free",
}

_NAV_URL_FRAGMENTS = (
    "/ultimate-list-ai/",
    "/categories-ai/",
    "/tutorials-video-ai",
    "/last-ai/",
    "/free-ai/",
    "/ai-news-today/",
    "/bonus-extras-ai/",
    "/add-ai/",
    "/category/",
    "/tag/",
    "/page/",
)

_AIXPLORIA_BASE = "https://www.aixploria.com"


def fetch_html(url: str = TARGET_URL) -> str:
    response = requests.get(url, headers=_HEADERS, timeout=30)
    response.raise_for_status()
    return response.text


def _follow_redirect(url: str) -> str:
    """Follow a redirect and return the final destination URL."""
    try:
        response = requests.head(url, headers=_HEADERS, timeout=10, allow_redirects=True)
        final = response.url
        # HEAD sometimes blocked — fall back to GET
        if final == url:
            response = requests.get(url, headers=_HEADERS, timeout=10, allow_redirects=True)
            final = response.url
        return final
    except Exception:
        return url


def _pricing_from_li(li) -> str:
    img = li.find("img", src=lambda s: s and "links-ai-" in s)
    if img:
        src = img.get("src", "")
        for key, label in _PRICING_MAP.items():
            if key in src:
                return label
    return ""


def _clean_name(raw: str) -> str:
    raw = re.sub(r"[★✦⭐\*]+\s*Featured Tool\s*[★✦⭐\*]+\s*", "", raw, flags=re.IGNORECASE)
    if "→" in raw:
        raw = raw.split("→")[0]
    return raw.strip()


def _is_nav_url(url: str) -> bool:
    return any(frag in url for frag in _NAV_URL_FRAGMENTS)


def _fetch_tool_details(detail_url: str) -> dict:
    """Visit an individual tool page and return description, category, and real tool URL."""
    result = {"description": "", "use_case": "", "source_url": detail_url}
    try:
        html = fetch_html(detail_url)
        soup = BeautifulSoup(html, "lxml")

        # Description: og:description / meta description (same source as data-title on listing cards)
        og_desc = soup.find("meta", property="og:description")
        if og_desc and og_desc.get("content", "").strip():
            result["description"] = og_desc["content"].strip()
        else:
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc and meta_desc.get("content", "").strip():
                result["description"] = meta_desc["content"].strip()
            else:
                # Fallback: <p> tag wrapped in « » quote marks
                for p in soup.find_all("p"):
                    text = p.get_text(strip=True)
                    if text.startswith("«") or ("«" in text and "»" in text):
                        result["description"] = text.strip("« »").strip()
                        break

        # Category: first <a> linking to /en/category/ that isn't the "Latest AI" tag
        for cat_link in soup.find_all("a", href=lambda h: h and "/en/category/" in h):
            if "last-ai" not in cat_link.get("href", ""):
                result["use_case"] = cat_link.get_text(strip=True).lstrip("#").strip()
                break

        # Real tool URL: <a> whose title contains a URL (format: "✔️ https://...")
        visit_link = soup.find("a", attrs={"title": re.compile(r"https?://")})
        if visit_link:
            href = visit_link.get("href", "").strip()
            if href:
                # /out/ links are redirects — follow them to get the real URL
                if "/out/" in href:
                    href = _follow_redirect(href)
                if href and _AIXPLORIA_BASE not in href:
                    result["source_url"] = href
        else:
            # Fallback: first external <a href> that isn't a known noise domain
            _noise = ("google.", "facebook.", "twitter.", "youtube.", "linkedin.", "instagram.")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "/out/" in href:
                    href = _follow_redirect(href)
                if href.startswith("http") and _AIXPLORIA_BASE not in href:
                    if not any(x in href for x in _noise):
                        result["source_url"] = href
                        break

    except Exception as e:
        print(f"  Warning: could not fetch details from {detail_url}: {e}")

    return result


def _find_latest_ul(soup: BeautifulSoup):
    anchor = soup.find("a", href=lambda h: h and "last-ai-en" in h)
    if not anchor:
        anchor = soup.find("a", string=lambda t: t and "latest ai" in t.lower())

    if anchor:
        ul = anchor.find_next("ul")
        if ul:
            return ul

    for div in soup.find_all("div"):
        classes = " ".join(div.get("class", [])).lower()
        if "latest" in classes:
            ul = div.find("ul")
            if ul and len(ul.find_all("li")) >= 3:
                return ul

    return None


def extract_latest_tools(html: str, max_tools: int = 20) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")

    ul = _find_latest_ul(soup)
    li_items = ul.find_all("li") if ul else []

    tools: list[dict] = []
    seen: set[str] = set()

    for li in li_items:
        a_tag = li.find("a")
        if not a_tag:
            continue

        detail_url = a_tag.get("href", "").strip()
        if _is_nav_url(detail_url):
            continue

        raw_name = a_tag.get("title", "").strip() or a_tag.get_text(strip=True)
        name = _clean_name(raw_name)

        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())

        pricing = _pricing_from_li(li)

        # Fetch description, use_case, and real URL from the detail page
        print(f"  Fetching details for: {name}")
        details = _fetch_tool_details(detail_url)
        time.sleep(0.5)  # polite delay between requests

        tools.append({
            "name": name,
            "description": details["description"],
            "use_case": details["use_case"],
            "category": pricing or "",
            "source_url": details["source_url"],
            "date_added": "New",
        })

        if len(tools) >= max_tools:
            break

    return tools
