from __future__ import annotations

import base64
import html
import re
from html.parser import HTMLParser
from typing import Callable
from urllib.parse import parse_qs, unquote, urlencode, urlparse

from .config import COMPANY_PAGE_HINTS, HN_SEEKING_QUERY, JUNK_DOMAINS, REDDIT_QUERIES, SOCIAL_QUERIES
from .dates import extract_posted_from_text, is_fresh, parse_posted
from .httputil import fetch_json, fetch_text
from .models import Lead
from .score import is_hiring_person

_EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
_HANDLE = re.compile(r"(?<!\w)@([A-Za-z0-9_]{2,30})")


def _clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def _extract_contact(url: str, text: str) -> str:
    emails = _EMAIL.findall(text or "")
    if emails:
        return emails[0]
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.strip("/")
    if "linkedin.com" in host and "/in/" in parsed.path:
        slug = parsed.path.split("/in/")[-1].strip("/").split("/")[0]
        return f"linkedin.com/in/{slug}"
    if host in {"x.com", "twitter.com", "www.twitter.com"} and path:
        return f"@{path.split('/')[0]}"
    handles = _HANDLE.findall(text or "")
    if handles:
        return f"@{handles[0]}"
    return url


def _person_name(url: str, title: str) -> str:
    parsed = urlparse(url)
    if "/in/" in parsed.path:
        slug = parsed.path.split("/in/")[-1].strip("/").split("/")[0]
        return slug.replace("-", " ").replace("_", " ").title()
    if parsed.netloc in {"x.com", "twitter.com", "www.twitter.com"}:
        handle = parsed.path.strip("/").split("/")[0]
        if handle:
            return f"@{handle}"
    title = _clean(title)
    title = re.sub(r"\s*[|\-–].*$", "", title).strip()
    return title[:80] or "Unknown person"


def _platform_from_url(url: str, fallback: str = "") -> str:
    host = urlparse(url).netloc.lower()
    if "linkedin.com" in host:
        return "LinkedIn"
    if host in {"x.com", "twitter.com", "www.twitter.com"}:
        return "X"
    if "facebook.com" in host:
        return "Facebook"
    if "threads.net" in host:
        return "Threads"
    if "reddit.com" in host:
        return "Reddit"
    if "ycombinator.com" in host or "news.ycombinator.com" in host:
        return "Hacker News"
    return fallback or host


def _mentions_saudi(*parts: str) -> bool:
    blob = " ".join(parts).lower()
    return any(
        token in blob
        for token in (
            "saudi",
            "ksa",
            "riyadh",
            "jeddah",
            "dammam",
            "khobar",
            "neom",
            "makkah",
            "mecca",
            "medina",
        )
    )


def _is_company_page(url: str, text: str) -> bool:
    blob = f"{url} {text}".lower()
    return any(hint in blob for hint in COMPANY_PAGE_HINTS)


def _lead(
    *,
    source: str,
    title: str,
    poster: str,
    url: str,
    summary: str,
    location: str = "Saudi Arabia",
    posted: str = "",
    posted_at: object = None,
    work_type: str = "",
    allow_missing_date: bool = False,
) -> Lead | None:
    title = _clean(title)
    summary = _clean(summary)
    url = url.strip()
    if not title or not url or not url.startswith("http"):
        return None
    if any(junk in url.lower() for junk in JUNK_DOMAINS):
        return None
    blob = f"{title} {summary} {poster} {url}"
    if _is_company_page(url, blob):
        return None
    if not _mentions_saudi(blob) and source not in {"LinkedIn", "Reddit"}:
        return None
    if not is_hiring_person(blob):
        return None
    when = parse_posted(posted_at, posted) or extract_posted_from_text(f"{posted} {summary} {title}")
    if not is_fresh(when, allow_missing=allow_missing_date):
        return None
    platform = _platform_from_url(url, source)
    contact = _extract_contact(url, f"{summary} {title}")
    return Lead(
        id=f"{platform}:{url}",
        title=title[:140],
        poster=_clean(poster) or _person_name(url, title),
        location=_clean(location) or "Saudi Arabia",
        source=platform,
        url=url,
        summary=summary[:420],
        posted=_clean(posted) or (when.date().isoformat() if when else "This week"),
        posted_at=when.isoformat() if when else "",
        work_type=work_type or "Message this person",
        contact=contact,
        platform=platform,
    )


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href = ""
        self._capture = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href") or ""
        if href.startswith("http") or href.startswith("/l/?") or "uddg=" in href:
            self._href = href
            self._capture = True
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._capture:
            title = _clean("".join(self._buf))
            if self._href and title:
                self.links.append((self._href, title))
            self._capture = False


def _unwrap(url: str) -> str:
    url = html.unescape(url)
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    if qs.get("uddg"):
        return unquote(qs["uddg"][0])
    raw = (qs.get("u") or [""])[0]
    if raw.startswith("a1"):
        payload = raw[2:]
        payload += "=" * (-len(payload) % 4)
        try:
            decoded = base64.b64decode(payload).decode("utf-8", "replace")
            if decoded.startswith("http"):
                return decoded
        except Exception:
            pass
    if url.startswith("//"):
        return "https:" + url
    return url


def _search_bing(query: str) -> list[tuple[str, str, str]]:
    url = "https://www.bing.com/search?" + urlencode(
        {"q": query, "freshness": "Week", "count": "20"}
    )
    page = fetch_text(url, referer="https://www.bing.com/")
    rows: list[tuple[str, str, str]] = []
    for block in re.findall(r'<li class="b_algo".*?</li>', page, flags=re.S | re.I):
        href = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"', block, flags=re.S | re.I)
        title = re.search(r"<h2[^>]*>\s*<a[^>]*>(.*?)</a>", block, flags=re.S | re.I)
        snippet = re.search(r"<p[^>]*>(.*?)</p>", block, flags=re.S | re.I)
        if not href:
            continue
        rows.append(
            (
                _unwrap(html.unescape(href.group(1))),
                _clean(title.group(1) if title else ""),
                _clean(snippet.group(1) if snippet else ""),
            )
        )
    return rows


def _search_ddg(query: str) -> list[tuple[str, str, str]]:
    url = "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
    page = fetch_text(url, referer="https://duckduckgo.com/")
    rows: list[tuple[str, str, str]] = []
    for block in re.findall(r'<div class="result\b.*?</div>\s*</div>', page, flags=re.S | re.I):
        href = re.search(r'class="result__a"[^>]*href="([^"]+)"', block, flags=re.I)
        title = re.search(r'class="result__a"[^>]*>(.*?)</a>', block, flags=re.S | re.I)
        snippet = re.search(r'class="result__snippet"[^>]*>(.*?)</(?:a|td)>', block, flags=re.S | re.I)
        if not href:
            continue
        rows.append(
            (
                _unwrap(html.unescape(href.group(1))),
                _clean(title.group(1) if title else ""),
                _clean(snippet.group(1) if snippet else ""),
            )
        )
    if rows:
        return rows
    parser = _LinkParser()
    parser.feed(page)
    for href, title in parser.links:
        clean = _unwrap(href)
        if "duckduckgo.com" in clean and "uddg=" not in href:
            continue
        rows.append((_unwrap(href), title, ""))
    return rows


def social_leads() -> list[Lead]:
    leads: list[Lead] = []
    seen: set[str] = set()
    for item in SOCIAL_QUERIES:
        results: list[tuple[str, str, str]] = []
        try:
            results.extend(_search_bing(item["query"]))
        except Exception:
            pass
        try:
            results.extend(_search_ddg(item["query"]))
        except Exception:
            pass
        for url, title, snippet in results:
            if url in seen:
                continue
            seen.add(url)
            lead = _lead(
                source=item["platform"],
                title=title or f"{item['platform']} post",
                poster=_person_name(url, title),
                url=url,
                summary=snippet,
                posted=extract_posted_from_text(snippet).isoformat()
                if extract_posted_from_text(snippet)
                else "",
                work_type="Message this person",
                allow_missing_date=True,
            )
            if lead:
                leads.append(lead)
    return leads


def reddit_leads() -> list[Lead]:
    leads: list[Lead] = []
    for subreddit, query in REDDIT_QUERIES:
        url = (
            f"https://old.reddit.com/r/{subreddit}/search.json?"
            + urlencode(
                {
                    "q": query,
                    "restrict_sr": "on",
                    "sort": "new",
                    "t": "week",
                    "limit": "20",
                }
            )
        )
        try:
            payload = fetch_json(
                url,
                referer="https://old.reddit.com/",
                extra_headers={"User-Agent": "macos:ksa-job-finder:v1.0 (personal outreach)"},
            )
        except Exception:
            continue
        for child in (payload.get("data") or {}).get("children") or []:
            post = child.get("data") or {}
            title = post.get("title") or ""
            body = post.get("selftext") or ""
            if title.lower().startswith("[for hire]"):
                continue
            permalink = post.get("permalink") or ""
            author = post.get("author") or ""
            lead = _lead(
                source="Reddit",
                title=title,
                poster=f"u/{author}" if author else f"r/{subreddit}",
                url=f"https://www.reddit.com{permalink}" if permalink else "",
                summary=body or title,
                posted=str(post.get("created_utc") or ""),
                posted_at=post.get("created_utc"),
                work_type="Message this person",
            )
            if lead:
                leads.append(lead)
    return leads


def hackernews_leads() -> list[Lead]:
    leads: list[Lead] = []
    try:
        comments = fetch_json(
            "https://hn.algolia.com/api/v1/search_by_date?"
            + urlencode(
                {
                    "query": HN_SEEKING_QUERY,
                    "tags": "comment",
                    "hitsPerPage": "20",
                }
            )
        )
    except Exception:
        return []
    for hit in comments.get("hits") or []:
        text = _clean(hit.get("comment_text") or "")
        author = hit.get("author") or "HN user"
        lead = _lead(
            source="Hacker News",
            title=f"{author} needs a software engineer",
            poster=author,
            url=f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
            summary=text,
            posted=hit.get("created_at") or "",
            posted_at=hit.get("created_at_i") or hit.get("created_at") or "",
            work_type="Message this person",
        )
        if lead:
            leads.append(lead)
    return leads


SOURCE_RUNNERS: list[tuple[str, Callable[[], list[Lead]]]] = [
    ("LinkedIn & social search", social_leads),
    ("Reddit", reddit_leads),
    ("Hacker News", hackernews_leads),
]
