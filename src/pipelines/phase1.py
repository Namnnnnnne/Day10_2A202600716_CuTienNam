from __future__ import annotations

from core.config import load_settings
from core.utils import now_utc, write_csv, write_json
from ingestion.crossref import fetch_source_records, load_raw_records
from ingestion.cleaning import build_clean_dataframe
from retrieval.index import LocalEmbeddingIndex
from evaluation.testset import build_test_set
from evaluation.metrics import evaluate_pipeline
from observability.quality import run_data_quality_checks, build_freshness_report
from observability.reporting import generate_phase1_report


def main() -> None:
    """Xay dung baseline pipeline end-to-end."""
    print("=== Start Phase 1: Baseline Pipeline ===")
    
    # 1. Load settings
    settings = load_settings()
    
    # 2. Load hoac fetch raw records
    raw_path = settings.paths.raw_records_json
    if settings.refresh_source or not raw_path.exists():
        print("Fetching fresh records from Crossref API...")
        records = fetch_source_records(settings)
    else:
        print("Loading cached raw records...")
        records = load_raw_records(raw_path)
    
    print(f"Ingested {len(records)} raw records.")

    # 3. Clean data
    run_date = now_utc()
    df = build_clean_dataframe(records, run_date)
    print(f"Cleaned dataset contains {len(df)} papers.")

    # 4. Save clean CSV/JSON
    write_csv(df, settings.paths.clean_csv)
    write_json(settings.paths.clean_json, df.to_dict(orient="records"))
    print("Saved clean CSV and JSON datasets.")

    # 5. Build Chroma index
    print("Building Chroma vector index...")
    index = LocalEmbeddingIndex.build(df, settings, settings.paths.embeddings_json)
    print("Vector index built successfully.")

    # 6. Tao hoac load evaluation set
    test_set_path = settings.paths.eval_testset
    if settings.refresh_test_set or not test_set_path.exists():
        print("Building new evaluation test set...")
        build_test_set(df, test_set_path)
    else:
        print("Using existing evaluation test set.")

    # 7. Evaluate
    print("Running evaluation on test set...")
    eval_bundle = evaluate_pipeline(
        settings=settings,
        index=index,
        test_set_path=test_set_path,
        metrics_output_path=settings.paths.baseline_metrics,
        answers_output_path=settings.paths.baseline_answers
    )
    print("Evaluation complete.")
    print(f"Baseline Metrics: {eval_bundle.summary}")

    # 8. Run quality checks va freshness report
    print("Running data quality and freshness checks...")
    quality = run_data_quality_checks(df, settings, "baseline_quality")
    freshness = build_freshness_report(df, settings, settings.paths.freshness_report)

    # 9. Tao markdown report
    source_summary = {
        "source_api": settings.source_api,
        "query": settings.source_query,
        "total_records": len(records),
    }
    generate_phase1_report(
        report_path=settings.paths.baseline_report,
        source_summary=source_summary,
        metrics=eval_bundle.summary,
        quality=quality,
        freshness=freshness
    )
    print(f"Generated phase 1 baseline report at: {settings.paths.baseline_report}")
    print("=== Finished Phase 1 Baseline Pipeline ===")

