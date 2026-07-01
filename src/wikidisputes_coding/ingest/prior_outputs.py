from __future__ import annotations

from pathlib import Path

from wikidisputes_coding.ingest import IngestResult
from wikidisputes_coding.ingest.wikitactics import ingest_wikitactics_csv


def ingest_prior_output(path: Path, repo_root: Path | None = None) -> IngestResult:
    name = path.name.lower()
    if name == "process_wikitactics_df.csv":
        return ingest_wikitactics_csv(path, repo_root=repo_root)
    return IngestResult(warnings=[f"unsupported prior output file: {path}"])
