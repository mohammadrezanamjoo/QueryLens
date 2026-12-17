# Recommendation rules

| Rule | Evidence | Suggested investigation |
| --- | --- | --- |
| Large sequential scan | At least 10,000 estimated output rows | Filter selectivity and existing indexes; full scans may be correct |
| Disk sort | Sort Space Type is Disk | Input volume, ordering indexes and session work_mem |
| Row estimate mismatch | At least 10x discrepancy and a larger count of at least 100 | Statistics and correlated columns |
| OFFSET pagination | Parsed OFFSET clause | Keyset pagination for deep pages with stable unique ordering |

Every finding includes evidence, explanation, suggestion, expected benefit, confidence and limitations. Thresholds are heuristics. The sequential scan rule uses estimated output rows, not table size. No catalog inspection, missing-index certainty, join-order advice or N+1 detection is claimed in this version. No findings does not imply good performance.
