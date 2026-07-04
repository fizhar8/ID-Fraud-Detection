import json

from click.testing import CliRunner

from prod_id_validation.cli import main
from prod_id_validation.models import OcrExtraction, SampleDocument, ValidationRequest
from prod_id_validation.prompt_builder import build_validation_prompt
from prod_id_validation.sample_lookup import find_best_sample


def test_validation_prompt_warns_against_strict_template_matching() -> None:
    request = ValidationRequest(
        id_image_path="submitted.png",
        ocr=OcrExtraction(raw_text="MISSISSIPPI DRIVER LICENSE\nDOB 12/15/1991"),
        sample=SampleDocument(
            sample_id="ms-dl",
            image_path="sample.png",
            document_type="driver_license",
            country="US",
            region="MS",
        ),
    )

    prompt = build_validation_prompt(request)
    combined = "\n".join(message["content"] for message in prompt["messages"])

    assert "Do not fail a document only" in combined
    assert "strict template" in combined
    assert "crossing expected field boundaries" in combined
    assert prompt["images"] == [
        {"role": "submitted_id", "path": "submitted.png"},
        {"role": "sample_reference", "path": "sample.png"},
    ]


def test_validation_prompt_supports_id_only_mode() -> None:
    request = ValidationRequest(
        id_image_path="submitted.png",
        ocr=OcrExtraction(raw_text="LIC NO 800821478"),
    )

    payload = build_validation_prompt(request)

    assert request.mode == "id_only"
    assert payload["images"] == [{"role": "submitted_id", "path": "submitted.png"}]
    assert "No sample/reference image is available" in payload["messages"][1]["content"]


def test_find_best_sample_uses_metadata_not_layout() -> None:
    ocr = OcrExtraction(
        raw_text="",
        document_type="driver_license",
        country="US",
        region="MS",
    )
    samples = [
        SampleDocument(sample_id="wrong", image_path="wrong.png", document_type="passport", country="US"),
        SampleDocument(
            sample_id="right",
            image_path="right.png",
            document_type="driver_license",
            country="US",
            region="MS",
        ),
    ]

    sample = find_best_sample(ocr, samples)

    assert sample is not None
    assert sample.sample_id == "right"
    assert sample.match_score == 1.0


def test_cli_writes_validation_request_with_sample(tmp_path) -> None:
    id_image = tmp_path / "id.png"
    id_image.write_bytes(b"fake")
    ocr_json = tmp_path / "ocr.json"
    ocr_json.write_text(
        json.dumps(
            {
                "content": "MISSISSIPPI DRIVER LICENSE\nLIC NO 800821478",
                "document_type": "driver_license",
                "country": "US",
                "region": "MS",
            }
        ),
        encoding="utf-8",
    )
    manifest = tmp_path / "samples.json"
    manifest.write_text(
        json.dumps(
            {
                "samples": [
                    {
                        "sample_id": "ms-dl",
                        "image_path": "sample.png",
                        "document_type": "driver_license",
                        "country": "US",
                        "region": "MS",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "request.json"

    result = CliRunner().invoke(
        main,
        [
            "--id-image",
            str(id_image),
            "--ocr-json",
            str(ocr_json),
            "--sample-manifest",
            str(manifest),
            "--output",
            str(output),
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["validation_request"]["mode"] == "with_sample"
    assert payload["validation_request"]["sample"]["sample_id"] == "ms-dl"
    assert payload["llm_prompt"]["response_format"] == "json"
