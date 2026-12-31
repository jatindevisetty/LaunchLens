import json
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from launchlens.intake import ingest_text, ingest_zip
from launchlens.reports import REPORT_FORMAT_VERSION, generate_pdf
from launchlens.scanner import scan


def test_pdf_real_demo_generation():
    root = Path(__file__).resolve().parents[1]
    result = scan(ingest_zip((root / "sample_projects/launchlens-demo.zip").read_bytes()), "Risky demo")
    pdf = generate_pdf(result)
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")
    assert len(pdf) > 5000
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "NO-GO" in text
    assert "Container has extra privileges" in text
    assert "SEC003" in text
    assert "Your result at a glance" in text
    assert "What we found:" in text
    assert "What to change:" in text
    assert "Why you received this score" in text
    assert "Points removed" in text
    assert "from this area" in text
    assert "64 / 100" in text
    assert "AWS" not in text


def test_pdf_safe_escaping_secrets_and_long_paths():
    secret = "PDF_SECRET_CANARY_123"
    result = scan(ingest_text("compose.yaml", f"services: {{web: {{privileged: true, environment: {{API_KEY: '{secret}'}}}}}}"), f"<link href='file:///x'> & {secret}")
    assert secret not in json.dumps(result)
    pdf = generate_pdf(result, compress=False)
    assert secret.encode() not in pdf
    assert pdf.startswith(b"%PDF-")
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert secret not in text
    assert "[REDACTED]" in text
    assert "<link" in text


def test_empty_incomplete_report_and_unicode_labels():
    result = scan(ingest_text("empty.txt", ""), "Demo — résumé < & >")
    pdf = generate_pdf(result)
    assert pdf.startswith(b"%PDF-")
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "More information is needed before scoring" in text
    assert "Not scored" in text


def test_legacy_saved_scan_exports_without_aws_suggestions():
    result = scan(ingest_text("compose.yaml", "services: {web: {privileged: true}}"))
    result["recommendations"] = [{"service": "Amazon ECS with AWS Fargate", "reason": "LEGACY_CLOUD_CANDIDATE"}]
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(generate_pdf(result))).pages)
    assert "AWS" not in text
    assert "Amazon ECS" not in text
    assert "LEGACY_CLOUD_CANDIDATE" not in text
    assert "Container has extra privileges" in text
    assert REPORT_FORMAT_VERSION == "2"
