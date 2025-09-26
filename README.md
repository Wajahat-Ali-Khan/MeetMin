Meeting Minutes Summarizer & Action Item Extractor
-------------------------------------------------

Overview
- FastAPI backend that accepts meeting transcripts, runs a multi-step agent to
  clean, summarize, and extract action items, stores results in PostgreSQL,
  and exposes endpoints for upload, querying, and retrieval.

Quick start (development)
1. Create Python virtual environment and install:
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt

2. Copy .env.example to .env and set values.

3. Start PostgreSQL and create database `meetings`. Update DATABASE_URL in .env.

4. Run migrations (optional). For quick start, DB tables are created on startup.

5. Run server:
   uvicorn app.main:app --reload

Endpoints
- POST /auth/token   -> obtain JWT token using username/password (demo users)
- POST /transcripts/upload -> upload transcript JSON or raw text (authenticated)
- POST /transcripts/{id}/process -> trigger agent processing for a transcript (authenticated)
- GET  /transcripts/{id} -> fetch transcript + outputs
- POST /ask -> ask question about a transcript (authenticated)

Notes
- Use HTTPS and proper secrets management in production.
