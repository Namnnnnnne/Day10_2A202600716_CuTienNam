from __future__ import annotations

from datetime import datetime
import pandas as pd

from ingestion.crossref import PaperRecord


def build_clean_dataframe(records: list[PaperRecord], run_date: datetime) -> pd.DataFrame:
    """Clean raw records thanh dataframe san sang de embed."""
    if not records:
        return pd.DataFrame(columns=[
            "paper_id", "title", "summary", "authors", "categories", "primary_category",
            "published", "updated", "abs_url", "pdf_url", "comment", "authors_joined",
            "categories_joined", "summary_chars", "text_for_embedding", "age_days"
        ])

    data = []
    for r in records:
        # Normalize title
        title_clean = " ".join(r.title.split()).strip()
        
        # Normalize summary
        summary_clean = " ".join(r.summary.split()).strip()
        
        # Normalize authors
        authors_clean = [" ".join(a.split()).strip() for a in r.authors if a.strip()]
        
        # Normalize categories
        categories_clean = [" ".join(c.split()).strip() for c in r.categories if c.strip()]
        
        # published date
        pub_date_str = r.published
        try:
            pub_date = datetime.strptime(pub_date_str, "%Y-%m-%d").date()
        except ValueError:
            pub_date = datetime(1970, 1, 1).date()
            
        # Ensure we have date object for run_date
        if isinstance(run_date, datetime):
            run_date_only = run_date.date()
        else:
            run_date_only = run_date

        age_days = (run_date_only - pub_date).days
        
        authors_joined = ", ".join(authors_clean)
        categories_joined = ", ".join(categories_clean)
        
        # text_for_embedding
        text_for_embedding = f"Title: {title_clean}\nAuthors: {authors_joined}\nSummary: {summary_clean}"
        
        data.append({
            "paper_id": r.paper_id,
            "title": title_clean,
            "summary": summary_clean,
            "authors": authors_clean,
            "categories": categories_clean,
            "primary_category": r.primary_category,
            "published": pub_date_str,
            "updated": r.updated,
            "abs_url": r.abs_url,
            "pdf_url": r.pdf_url,
            "comment": r.comment,
            "authors_joined": authors_joined,
            "categories_joined": categories_joined,
            "summary_chars": len(summary_clean),
            "text_for_embedding": text_for_embedding,
            "age_days": age_days
        })
        
    df = pd.DataFrame(data)
    
    # Filter row xau
    df = df[df["title"].str.strip().str.len() > 0]
    df = df[df["summary"].str.strip().str.len() > 0]
    
    # Drop duplicates
    df = df.drop_duplicates(subset=["paper_id"])
    
    # Sort dataframe (published descending)
    df = df.sort_values(by="published", ascending=False)
    
    return df

