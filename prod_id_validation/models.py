"""Typed models for production ID validation requests."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


ValidationMode = Literal["with_sample", "id_only"]


@dataclass(frozen=True)
class ExtractedField:
    """OCR-derived key field candidate."""

    name: str
    value: str
    confidence: float | None = None
    source: str = "ocr"
    bbox: list[float] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class OcrExtraction:
    """OCR summary used by the LLM validation layer."""

    raw_text: str
    fields: list[ExtractedField] = field(default_factory=list)
    document_type: str | None = None
    country: str | None = None
    region: str | None = None
    issuer: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_text": self.raw_text,
            "fields": [item.to_dict() for item in self.fields],
            "document_type": self.document_type,
            "country": self.country,
            "region": self.region,
            "issuer": self.issuer,
        }


@dataclass(frozen=True)
class SampleDocument:
    """Reference document from the local sample database."""

    sample_id: str
    image_path: str
    document_type: str | None = None
    country: str | None = None
    region: str | None = None
    issuer: str | None = None
    notes: str | None = None
    match_score: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ValidationRequest:
    """Complete LLM validation request."""

    id_image_path: str
    ocr: OcrExtraction
    sample: SampleDocument | None = None
    request_id: str | None = None

    @property
    def mode(self) -> ValidationMode:
        return "with_sample" if self.sample is not None else "id_only"

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "mode": self.mode,
            "id_image_path": str(Path(self.id_image_path)),
            "sample": self.sample.to_dict() if self.sample is not None else None,
            "ocr": self.ocr.to_dict(),
        }
