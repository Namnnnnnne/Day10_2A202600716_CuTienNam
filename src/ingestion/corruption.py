from __future__ import annotations

from pathlib import Path
import pandas as pd

from core.utils import write_json


def corrupt_clean_dataframe(df: pd.DataFrame, output_log_path) -> pd.DataFrame:
    """Simulate nhieu dang data corruption."""
    corrupted_df = df.copy()
    corruption_logs = []

    if corrupted_df.empty:
        write_json(Path(output_log_path), corruption_logs)
        return corrupted_df

    # Sort to identify latest records
    corrupted_df = corrupted_df.sort_values(by="published", ascending=False).reset_index(drop=True)

    # 1. Drop some latest records (e.g., top 3 if we have enough, say len > 5)
    dropped_ids = []
    if len(corrupted_df) > 5:
        dropped_ids = list(corrupted_df.loc[:2, "paper_id"])
        corrupted_df = corrupted_df.loc[3:].reset_index(drop=True)
        corruption_logs.append({
            "type": "drop_latest_records",
            "count": 3,
            "details": f"Dropped 3 latest papers: {dropped_ids}"
        })

    # 2. Blank summary on some rows
    blanked_ids = []
    if len(corrupted_df) >= 2:
        for idx in range(min(2, len(corrupted_df))):
            paper_id = corrupted_df.loc[idx, "paper_id"]
            corrupted_df.loc[idx, "summary"] = ""
            blanked_ids.append(paper_id)
        corruption_logs.append({
            "type": "blank_summary",
            "details": f"Set summary to empty for papers: {blanked_ids}"
        })

    # 3. Inject noise into summary on some rows
    noised_ids = []
    start_idx = 2
    if len(corrupted_df) > start_idx + 2:
        for idx in range(start_idx, start_idx + 2):
            paper_id = corrupted_df.loc[idx, "paper_id"]
            orig = corrupted_df.loc[idx, "summary"]
            corrupted_df.loc[idx, "summary"] = f"!!! CORRUPTED NOISE ERROR-404 !!! {orig}"
            noised_ids.append(paper_id)
        corruption_logs.append({
            "type": "inject_noise_summary",
            "details": f"Injected noise into summary for papers: {noised_ids}"
        })

    # 4. Truncate title on some rows
    truncated_ids = []
    start_idx = 4
    if len(corrupted_df) > start_idx + 2:
        for idx in range(start_idx, start_idx + 2):
            paper_id = corrupted_df.loc[idx, "paper_id"]
            orig_title = corrupted_df.loc[idx, "title"]
            corrupted_df.loc[idx, "title"] = orig_title[:15] + "..." if len(orig_title) > 15 else orig_title
            truncated_ids.append(paper_id)
        corruption_logs.append({
            "type": "truncate_title",
            "details": f"Truncated titles for papers: {truncated_ids}"
        })

    # 5. Stale publication date on some rows
    stale_ids = []
    start_idx = 6
    if len(corrupted_df) > start_idx + 2:
        for idx in range(start_idx, start_idx + 2):
            paper_id = corrupted_df.loc[idx, "paper_id"]
            corrupted_df.loc[idx, "published"] = "2000-01-01"
            # Recalculate age_days
            from datetime import datetime
            try:
                pub_date = datetime.strptime("2000-01-01", "%Y-%m-%d").date()
                age_days = (datetime.now().date() - pub_date).days
            except Exception:
                age_days = 9000
            corrupted_df.loc[idx, "age_days"] = age_days
            stale_ids.append(paper_id)
        corruption_logs.append({
            "type": "stale_published_date",
            "details": f"Set published date to 2000-01-01 for papers: {stale_ids}"
        })

    # 6. Add duplicate rows (duplicate top 2 rows)
    if len(corrupted_df) >= 2:
        dups = corrupted_df.iloc[:2].copy()
        corrupted_df = pd.concat([corrupted_df, dups], ignore_index=True)
        corruption_logs.append({
            "type": "add_duplicate_rows",
            "details": f"Duplicated 2 rows from the top: {list(dups['paper_id'])}"
        })

    # 7. Rebuild text_for_embedding and summary_chars
    corrupted_df["summary_chars"] = corrupted_df["summary"].str.len()
    corrupted_df["text_for_embedding"] = (
        "Title: " + corrupted_df["title"] + "\n" +
        "Authors: " + corrupted_df["authors_joined"] + "\n" +
        "Summary: " + corrupted_df["summary"]
    )

    # 8. Ghi corruption log vao output_log_path
    write_json(Path(output_log_path), corruption_logs)

    return corrupted_df

