# Production ID Validation

This folder contains the production-facing contract for scanned ID validation.
It is intentionally separate from the experimental geometry scripts.

The goal is high-precision review, not strict template matching. Document
styles, issuer revisions, capture apps, and layouts change often, so a matched
sample document is used only as loose context.

## Validation Principle

Do not fail documents only because the layout or style differs from a sample.

Flag documents when key fields show field-level integrity concerns, such as:

- values intruding into neighboring rows or crossing expected field boundaries
- inconsistent font weight, sharpness, color, spacing, baseline, or rendering
- pasted, overwritten, boxed, or digitally altered-looking key fields
- conflicts between front, back, barcode, MRZ, or OCR-readable text
- interrupted security/background patterns around key fields
- implausible or internally inconsistent identity fields

Poor capture, unfamiliar style, or missing reference samples should usually be
`REVIEW`, not `FLAG`.

## Inputs

Two request modes are supported:

1. `with_sample`
   - submitted ID image
   - matched sample/reference image from a local sample manifest
   - OCR text and extracted key fields

2. `id_only`
   - submitted ID image
   - OCR text and extracted key fields

The sample document is optional and must not be used as a strict template.

## Folder Contents

- `models.py`: typed dataclasses for OCR fields, samples, and validation requests
- `sample_lookup.py`: local manifest lookup for reference/sample documents
- `prompt_builder.py`: LLM prompt and JSON output contract
- `cli.py`: creates a validation request JSON file from OCR/sample inputs

## Example

```powershell
python -m prod_id_validation.cli `
  --id-image "path\to\submitted-id.png" `
  --ocr-json "path\to\ocr.json" `
  --sample-manifest "path\to\samples.json" `
  --output "validation_request.json"
```

The output is a structured request payload that can be passed to the selected
LLM integration layer.
