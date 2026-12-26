from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .config import REQUEST_GAP_SECONDS, USER_AGENT

_LAST_HOST_HIT: dict[str, float] = {}
_SSL = ssl.create_default_context()


def _host(url: str) -> str:
    return urllib.parse.urlparse(url).netloc


def fetch(
    url: str,
    *,
    accept: str = "application/json, text/xml, application/rss+xml, */*",
    referer: str | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: int = 28,
) -> tuple[int, str, bytes]:
    host = _host(url)
    wait = REQUEST_GAP_SECONDS - (time.time() - _LAST_HOST_HIT.get(host, 0))
    if wait > 0:
        time.sleep(wait)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 "
            f"{USER_AGENT}"
        ),
        "Accept": accept,
        "Accept-Language": "en-US,en;q=0.9,zh-HK;q=0.8",
    }
    if referer:
        headers["Referer"] = referer
        headers["Origin"] = referer.rstrip("/")
    if extra_headers:
        headers.update(extra_headers)

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL) as resp:
            body = resp.read()
            _LAST_HOST_HIT[host] = time.time()
            return resp.status, resp.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as exc:
        _LAST_HOST_HIT[host] = time.time()
        return exc.code, "", exc.read() if exc.fp else b""
    except Exception:
        _LAST_HOST_HIT[host] = time.time()
        raise


def fetch_json(url: str, **kwargs: Any) -> Any:
    status, _, body = fetch(url, accept="application/json, */*", **kwargs)
    if status != 200 or not body:
        raise RuntimeError(f"HTTP {status} for {url}")
    text = body.decode("utf-8", errors="replace")
    if text.lstrip().startswith("<"):
        raise RuntimeError(f"Non-JSON response for {url}")
    return json.loads(text)


def fetch_text(url: str, **kwargs: Any) -> str:
    status, _, body = fetch(url, **kwargs)
    if status != 200 or not body:
        raise RuntimeError(f"HTTP {status} for {url}")
    return body.decode("utf-8", errors="replace")
