"""Sample/reference document lookup for ID validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import OcrExtraction, SampleDocument


def load_sample_manifest(path: Path) -> list[SampleDocument]:
    """Load a JSON sample manifest.

    Expected shape is either a list of sample objects or an object with a
    top-level "samples" list.
    """

    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("samples", data) if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise ValueError("Sample manifest must be a list or contain a 'samples' list.")
    return [_sample_from_record(item) for item in records if isinstance(item, dict)]


def find_best_sample(
    ocr: OcrExtraction,
    samples: list[SampleDocument],
    *,
    min_score: float = 0.55,
) -> SampleDocument | None:
    """Find the most relevant sample using document metadata, not strict layout."""

    scored = [(_sample_score(ocr, sample), sample) for sample in samples]
    scored = [(score, sample) for score, sample in scored if score >= min_score]
    if not scored:
        return None
    score, sample = max(scored, key=lambda item: item[0])
    return SampleDocument(**{**sample.to_dict(), "match_score": round(score, 3)})


def _sample_from_record(record: dict[str, Any]) -> SampleDocument:
    sample_id = str(record.get("sample_id") or record.get("id") or record.get("image_path") or "")
    image_path = str(record.get("image_path") or record.get("path") or "")
    if not sample_id or not image_path:
        raise ValueError("Each sample must include sample_id/id and image_path/path.")
    return SampleDocument(
        sample_id=sample_id,
        image_path=image_path,
        document_type=_optional_str(record.get("document_type")),
        country=_optional_str(record.get("country")),
        region=_optional_str(record.get("region")),
        issuer=_optional_str(record.get("issuer")),
        notes=_optional_str(record.get("notes")),
    )


def _sample_score(ocr: OcrExtraction, sample: SampleDocument) -> float:
    weights = {
        "document_type": 0.35,
        "country": 0.25,
        "region": 0.25,
        "issuer": 0.15,
    }
    score = 0.0
    possible = 0.0
    for field, weight in weights.items():
        requested = _normalize(getattr(ocr, field))
        candidate = _normalize(getattr(sample, field))
        if not requested or not candidate:
            continue
        possible += weight
        if requested == candidate or requested in candidate or candidate in requested:
            score += weight
    if possible == 0.0:
        return 0.0
    return score / possible


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalize(value: str | None) -> str:
    return " ".join((value or "").casefold().replace("_", " ").split())
