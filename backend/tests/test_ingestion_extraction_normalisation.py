"""Tests for file validation, all 7 format extractors, normalisation, and upload APIs."""

from __future__ import annotations

import io
import zipfile

import pytest
from docx import Document as DocxDocument
from openpyxl import Workbook
from reportlab.pdfgen import canvas

from app.core.exceptions import ValidationError
from app.services.extraction.parsers import extract_file
from app.services.extraction.validator import validate_upload
from app.services.normalisation.service import normalise_records
from tests.conftest import auth_headers, register_user


def _make_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


def _make_docx_bytes(paragraphs: list[str]) -> bytes:
    buf = io.BytesIO()
    doc = DocxDocument()
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(buf)
    return buf.getvalue()


def _make_xlsx_bytes(headers: list[str], rows: list[list]) -> bytes:
    buf = io.BytesIO()
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append(r)
    wb.save(buf)
    return buf.getvalue()


def test_file_validation_security_rules():
    # Unsupported extension
    with pytest.raises(ValidationError) as exc:
        validate_upload(filename="malware.exe", content_type="application/octet-stream", data=b"abc", max_size_bytes=1024)
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"

    # Empty file
    with pytest.raises(ValidationError) as exc:
        validate_upload(filename="empty.csv", content_type="text/csv", data=b"", max_size_bytes=1024)
    assert exc.value.code == "EMPTY_FILE"

    # Oversized file (>10MB simulation)
    with pytest.raises(ValidationError) as exc:
        validate_upload(filename="big.txt", content_type="text/plain", data=b"a" * 2048, max_size_bytes=1024)
    assert exc.value.code == "FILE_TOO_LARGE"

    # Fake PDF magic bytes rejected
    with pytest.raises(ValidationError) as exc:
        validate_upload(filename="fake.pdf", content_type="application/pdf", data=b"NOT A REAL PDF", max_size_bytes=1024)
    assert exc.value.code == "INVALID_FILE_SIGNATURE"

    # Binary bytes disguised as CSV rejected
    with pytest.raises(ValidationError) as exc:
        validate_upload(filename="bad.csv", content_type="text/csv", data=b"col\x00\x01bin", max_size_bytes=1024)
    assert exc.value.code == "INVALID_FILE_SIGNATURE"

    # Path traversal filename sanitized
    valid = validate_upload(
        filename="../../etc/passwd.txt",
        content_type="text/plain",
        data=b"hello world",
        max_size_bytes=1024,
    )
    assert ".." not in valid.safe_filename
    assert "/" not in valid.safe_filename


def test_all_seven_parsers_extract_correctly():
    # 1. CSV
    csv_data = b"date,record_type,title,amount,currency\n2025-01-10,expense,Coffee,4.50,USD\n,,,\n2025-01-11,expense,Tea,bad_num,USD\n"
    res_csv = extract_file(".csv", csv_data)
    assert len(res_csv.records) == 2
    assert res_csv.skipped_count == 1

    # 2. XLSX
    xlsx_data = _make_xlsx_bytes(
        ["Date", "Type", "Title", "Status"],
        [["2025-02-01", "goal", "Ship API", "completed"], [None, None, None, None]],
    )
    res_xlsx = extract_file(".xlsx", xlsx_data)
    assert len(res_xlsx.records) == 1
    assert res_xlsx.skipped_count == 1

    # 3. PDF (selectable text)
    pdf_data = _make_pdf_bytes("2025-03-14 Shipped milestone alpha successfully.")
    res_pdf = extract_file(".pdf", pdf_data)
    assert len(res_pdf.records) >= 1
    assert "milestone alpha" in res_pdf.records[0].raw_text

    # 4. DOCX
    docx_data = _make_docx_bytes(["2025-04-01 Quarter Two Plan", "Focused on backend testing."])
    res_docx = extract_file(".docx", docx_data)
    assert len(res_docx.records) >= 1

    # 5. TXT
    res_txt = extract_file(".txt", b"2025-05-05: Completed reading chapter 4.\n\nLearned about indexing.")
    assert len(res_txt.records) >= 1

    # 6. Markdown
    res_md = extract_file(".md", b"## 2025-06-01 - Summer Check-in\nProgress looks steady.\n")
    assert len(res_md.records) == 1
    assert res_md.records[0].fields["date"] == "2025-06-01"

    # 7. ICS
    ics_data = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\n"
        b"UID:evt-1\r\nDTSTART:20250701T090000Z\r\nDTEND:20250701T100000Z\r\n"
        b"SUMMARY:Sync Meeting\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    res_ics = extract_file(".ics", ics_data)
    assert len(res_ics.records) == 1
    assert res_ics.records[0].fields["title"] == "Sync Meeting"


def test_normalisation_preserves_missing_values_and_attribution():
    csv_data = (
        b"date,record_type,title,amount,currency\n"
        b"2025-01-10,expense,Book,$25.50,\n"
        b"not-a-date,expense,Mystery,N/A,USD\n"
        b"2025-01-12,expense,Broken,invalid_val,EUR\n"
    )
    raw = extract_file(".csv", csv_data)
    norm, dups, warnings = normalise_records(raw.records, source_type="expenses")
    assert dups == 0
    assert len(norm) == 3

    assert norm[0].numeric_value == 25.5
    assert norm[0].currency == "USD"
    assert norm[0].extraction_status == "valid"
    assert norm[0].source_ref == "row:2"

    # Missing date is NOT invented; N/A amount is NOT coerced to 0
    assert norm[1].record_date is None
    assert norm[1].numeric_value is None
    assert norm[1].extraction_status == "missing_date"

    # Invalid numeric is NOT coerced to 0
    assert norm[2].numeric_value is None
    assert norm[2].extraction_status == "partial"
    assert any("invalid numeric" in w.lower() for w in warnings)


def test_upload_endpoint_pipeline_and_duplicate_detection(test_env):
    client, _, storage = test_env
    user = register_user(client, "uploader@example.com")
    ws_id = user["default_workspace_id"]
    csv_bytes = b"date,record_type,title,status\n2025-01-05,goal,Launch MVP,completed\n2025-02-10,achievement,First User,completed\n"

    resp = client.post(
        "/api/v1/uploads",
        data={"workspace_id": ws_id, "source_type": "goals", "source_name": "Goals CSV"},
        files={"file": ("goals.csv", csv_bytes, "text/csv")},
        headers=auth_headers(user),
    )
    assert resp.status_code == 201, resp.text
    uf = resp.json()
    assert uf["processing_status"] == "completed"
    assert uf["record_count"] == 2

    # Inspect extracted records
    rec_resp = client.get(f"/api/v1/uploads/{uf['id']}/records")
    assert rec_resp.status_code == 200
    assert rec_resp.json()["total"] == 2

    # Duplicate upload returns 409
    dup_resp = client.post(
        "/api/v1/uploads",
        data={"workspace_id": ws_id, "source_type": "goals"},
        files={"file": ("goals_copy.csv", csv_bytes, "text/csv")},
        headers=auth_headers(user),
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error"]["code"] == "DUPLICATE_FILE"

    # Delete removes DB record and stored bytes
    del_resp = client.delete(f"/api/v1/uploads/{uf['id']}", headers=auth_headers(user))
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/uploads/{uf['id']}").status_code == 404
