# AI Customer Support Chatbot RAG

A production-ready FastAPI backend for customer support chat over uploaded knowledge base documents. It supports PDF and TXT ingestion, automatic text extraction, chunking, OpenAI embeddings, ChromaDB vector search, SQLite metadata, conversation memory, source citations, confidence scores, FAQ generation, and document management.

## Stack

- FastAPI with Swagger docs
- OpenAI API for embeddings and answers
- ChromaDB persistent vector storage
- SQLite with SQLAlchemy ORM
- Pydantic settings and schemas
- PyMuPDF PDF text extraction
- python-dotenv environment loading

## Setup

1. Create and activate a virtual environment.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
pip install -r requirements.txt
```

3. Create your environment file.

```powershell
Copy-Item .env.example .env
```

4. Edit `.env` and set `OPENAI_API_KEY`.

5. Run the API.

```powershell
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.
Swagger documentation is available at `http://127.0.0.1:8000/docs`.

## API Endpoints

### Health

```http
GET /health
```

Returns service status, indexed document count, and vector count.

### Upload Document

```http
POST /api/v1/documents
Content-Type: multipart/form-data
```

Form field:

- `file`: PDF or TXT document

The service extracts text, chunks it, creates embeddings, stores vectors in ChromaDB, and records metadata in SQLite.

### List Documents

```http
GET /api/v1/documents
```

### Get Document

```http
GET /api/v1/documents/{document_id}
```

### Delete Document

```http
DELETE /api/v1/documents/{document_id}
```

Deletes the uploaded file, SQLite metadata, and associated ChromaDB vectors.

### Chat

```http
POST /api/v1/chat
Content-Type: application/json
```

Request:

```json
{
  "question": "How do I reset my password?",
  "session_id": "optional-existing-session"
}
```

Response includes:

- `answer`
- `session_id`
- `confidence_score`
- `sources` with document IDs, filenames, chunk IDs, excerpts, and relevance scores
- `created_at`

### Conversation History

```http
GET /api/v1/chat/{session_id}/history
```

### FAQ

```http
GET /api/v1/faq
GET /api/v1/faq?topic=billing
```

Generates customer-facing FAQs grounded in indexed knowledge base content.

## Project Structure

```text
app/
  routes/
    chat.py
    documents.py
    faq.py
    health.py
  services/
    chunker.py
    conversation_service.py
    document_service.py
    faq_service.py
    openai_service.py
    rag_service.py
    text_extractor.py
    vector_store.py
  models/
    conversation.py
    document.py
  schemas/
    chat.py
    document.py
    faq.py
    health.py
  database.py
  config.py
  main.py
uploads/
vector_store/
```

## Operational Notes

- SQLite database file is created automatically on startup.
- ChromaDB persists vectors under `vector_store/`.
- Uploaded source files are stored under `uploads/`.
- `.env`, uploaded files, vector data, and database files are ignored by Git.
- Set `ALLOWED_ORIGINS` to a comma-separated list in production instead of `*`.
- Use a managed SQL database and external object storage if you deploy this beyond a single-server setup.

