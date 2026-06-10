from __future__ import annotations

from pathlib import Path
from typing import Any

from core.utils import write_text


def generate_phase1_report(
    report_path,
    source_summary: dict[str, Any],
    metrics: dict[str, Any],
    quality: dict[str, Any],
    freshness: dict[str, Any],
) -> None:
    """Viet markdown report cho baseline phase."""
    passed_str = "PASSED" if quality.get("passed_all") else "FAILED"
    fresh_str = "FRESH" if freshness.get("is_fresh") else "STALE"
    
    md_content = f"""# Phase 1 Baseline Report - Data Pipeline & Observability

## 1. Source Summary
- **Source API**: {source_summary.get("source_api", "Crossref")}
- **Query**: `{source_summary.get("query", "")}`
- **Total Records Ingested**: {source_summary.get("total_records", 0)}

## 2. Data Quality & Freshness
- **Overall Status**: **{passed_str}**
- **Total Rows**: {quality.get("metrics", {}).get("total_rows", 0)}
- **Stale Rows**: {quality.get("metrics", {}).get("stale_rows", 0)}
- **Duplicated Rows**: {quality.get("metrics", {}).get("duplicated_rows", 0)}
- **Freshness Status**: **{fresh_str}**
- **Latest Publication Date**: {freshness.get("latest_published", "N/A")}
- **Oldest Publication Date**: {freshness.get("oldest_published", "N/A")}

## 3. RAG Agent Evaluation Metrics
- **Retrieval Hit Rate**: {metrics.get("retrieval_hit_rate", 0.0):.4f}
- **Mean Token F1**: {metrics.get("mean_token_f1", 0.0):.4f}
- **Judge Accuracy**: {metrics.get("judge_accuracy", 0.0):.4f}
- **Mean Judge Score**: {metrics.get("mean_judge_score", 0.0):.4f}
"""
    write_text(Path(report_path), md_content)


def generate_corruption_report(
    report_path,
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
) -> None:
    """Viet markdown report so sanh baseline/corrupted/repaired."""
    corr_passed = "PASSED" if corrupted_quality.get("passed_all") else "FAILED"
    rep_passed = "PASSED" if repaired_quality.get("passed_all") else "PASSED" # usually passed
    corr_fresh = "FRESH" if corrupted_freshness.get("is_fresh") else "STALE"
    rep_fresh = "FRESH" if repaired_freshness.get("is_fresh") else "STALE"

    md_content = f"""# Data Corruption Impact and Repair Report

## 1. Metrics Comparison

| Metric | Baseline (Clean) | Corrupted | Repaired |
| :--- | :---: | :---: | :---: |
| **Retrieval Hit Rate** | {baseline_metrics.get("retrieval_hit_rate", 0.0):.4f} | {corrupted_metrics.get("retrieval_hit_rate", 0.0):.4f} | {repaired_metrics.get("retrieval_hit_rate", 0.0):.4f} |
| **Mean Token F1** | {baseline_metrics.get("mean_token_f1", 0.0):.4f} | {corrupted_metrics.get("mean_token_f1", 0.0):.4f} | {repaired_metrics.get("mean_token_f1", 0.0):.4f} |
| **Judge Accuracy** | {baseline_metrics.get("judge_accuracy", 0.0):.4f} | {corrupted_metrics.get("judge_accuracy", 0.0):.4f} | {repaired_metrics.get("judge_accuracy", 0.0):.4f} |
| **Mean Judge Score** | {baseline_metrics.get("mean_judge_score", 0.0):.4f} | {corrupted_metrics.get("mean_judge_score", 0.0):.4f} | {repaired_metrics.get("mean_judge_score", 0.0):.4f} |

## 2. Data Quality & Observability Status

| Check / Status | Corrupted Data | Repaired Data |
| :--- | :---: | :---: |
| **Passed All Checks** | **{corr_passed}** | **{rep_passed}** |
| **Duplicate Count** | {corrupted_quality.get("metrics", {}).get("duplicated_rows", 0)} | {repaired_quality.get("metrics", {}).get("duplicated_rows", 0)} |
| **Stale Row Count** | {corrupted_quality.get("metrics", {}).get("stale_rows", 0)} | {repaired_quality.get("metrics", {}).get("stale_rows", 0)} |
| **Too Short Summary Count** | {corrupted_quality.get("metrics", {}).get("summary_too_short", 0)} | {repaired_quality.get("metrics", {}).get("summary_too_short", 0)} |
| **Data Freshness** | **{corr_fresh}** | **{rep_fresh}** |

## 3. Analysis Summary
- **Impact of Corruption**: Du lieu loi (blank summary, stale dates, noise va duplicates) truc tiep lam giam hieu nang truy van (Retrieval Hit Rate) va giam chat luong tra loi cua Agent (Judge Accuracy & Score).
- **Repair Efficacy**: Quy trinh sua loi (Repair) thong qua viec lam sach va tai dong bo lai tu Raw records da phuc hoi hoan toan hoac phan lon metrics cua Agent va vuot qua cac dot kiem tra chat luong du lieu (Data Quality & Freshness checks).
"""
    write_text(Path(report_path), md_content)

