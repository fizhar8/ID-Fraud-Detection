"""Prompt contract for LLM-based ID document validation."""

from __future__ import annotations

import json
from typing import Any

from .models import ValidationRequest


SYSTEM_PROMPT = """You are an ID document validation reviewer.

Evaluate field integrity and internal consistency. Do not fail a document only
because its layout, style, typography, issuer revision, mobile app frame, or
capture format differs from a sample/reference document.

Use any sample/reference image only as loose context for the document family and
typical key fields. It is not a strict template.

Prefer REVIEW when the capture is poor, the document style is unfamiliar, OCR is
weak, or the sample is missing. Use FLAG only for concrete field-level or
document-level concerns.
"""


USER_INSTRUCTIONS = """Review the submitted ID image and OCR data.

Flag field-level integrity concerns, especially:
- key values intruding into neighboring rows or crossing expected field boundaries
- values colliding with labels, adjacent fields, or the next line
- inconsistent font weight, sharpness, color, spacing, baseline, or rendering
- pasted, overwritten, boxed, or digitally altered-looking key fields
- conflicts between front, back, barcode, MRZ, or OCR-readable text
- interrupted security/background patterns around key fields
- implausible or internally inconsistent identity fields

Do not use sample/reference layout differences as failure evidence by
themselves. If the only concern is that the submitted document differs from the
sample style, return REVIEW or PASS depending on field integrity and capture
quality, not FLAG.

Return strict JSON with this shape:
{
  "verdict": "PASS | REVIEW | FLAG",
  "confidence": 0.0,
  "primary_reason": "",
  "extracted_fields": {
    "full_name": null,
    "date_of_birth": null,
    "id_number": null,
    "expiry_date": null,
    "issue_date": null,
    "address": null,
    "class_or_category": null
  },
  "field_concerns": [
    {
      "field": "",
      "severity": "low | medium | high",
      "concern": "",
      "evidence": ""
    }
  ],
  "visual_concerns": [],
  "sample_comparison": {
    "used": false,
    "strict_template_match": false,
    "notes": ""
  },
  "recommended_action": "accept | manual_review | reject_or_investigate"
}
"""


def build_validation_prompt(request: ValidationRequest) -> dict[str, Any]:
    """Build a provider-neutral LLM request payload."""

    payload = request.to_dict()
    sample_note = (
        "A sample/reference image is attached. Use it only as loose context."
        if request.sample is not None
        else "No sample/reference image is available. Validate the submitted ID directly."
    )
    user_prompt = "\n\n".join(
        [
            USER_INSTRUCTIONS,
            sample_note,
            "Validation request:",
            json.dumps(payload, indent=2, ensure_ascii=False),
        ]
    )
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "images": _image_inputs(request),
        "response_format": "json",
    }


def _image_inputs(request: ValidationRequest) -> list[dict[str, str]]:
    images = [{"role": "submitted_id", "path": request.id_image_path}]
    if request.sample is not None:
        images.append({"role": "sample_reference", "path": request.sample.image_path})
    return images
