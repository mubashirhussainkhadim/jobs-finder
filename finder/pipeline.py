from __future__ import annotations

import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from .models import Lead
from .score import score_lead
from .sources import SOURCE_RUNNERS

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LEADS_JSON = DATA_DIR / "leads.json"
LEADS_CSV = DATA_DIR / "leads.csv"


def clear_saved_data() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for path in (LEADS_JSON, LEADS_CSV):
        if path.exists():
            path.unlink()


def _dedupe(leads: list[Lead]) -> list[Lead]:
    seen: set[str] = set()
    unique: list[Lead] = []
    for lead in leads:
        key = lead.url.strip().lower() or f"{lead.title}:{lead.poster}".lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(lead)
    return unique


def run_scan(max_workers: int = 4) -> dict:
    collected: list[Lead] = []
    source_stats: list[dict] = []
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(runner): name for name, runner in SOURCE_RUNNERS}
        for future in as_completed(futures):
            name = futures[future]
            try:
                rows = future.result()
                collected.extend(rows)
                source_stats.append({"source": name, "found": len(rows), "ok": True})
            except Exception as exc:
                errors.append(f"{name}: {exc}")
                source_stats.append({"source": name, "found": 0, "ok": False})

    scored = [score_lead(lead) for lead in _dedupe(collected)]
    scored.sort(key=lambda item: (item.score, item.individual_fit, bool(item.contact)), reverse=True)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(scored),
        "individual_like": len(scored),
        "linkedin": sum(1 for item in scored if item.platform == "LinkedIn"),
        "social": sum(1 for item in scored if item.platform != "LinkedIn"),
        "sources": sorted(source_stats, key=lambda row: row["source"]),
        "errors": errors,
        "leads": [item.to_dict() for item in scored],
    }
    _save(payload)
    return payload


def load_last_scan() -> dict:
    if not LEADS_JSON.exists():
        return {
            "generated_at": None,
            "total": 0,
            "individual_like": 0,
            "linkedin": 0,
            "social": 0,
            "sources": [],
            "errors": [],
            "leads": [],
        }
    return json.loads(LEADS_JSON.read_text(encoding="utf-8"))


def _save(payload: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LEADS_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    with LEADS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "score",
                "platform",
                "poster",
                "contact",
                "title",
                "location",
                "posted",
                "url",
                "summary",
                "skills",
            ],
        )
        writer.writeheader()
        for lead in payload["leads"]:
            writer.writerow(
                {
                    "score": lead["score"],
                    "platform": lead.get("platform") or lead["source"],
                    "poster": lead["poster"],
                    "contact": lead.get("contact") or "",
                    "title": lead["title"],
                    "location": lead["location"],
                    "posted": lead.get("posted") or "",
                    "url": lead["url"],
                    "summary": lead["summary"],
                    "skills": ", ".join(lead.get("skills") or []),
                }
            )
