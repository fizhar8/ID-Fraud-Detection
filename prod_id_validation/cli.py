"""CLI for preparing production ID validation requests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click

from .models import ExtractedField, OcrExtraction, ValidationRequest
from .prompt_builder import build_validation_prompt
from .sample_lookup import find_best_sample, load_sample_manifest


@click.command()
@click.option("--id-image", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--ocr-json", type=click.Path(exists=True, dir_okay=False, path_type=Path), default=None)
@click.option("--sample-manifest", type=click.Path(exists=True, dir_okay=False, path_type=Path), default=None)
@click.option("--output", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--document-type", default=None)
@click.option("--country", default=None)
@click.option("--region", default=None)
@click.option("--issuer", default=None)
def main(
    id_image: Path,
    ocr_json: Path | None,
    sample_manifest: Path | None,
    output: Path,
    document_type: str | None,
    country: str | None,
    region: str | None,
    issuer: str | None,
) -> None:
    """Create a provider-neutral LLM validation request JSON."""

    ocr = _load_ocr_extraction(
        ocr_json,
        document_type=document_type,
        country=country,
        region=region,
        issuer=issuer,
    )
    sample = None
    if sample_manifest is not None:
        sample = find_best_sample(ocr, load_sample_manifest(sample_manifest))

    request = ValidationRequest(id_image_path=str(id_image), ocr=ocr, sample=sample)
    payload = {
        "validation_request": request.to_dict(),
        "llm_prompt": build_validation_prompt(request),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    click.echo(f"Wrote validation request: {output}")


def _load_ocr_extraction(
    path: Path | None,
    *,
    document_type: str | None,
    country: str | None,
    region: str | None,
    issuer: str | None,
) -> OcrExtraction:
    if path is None:
        return OcrExtraction(
            raw_text="",
            document_type=document_type,
            country=country,
            region=region,
            issuer=issuer,
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_text = _extract_raw_text(data)
    fields = _extract_fields(data)
    return OcrExtraction(
        raw_text=raw_text,
        fields=fields,
        document_type=document_type or _optional_str(data.get("document_type")),
        country=country or _optional_str(data.get("country")),
        region=region or _optional_str(data.get("region")),
        issuer=issuer or _optional_str(data.get("issuer")),
    )


def _extract_raw_text(data: dict[str, Any]) -> str:
    if isinstance(data.get("raw_text"), str):
        return data["raw_text"]
    if isinstance(data.get("content"), str):
        return data["content"]
    lines = []
    for page in _iter_pages(data):
        for line in page.get("lines", []):
            text = line.get("content") if isinstance(line, dict) else None
            if text:
                lines.append(str(text))
    return "\n".join(lines)


def _extract_fields(data: dict[str, Any]) -> list[ExtractedField]:
    records = data.get("fields") or data.get("key_fields") or []
    if not isinstance(records, list):
        return []
    fields: list[ExtractedField] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        name = _optional_str(record.get("name") or record.get("field"))
        value = _optional_str(record.get("value") or record.get("text"))
        if not name or value is None:
            continue
        fields.append(
            ExtractedField(
                name=name,
                value=value,
                confidence=_optional_float(record.get("confidence")),
                source=_optional_str(record.get("source")) or "ocr",
                bbox=record.get("bbox") if isinstance(record.get("bbox"), list) else None,
            )
        )
    return fields


def _iter_pages(data: dict[str, Any]) -> list[dict[str, Any]]:
    pages = data.get("pages")
    if isinstance(pages, list):
        return [page for page in pages if isinstance(page, dict)]
    if isinstance(pages, dict):
        return [page for page in pages.values() if isinstance(page, dict)]
    analyze_result = data.get("analyzeResult")
    if isinstance(analyze_result, dict):
        return _iter_pages(analyze_result)
    return []


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_float(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    main()
