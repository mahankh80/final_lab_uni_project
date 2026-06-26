from app.services.report_service import ReportService


def test_build_pdf_returns_bytes():
    content = ReportService._build_pdf("Test Report", ["Test Report", "Line 1", "Line 2"])
    assert isinstance(content, bytes)
    assert content.startswith(b"%PDF")
