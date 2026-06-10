from __future__ import annotations

from pathlib import Path
import pandas as pd

from core.config import load_settings
from core.utils import now_utc, read_json, write_csv, write_json
from ingestion.crossref import load_raw_records
from ingestion.cleaning import build_clean_dataframe
from ingestion.corruption import corrupt_clean_dataframe
from retrieval.index import LocalEmbeddingIndex
from evaluation.metrics import evaluate_pipeline
from observability.quality import run_data_quality_checks, build_freshness_report
from observability.reporting import generate_corruption_report


def main() -> None:
    """Xay dung corruption -> evaluate -> repair -> compare flow."""
    print("=== Start Phase 2: Corruption & Repair Pipeline ===")
    
    # 1. Load settings va baseline metrics
    settings = load_settings()
    
    if not settings.paths.baseline_metrics.exists():
        raise RuntimeError("Baseline metrics do not exist. Please run Phase 1 first.")
    if not settings.paths.clean_csv.exists():
        raise RuntimeError("Clean baseline dataset does not exist. Please run Phase 1 first.")
        
    baseline_metrics = read_json(settings.paths.baseline_metrics)
    clean_df = pd.read_csv(settings.paths.clean_csv)
    print(f"Loaded baseline clean dataset with {len(clean_df)} papers.")

    # 2. Tao corrupted dataframe
    print("Simulating data corruption...")
    corrupted_df = corrupt_clean_dataframe(clean_df, settings.paths.corruption_log)
    print(f"Corrupted dataset size: {len(corrupted_df)}")

    # 3. Save corrupted artifacts
    write_csv(corrupted_df, settings.paths.corrupted_clean_csv)
    write_json(settings.paths.corrupted_clean_json, corrupted_df.to_dict(orient="records"))
    print("Saved corrupted CSV and JSON datasets.")

    # 4. Rebuild index va evaluate
    print("Rebuilding index for corrupted data...")
    corrupted_index = LocalEmbeddingIndex.build(corrupted_df, settings, settings.paths.corrupted_embeddings_json)
    
    print("Evaluating agent on corrupted dataset...")
    corrupted_eval = evaluate_pipeline(
        settings=settings,
        index=corrupted_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.corrupted_metrics,
        answers_output_path=settings.paths.corrupted_answers
    )
    print(f"Corrupted Metrics: {corrupted_eval.summary}")

    # 5. Run quality checks/freshness tren corrupted data
    print("Running quality & freshness checks on corrupted data...")
    corrupted_quality = run_data_quality_checks(corrupted_df, settings, "corrupted_quality")
    corrupted_freshness = build_freshness_report(corrupted_df, settings, settings.paths.freshness_report)

    # 6. Repair lai tu raw records
    print("Repairing data by re-syncing from raw records...")
    if not settings.paths.raw_records_json.exists():
        raise RuntimeError("Raw records JSON file not found. Cannot repair.")
    
    raw_records = load_raw_records(settings.paths.raw_records_json)
    run_date = now_utc()
    repaired_df = build_clean_dataframe(raw_records, run_date)
    print(f"Repaired dataset size: {len(repaired_df)}")

    # Save repaired artifacts
    write_csv(repaired_df, settings.paths.repaired_clean_csv)
    write_json(settings.paths.repaired_clean_json, repaired_df.to_dict(orient="records"))
    print("Saved repaired CSV and JSON datasets.")

    # 7. Evaluate repaired dataset
    print("Rebuilding index for repaired data...")
    repaired_index = LocalEmbeddingIndex.build(repaired_df, settings, settings.paths.repaired_embeddings_json)
    
    print("Evaluating agent on repaired dataset...")
    repaired_eval = evaluate_pipeline(
        settings=settings,
        index=repaired_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.repaired_metrics,
        answers_output_path=settings.paths.repaired_answers
    )
    print(f"Repaired Metrics: {repaired_eval.summary}")

    print("Running quality & freshness checks on repaired data...")
    repaired_quality = run_data_quality_checks(repaired_df, settings, "repaired_quality")
    repaired_freshness = build_freshness_report(repaired_df, settings, settings.paths.freshness_report)

    # 8. Tao comparison report
    print("Generating comparison report...")
    generate_corruption_report(
        report_path=settings.paths.comparison_report,
        baseline_metrics=baseline_metrics,
        corrupted_metrics=corrupted_eval.summary,
        repaired_metrics=repaired_eval.summary,
        corrupted_quality=corrupted_quality,
        repaired_quality=repaired_quality,
        corrupted_freshness=corrupted_freshness,
        repaired_freshness=repaired_freshness
    )
    print(f"Generated comparison report at: {settings.paths.comparison_report}")
    print("=== Finished Phase 2 Corruption & Repair Pipeline ===")

