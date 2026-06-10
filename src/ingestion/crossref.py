from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path
import re
import time
import requests

from core.config import Settings
from core.utils import read_json, write_json


@dataclass(frozen=True)
class PaperRecord:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    published: str
    updated: str
    abs_url: str
    pdf_url: str
    comment: str


def _clean_abstract(abstract: str) -> str:
    if not abstract:
        return ""
    # Remove XML tags like <jats:p>
    abstract_clean = re.sub(r"<[^>]+>", "", abstract)
    return abstract_clean.strip()


def _extract_date(item: dict) -> str:
    # Try published-online, published-print, created, indexed
    for key in ["published-online", "published-print", "created", "indexed"]:
        date_info = item.get(key)
        if date_info and "date-parts" in date_info:
            parts = date_info["date-parts"]
            if parts and len(parts[0]) > 0:
                y = parts[0][0]
                m = parts[0][1] if len(parts[0]) > 1 else 1
                d = parts[0][2] if len(parts[0]) > 2 else 1
                return f"{y:04d}-{m:02d}-{d:02d}"
    return "1970-01-01"


def parse_crossref_payload(payload: dict) -> list[PaperRecord]:
    """Parse Crossref payload thanh list PaperRecord."""
    if not payload or "message" not in payload or "items" not in payload["message"]:
        return []

    records = []
    items = payload["message"]["items"]

    for item in items:
        doi = item.get("DOI", "")
        if not doi:
            continue

        # Extract title
        titles = item.get("title", [])
        title = titles[0] if titles else ""
        if not title:
            continue

        # Extract abstract/summary
        abstract = item.get("abstract", "")
        summary = _clean_abstract(abstract)
        if not summary:
            continue

        # Extract authors
        authors_raw = item.get("author", [])
        authors = []
        for author in authors_raw:
            given = author.get("given", "").strip()
            family = author.get("family", "").strip()
            if given or family:
                full_name = f"{given} {family}".strip()
                authors.append(full_name)

        # Extract categories (subjects)
        categories = item.get("subject", [])
        primary_category = categories[0] if categories else "unknown"

        # Dates
        published = _extract_date(item)
        updated = published # Crossref doesn't have a direct equivalent of updated_date always, fallback to published

        # URL
        abs_url = item.get("URL", f"https://doi.org/{doi}")

        # PDF URL
        pdf_url = ""
        links = item.get("link", [])
        for link in links:
            if link.get("content-type") == "application/pdf":
                pdf_url = link.get("URL", "")
                break
        if not pdf_url:
            pdf_url = abs_url

        comment = "" # Fallback

        records.append(
            PaperRecord(
                paper_id=doi,
                title=title,
                summary=summary,
                authors=authors,
                categories=categories,
                primary_category=primary_category,
                published=published,
                updated=updated,
                abs_url=abs_url,
                pdf_url=pdf_url,
                comment=comment,
            )
        )

    return records


def fetch_source_records(settings: Settings) -> list[PaperRecord]:
    """Goi source API, luu raw response, parse thanh records."""
    url = "https://api.crossref.org/works"
    params = {
        "query": settings.source_query,
        "filter": settings.source_filter,
        "rows": settings.max_results,
    }

    # API call with retries
    max_retries = 3
    retry_delay = 2
    response_data = None

    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, headers={"User-Agent": "Day10LabAgent/1.0 (mailto:student@vinuni.edu.vn)"}, timeout=30)
            if resp.status_code == 200:
                response_data = resp.json()
                break
            elif resp.status_code in (429, 503):
                time.sleep(retry_delay * (attempt + 1))
            else:
                resp.raise_for_status()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(retry_delay * (attempt + 1))

    if not response_data:
        raise RuntimeError("Failed to fetch data from Crossref API")

    # Save raw API response
    write_json(settings.paths.raw_api_response, response_data)

    # Parse payload
    records = parse_crossref_payload(response_data)

    # Save parsed records
    records_dict = [dataclasses.asdict(r) for r in records]
    write_json(settings.paths.raw_records_json, records_dict)

    return records


def load_raw_records(path: Path) -> list[PaperRecord]:
    """Doc JSON snapshot va map thanh PaperRecord."""
    if not path.exists():
        return []
    data = read_json(path)
    return [PaperRecord(**item) for item in data]

