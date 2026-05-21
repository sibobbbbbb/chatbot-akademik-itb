"""Helper to generate a minimal but valid PDF for upload tests."""


def create_test_pdf(path: str) -> str:
    """Write a minimal valid PDF with extractable text to *path*."""
    # Raw PDF bytes — offsets in the xref table are pre-computed for this exact structure.
    # The content stream contains two lines of text that PDF parsers can extract.
    pdf_bytes = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n\n"
        b"3 0 obj\n"
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]\n"
        b"   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
        b"endobj\n\n"
        b"4 0 obj\n"
        b"<< /Length 120 >>\n"
        b"stream\n"
        b"BT\n"
        b"/F1 12 Tf\n"
        b"100 700 Td\n"
        b"(Peraturan Akademik ITB 2024) Tj\n"
        b"0 -20 Td\n"
        b"(Dokumen pengujian untuk chatbot akademik ITB.) Tj\n"
        b"ET\n"
        b"endstream\n"
        b"endobj\n\n"
        b"5 0 obj\n"
        b"<< /Type /Font /Subtype /Font /BaseFont /Helvetica >>\n"
        b"endobj\n\n"
        b"xref\n"
        b"0 6\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000274 00000 n \n"
        b"0000000445 00000 n \n"
        b"\ntrailer\n"
        b"<< /Size 6 /Root 1 0 R >>\n"
        b"startxref\n"
        b"517\n"
        b"%%EOF\n"
    )
    with open(path, "wb") as fh:
        fh.write(pdf_bytes)
    return path
