from pathlib import Path

from utils import (
    list_pdf_files,
    read_pdf_by_pages,
)


def main() -> None:
    folder = "Docs"

    pdf_names = list_pdf_files(folder)
    for name in pdf_names:
        print(f"  - {name}")

    for name in pdf_names:
        full_path = Path(folder) / name
        print(f"\n{'=' * 60}")
        print(f"File: {name}")
        print("=" * 60)

        try:
            pages_data = read_pdf_by_pages(str(full_path))
        except Exception as e:
            print(f"  LỖI khi đọc file: {e}")
            continue

        print(f"  Tổng số trang: {len(pages_data)}")


if __name__ == "__main__":
    main()
