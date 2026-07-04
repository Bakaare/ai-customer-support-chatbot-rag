import logging
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document
from app.services.chunker import chunk_text
from app.services.openai_service import OpenAIService
from app.services.text_extractor import TextExtractionError, extract_text
from app.services.vector_store import VectorStoreService


logger = logging.getLogger(__name__)


class DocumentServiceError(Exception):
    pass


class UnsupportedDocumentError(DocumentServiceError):
    pass


class DocumentService:
    supported_extensions = {".pdf", ".txt"}

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.ai = OpenAIService()
        self.vector_store = VectorStoreService()

    def list_documents(self) -> list[Document]:
        return list(self.db.scalars(select(Document).order_by(Document.created_at.desc())).all())

    def get_document(self, document_id: int) -> Document | None:
        return self.db.get(Document, document_id)

    async def upload_document(self, file: UploadFile) -> Document:
        original_name = Path(file.filename or "").name
        suffix = Path(original_name).suffix.lower()
        if suffix not in self.supported_extensions:
            raise UnsupportedDocumentError("Only PDF and TXT files are supported")

        stored_name = f"{uuid4().hex}{suffix}"
        destination = self.settings.upload_dir / stored_name
        document: Document | None = None
        size = await self._save_upload(file, destination)
        if size > self.settings.max_upload_bytes:
            destination.unlink(missing_ok=True)
            raise DocumentServiceError(
                f"File exceeds maximum upload size of {self.settings.max_upload_size_mb} MB"
            )

        try:
            text = extract_text(destination, file.content_type or "")
            if not text:
                raise DocumentServiceError("No readable text was found in the document")

            chunks = chunk_text(text, self.settings.chunk_size, self.settings.chunk_overlap)
            if not chunks:
                raise DocumentServiceError("No indexable text chunks were produced")

            document = Document(
                filename=stored_name,
                original_filename=original_name,
                content_type=file.content_type or "application/octet-stream",
                file_path=str(destination),
                file_size=size,
                text_preview=text[:500],
                chunk_count=len(chunks),
                status="processing",
            )
            self.db.add(document)
            self.db.commit()
            self.db.refresh(document)

            embeddings = self.ai.embed_texts(chunks)
            self.vector_store.add_document_chunks(
                document_id=document.id,
                filename=document.original_filename,
                chunks=chunks,
                embeddings=embeddings,
            )
            document.status = "indexed"
            self.db.commit()
            self.db.refresh(document)
            logger.info("Indexed document %s with %s chunks", document.id, len(chunks))
            return document
        except (TextExtractionError, DocumentServiceError):
            destination.unlink(missing_ok=True)
            if document and document.id:
                self.vector_store.delete_document(document.id)
                self.db.delete(document)
                self.db.commit()
            raise
        except Exception:
            destination.unlink(missing_ok=True)
            if document and document.id:
                self.vector_store.delete_document(document.id)
                self.db.delete(document)
                self.db.commit()
            logger.exception("Failed to upload and index document")
            raise DocumentServiceError("Document indexing failed")

    def delete_document(self, document_id: int) -> tuple[Document, int]:
        document = self.get_document(document_id)
        if document is None:
            raise DocumentServiceError("Document not found")

        deleted_chunks = self.vector_store.delete_document(document_id)
        Path(document.file_path).unlink(missing_ok=True)
        self.db.delete(document)
        self.db.commit()
        logger.info("Deleted document %s and %s chunks", document_id, deleted_chunks)
        return document, deleted_chunks

    async def _save_upload(self, file: UploadFile, destination: Path) -> int:
        destination.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        with destination.open("wb") as buffer:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > self.settings.max_upload_bytes:
                    break
                buffer.write(chunk)
        await file.close()
        if size <= self.settings.max_upload_bytes:
            return size
        shutil.rmtree(destination, ignore_errors=True) if destination.is_dir() else destination.unlink(missing_ok=True)
        return size
