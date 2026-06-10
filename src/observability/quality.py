from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
import pandas as pd

from core.config import Settings
from core.utils import write_json


def run_data_quality_checks(df: pd.DataFrame, settings: Settings, report_name: str) -> dict[str, Any]:
    """Tao bo data quality checks."""
    total_rows = len(df)
    
    # 1. Row count check
    row_count_ok = total_rows > 0
    
    # 2. paper_id check
    if not df.empty:
        paper_id_nulls = int(df["paper_id"].isnull().sum())
        paper_id_uniques = int(df["paper_id"].nunique())
        paper_id_ok = (paper_id_nulls == 0) and (paper_id_uniques == total_rows)
    else:
        paper_id_nulls = 0
        paper_id_uniques = 0
        paper_id_ok = False
        
    # 3. title check
    if not df.empty:
        title_nulls = int(df["title"].isnull().sum())
        title_empty = int((df["title"].str.strip() == "").sum())
        title_ok = (title_nulls == 0) and (title_empty == 0)
    else:
        title_nulls = 0
        title_empty = 0
        title_ok = False

    # 4. summary length check
    if not df.empty:
        summary_nulls = int(df["summary"].isnull().sum())
        summary_too_short = int((df["summary"].str.len() < 20).sum())
        summary_ok = (summary_nulls == 0) and (summary_too_short == 0)
    else:
        summary_nulls = 0
        summary_too_short = 0
        summary_ok = False

    # 5. freshness check
    if not df.empty:
        stale_rows = int((df["age_days"] > settings.freshness_threshold_days).sum())
        freshness_ok = stale_rows == 0
    else:
        stale_rows = 0
        freshness_ok = False

    # 6. duplicate check
    if not df.empty:
        duplicated_rows = int(df.duplicated(subset=["paper_id"]).sum())
        duplicate_ok = duplicated_rows == 0
    else:
        duplicated_rows = 0
        duplicate_ok = False

    passed_all = bool(row_count_ok and paper_id_ok and title_ok and summary_ok and freshness_ok and duplicate_ok)
    
    report = {
        "report_name": report_name,
        "timestamp": datetime.now().isoformat(),
        "passed_all": passed_all,
        "metrics": {
            "total_rows": total_rows,
            "paper_id_nulls": paper_id_nulls,
            "paper_id_uniques": paper_id_uniques,
            "title_nulls": title_nulls,
            "title_empty": title_empty,
            "summary_nulls": summary_nulls,
            "summary_too_short": summary_too_short,
            "stale_rows": stale_rows,
            "duplicated_rows": duplicated_rows
        },
        "checks": {
            "row_count_ok": row_count_ok,
            "paper_id_ok": paper_id_ok,
            "title_ok": title_ok,
            "summary_ok": summary_ok,
            "freshness_ok": freshness_ok,
            "duplicate_ok": duplicate_ok
        }
    }
    
    # Write report
    report_file = settings.paths.quality_dir / f"{report_name}.json"
    write_json(report_file, report)
    
    return report


def build_freshness_report(df: pd.DataFrame, settings: Settings, report_path) -> dict[str, Any]:
    """Tong hop freshness report."""
    if df.empty:
        report = {
            "latest_published": "N/A",
            "oldest_published": "N/A",
            "stale_rows": 0,
            "total_rows": 0,
            "is_fresh": False,
            "timestamp": datetime.now().isoformat()
        }
        write_json(Path(report_path), report)
        return report

    # 1. Tim latest va oldest published date
    valid_dates = df[df["published"].str.match(r"^\d{4}-\d{2}-\d{2}$") == True]["published"]
    if not valid_dates.empty:
        latest_published = str(valid_dates.max())
        oldest_published = str(valid_dates.min())
    else:
        latest_published = "N/A"
        oldest_published = "N/A"

    # 2. Dem so dong stale
    stale_rows = int((df["age_days"] > settings.freshness_threshold_days).sum())
    total_rows = len(df)
    
    # 3. is_fresh
    is_fresh = stale_rows == 0

    report = {
        "latest_published": latest_published,
        "oldest_published": oldest_published,
        "stale_rows": stale_rows,
        "total_rows": total_rows,
        "is_fresh": is_fresh,
        "timestamp": datetime.now().isoformat()
    }

    # 4. Ghi JSON report
    write_json(Path(report_path), report)
    return report

