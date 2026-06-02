# RAG Video Analyzer

A full-stack RAG chatbot that compares two social media videos using AI.

## Stack
- **Frontend:** Next.js + Tailwind CSS
- **Backend:** FastAPI
- **Orchestration:** LangChain
- **Embeddings:** HuggingFace all-MiniLM-L6-v2 (free, local)
- **Vector DB:** ChromaDB
- **LLM:** Groq (llama-3.3-70b-versatile) — free tier
- **Transcript:** youtube-transcript-api + yt-dlp

## Setup

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### .env
GROQ_API_KEY=your-key-here
ASSEMBLYAI_API_KEY=your-key-here

## Features
- Ingest YouTube + Instagram Reels URLs
- Auto-computes engagement rate
- Chunks + embeds transcripts into ChromaDB
- RAG chat with streaming responses
- Source citations per answer
- Conversation memory across turns
