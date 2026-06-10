# Data Corruption Impact and Repair Report

## 1. Metrics Comparison

| Metric | Baseline (Clean) | Corrupted | Repaired |
| :--- | :---: | :---: | :---: |
| **Retrieval Hit Rate** | 1.0000 | 0.8333 | 1.0000 |
| **Mean Token F1** | 0.7500 | 0.5966 | 0.7500 |
| **Judge Accuracy** | 0.7500 | 0.5833 | 0.7500 |
| **Mean Judge Score** | 4.0000 | 3.3333 | 4.0000 |

## 2. Data Quality & Observability Status

| Check / Status | Corrupted Data | Repaired Data |
| :--- | :---: | :---: |
| **Passed All Checks** | **FAILED** | **PASSED** |
| **Duplicate Count** | 2 | 0 |
| **Stale Row Count** | 2 | 0 |
| **Too Short Summary Count** | 4 | 0 |
| **Data Freshness** | **STALE** | **FRESH** |

## 3. Analysis Summary
- **Impact of Corruption**: Du lieu loi (blank summary, stale dates, noise va duplicates) truc tiep lam giam hieu nang truy van (Retrieval Hit Rate) va giam chat luong tra loi cua Agent (Judge Accuracy & Score).
- **Repair Efficacy**: Quy trinh sua loi (Repair) thong qua viec lam sach va tai dong bo lai tu Raw records da phuc hoi hoan toan hoac phan lon metrics cua Agent va vuot qua cac dot kiem tra chat luong du lieu (Data Quality & Freshness checks).
