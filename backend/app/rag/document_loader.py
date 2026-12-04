
from io import BytesIO
from pathlib import Path

from langchain_core.documents import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


class DocumentLoader:

    # Loads supported requirement files into LangChain documents.
    def load(self, file_bytes: bytes, filename: str) -> list[Document]:
        extension = Path(filename).suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {extension}")

        if extension == ".pdf":
            documents = self._load_pdf(file_bytes, filename)
        else:
            text = file_bytes.decode("utf-8-sig").strip()
            documents = [
                Document(
                    page_content=text,
                    metadata={"source": filename, "file_type": extension},
                )
            ] if text else []

        if not documents or not any(doc.page_content.strip() for doc in documents):
            raise ValueError("Document contains no extractable text")

        return documents

    def _load_pdf(self, file_bytes: bytes, filename: str) -> list[Document]:
        reader = PdfReader(BytesIO(file_bytes))

        return [
            Document(
                page_content=text.strip(),
                metadata={
                    "source": filename,
                    "file_type": ".pdf",
                    "page": page_number,
                },
            )
            for page_number, page in enumerate(reader.pages, start=1)
            if (text := page.extract_text() or "").strip()
        ]
