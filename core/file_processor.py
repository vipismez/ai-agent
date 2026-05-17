import base64
import csv
import mimetypes
from pathlib import Path
from typing import Any

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader


class FileProcessor:
    ALLOWED_EXTENSIONS = {
        ".jpg", ".jpeg", ".png", ".webp", ".gif",
        ".txt", ".md", ".pdf", ".docx", ".xlsx", ".csv",
    }

    def __init__(self, max_file_size_mb: int = 50) -> None:
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024

    def validate(self, path: Path) -> None:
        if path.suffix.lower() not in self.ALLOWED_EXTENSIONS:
            raise ValueError(f"不支持的文件类型: {path.suffix}")
        if path.stat().st_size > self.max_file_size_bytes:
            raise ValueError(f"文件过大，超过 {self.max_file_size_bytes // 1024 // 1024}MB")

    def process(self, file_path: str) -> dict[str, Any]:
        path = Path(file_path)
        self.validate(path)
        suffix = path.suffix.lower()

        if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            return self._process_image(path)
        if suffix in {".txt", ".md"}:
            return {"type": "text", "name": path.name, "content": path.read_text(encoding="utf-8", errors="ignore")}
        if suffix == ".pdf":
            return self._process_pdf(path)
        if suffix == ".docx":
            return self._process_docx(path)
        if suffix == ".xlsx":
            return self._process_xlsx(path)
        if suffix == ".csv":
            return self._process_csv(path)

        raise ValueError("未知文件类型")

    def _process_image(self, path: Path) -> dict[str, Any]:
        mime, _ = mimetypes.guess_type(str(path))
        raw = path.read_bytes()
        b64 = base64.b64encode(raw).decode("utf-8")
        return {
            "type": "image",
            "name": path.name,
            "mime": mime or "image/png",
            "base64": b64,
            "content": f"[图片] {path.name}",
        }

    def _process_pdf(self, path: Path) -> dict[str, Any]:
        reader = PdfReader(str(path))
        parts = []
        for i, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                parts.append(f"## 第{i}页\n{text}")
        return {"type": "text", "name": path.name, "content": "\n\n".join(parts)}

    def _process_docx(self, path: Path) -> dict[str, Any]:
        doc = Document(str(path))
        lines = [p.text for p in doc.paragraphs if p.text.strip()]
        return {"type": "text", "name": path.name, "content": "\n".join(lines)}

    def _process_xlsx(self, path: Path) -> dict[str, Any]:
        wb = load_workbook(str(path), read_only=True, data_only=True)
        chunks = []
        for ws in wb.worksheets:
            chunks.append(f"## 工作表: {ws.title}")
            for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                values = ["" if v is None else str(v) for v in row]
                if any(values):
                    chunks.append(f"{idx}: " + " | ".join(values))
        return {"type": "text", "name": path.name, "content": "\n".join(chunks)}

    def _process_csv(self, path: Path) -> dict[str, Any]:
        rows = []
        with path.open("r", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.reader(f)
            for idx, row in enumerate(reader, start=1):
                rows.append(f"{idx}: " + " | ".join(row))
        return {"type": "text", "name": path.name, "content": "\n".join(rows)}
