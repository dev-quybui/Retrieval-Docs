from pathlib import Path

import pymupdf


def list_pdf_files(folder: str) -> list[str]:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"'{folder}' không phải là thư mục hợp lệ")

    # glob("*.pdf") chỉ quét cấp hiện tại, không đệ quy.
    # Nếu muốn quét cả thư mục con, đổi thành rglob("*.pdf").
    pdf_files = sorted(p.name for p in folder_path.glob("*.pdf") if p.is_file())
    return pdf_files


def read_pdf_content(pdf_path: str) -> str:
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file '{pdf_path}'")

    doc = pymupdf.open(str(path))
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def main() -> None:
    folder = "Docs"

    pdf_names = list_pdf_files(folder)
    print(f"Tìm thấy {len(pdf_names)} file PDF trong '{folder}':")
    for name in pdf_names:
        print(f"  - {name}")

    print("\n--- Nội dung ---")
    for name in pdf_names:
        full_path = Path(folder) / name
        try:
            content = read_pdf_content(str(full_path))
            preview = content[:200].replace("\n", " ")
            print(f"\n[{name}] ({len(content)} ký tự)")
            print(f"  {preview}...")
        except Exception as e:
            print(f"\n[{name}] Lỗi: {e}")


if __name__ == "__main__":
    main()
