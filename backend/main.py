from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import json, asyncio

from ingest import fetch_video
from embeddings import embed_video, client as chroma_client
from chain import build_chain, get_chat_history, add_to_history

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

video_metadata = {}
rag_chain = None
rag_retriever = None

class IngestRequest(BaseModel):
    url_a: str
    url_b: str

class ChatRequest(BaseModel):
    message: str

@app.post("/ingest")
async def ingest(req: IngestRequest):
    global rag_chain, rag_retriever, video_metadata

    try:
        chroma_client.delete_collection("videos")
    except:
        pass

    print("Fetching Video A...")
    data_a = fetch_video(req.url_a, label="A")
    print("Fetching Video B...")
    data_b = fetch_video(req.url_b, label="B")

    embed_video(data_a)
    embed_video(data_b)

    video_metadata["A"] = {k: v for k, v in data_a.items() if k != "transcript"}
    video_metadata["B"] = {k: v for k, v in data_b.items() if k != "transcript"}

    rag_chain, rag_retriever = build_chain(data_a, data_b)

    return {
        "status": "success",
        "video_a": video_metadata["A"],
        "video_b": video_metadata["B"],
    }

@app.post("/chat")
async def chat(req: ChatRequest):
    global rag_chain, rag_retriever

    if not rag_chain:
        return {"error": "Please ingest videos first"}

    async def stream():
        full_answer = ""
        async for token in rag_chain.astream({
            "question": req.message,
            "chat_history": get_chat_history()
        }):
            full_answer += token
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

        add_to_history(req.message, full_answer)

        sources = rag_retriever.invoke(req.message)
        source_list = [
            {
                "video_id": s.metadata["video_id"],
                "chunk": s.page_content[:100]
            }
            for s in sources
        ]
        yield f"data: {json.dumps({'type': 'sources', 'content': source_list})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")

@app.get("/metadata")
async def metadata():
    return video_metadata

@app.get("/health")
async def health():
    return {"status": "ok"}