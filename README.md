# Retrieval-Docs

Ứng dụng Python nhỏ để đọc danh sách file PDF trong thư mục `Docs/` và in nội dung (xem trước) ra console.

## Yêu cầu
- Python 3.9+ (khuyến nghị dùng cùng phiên bản với môi trường bạn chạy)
- pip

Các dependency chính trong file `requirements.txt`

## Cài đặt (local)

1. Clone hoặc tải project về máy.

2. (Recommendation) Create and run on virtual environment:

```bash
python3 -m venv venv
# macOS/Linux
source venv/bin/activate
# Windows (PowerShell)
# .\\venv\\Scripts\\Activate.ps1
```

3. Cài dependencies:

```bash
pip install -r requirements.txt
```

## Chạy project (local)
Project sẽ đọc các file `.pdf` trong thư mục `Docs/` và in ra console.

```bash
python main.py
```

Hoặc dùng Makefile:

```bash
make run
```

> Lưu ý: Thư mục dữ liệu mặc định là `Docs/` (nằm cùng cấp với `main.py`). Hãy đặt các file PDF của bạn vào `Docs/`.

## Cấu trúc thư mục

```
.
├── Docs/              # Chứa file PDF đầu vào
├── main.py            # Script chính
├── requirements.txt   # Danh sách dependencies
├── Makefile           # Lệnh tiện ích (make run)
├── Dockerfile         # Build image Docker
└── .dockerignore
```

## Chạy bằng Docker

1. Build image:

```bash
docker build -t retrieval-docs:latest .
```

2. Chạy container (mount thư mục `Docs` từ máy vào container):

```bash
# macOS/Linux
docker run --rm -v "$(pwd)/Docs:/app/Docs" retrieval-docs:latest

# Windows (PowerShell)
# docker run --rm -v "${PWD}/Docs:/app/Docs" retrieval-docs:latest
```

Nếu bạn muốn chạy với một thư mục PDF khác, hãy mount đúng đường dẫn vào `/app/Docs` trong container.

## Ghi chú
- `main.py` hiện quét PDF ở cấp thư mục `Docs/` (không đệ quy). Nếu cần quét thư mục con, sửa hàm `list_pdf_files` trong `main.py` (dùng `rglob("*.pdf")`).
- Output console in phần preview (200 ký tự đầu) của mỗi PDF.
