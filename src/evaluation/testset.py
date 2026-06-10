from __future__ import annotations

from pathlib import Path
from typing import Any
import pandas as pd

from core.utils import write_json, first_sentence


def build_test_set(df: pd.DataFrame, output_path) -> list[dict[str, Any]]:
    """Tao bo evaluation set tu cleaned dataframe."""
    min_docs = 3
    if len(df) < min_docs:
        raise ValueError(f"Cleaned dataset has only {len(df)} documents. Minimum required is {min_docs}.")

    # Select representative papers (e.g., up to 6 papers spread across the dataframe)
    num_papers_to_test = min(6, len(df))
    # We can take papers at regular intervals to get a diverse sample
    indices = [int(i * len(df) / num_papers_to_test) for i in range(num_papers_to_test)]
    test_papers = df.iloc[indices]

    test_set: list[dict[str, Any]] = []

    for _, row in test_papers.iterrows():
        paper_id = row["paper_id"]
        title = row["title"]
        summary = row["summary"]
        authors_joined = row["authors_joined"]
        categories_joined = row["categories_joined"]
        published = row["published"]

        # 1. Summary Question
        test_set.append({
            "id": f"q_{paper_id}_summary",
            "question_type": "summary",
            "question": f"What is the summary of the paper '{title}'?",
            "ground_truth": first_sentence(summary),
            "ground_truth_doc_ids": [paper_id]
        })

        # 2. Authors Question
        test_set.append({
            "id": f"q_{paper_id}_authors",
            "question_type": "authors",
            "question": f"Who authored the paper '{title}'?",
            "ground_truth": authors_joined,
            "ground_truth_doc_ids": [paper_id]
        })

        # 3. Date Question
        test_set.append({
            "id": f"q_{paper_id}_date",
            "question_type": "date",
            "question": f"What is the publication date of the paper '{title}'?",
            "ground_truth": published,
            "ground_truth_doc_ids": [paper_id]
        })

        # 4. Categories Question
        test_set.append({
            "id": f"q_{paper_id}_categories",
            "question_type": "categories",
            "question": f"What categories does the paper '{title}' belong to?",
            "ground_truth": categories_joined,
            "ground_truth_doc_ids": [paper_id]
        })

    # Save to output_path
    write_json(Path(output_path), test_set)

    return test_set

