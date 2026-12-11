from pathlib import Path

HEADERS = [
    "1. Định nghĩa",
    "2. Tên gọi tương đương",
    "3. Công thức",
    "4. Bảng nguồn",
    "5. Trường dữ liệu",
    "6. Quan hệ bảng",
    "7. Điều kiện tính toán",
    "8. Phương pháp tổng hợp",
    "9. Granularity và đơn vị",
    "10. Quy tắc bổ sung",
    "11. Phụ thuộc",
    "12. Câu hỏi kiểm thử",
    "13. Kết quả truy xuất kỳ vọng",
]


def list_pdf_files(folder: str) -> list[str]:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"'{folder}' không phải là thư mục hợp lệ")
    return sorted(p.name for p in folder_path.glob("*.pdf") if p.is_file())


def read_pdf_by_pages(pdf_path: str) -> list[dict]:
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file '{pdf_path}'")

    doc = pymupdf.open(str(path))
    try:
        pages_data = []
        for page_num, page in enumerate(doc, start=1):
            page_text = page.get_text()
            sections = parse_sections_in_page(page_text, HEADERS)
            pages_data.append(
                {
                    "page": page_num,
                    "sections": sections,
                }
            )
        return pages_data
    finally:
        doc.close()


def parse_sections_in_page(page_text: str, headers: list[str]) -> dict[str, str]:
    """Parse 13 header trong text của MỘT trang."""
    positions = []
    for header in headers:
        idx = page_text.find(header)
        positions.append(idx if idx != -1 else None)

    result = {}
    for i, header in enumerate(headers):
        start_idx = positions[i]
        if start_idx is None:
            result[header] = ""
            continue

        section_start = start_idx + len(header)

        section_end = len(page_text)
        for j in range(i + 1, len(headers)):
            if positions[j] is not None:
                section_end = positions[j]
                break

        result[header] = page_text[section_start:section_end].strip()

    return result
