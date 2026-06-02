import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from chromadb.config import Settings

embeddings_model = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2"
)

client = chromadb.PersistentClient(path="./chroma_db")

def embed_video(video_data):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100
    )
    chunks = splitter.split_text(video_data["transcript"])

    collection = client.get_or_create_collection(name="videos")

    for i, chunk in enumerate(chunks):
        embedding = embeddings_model.embed_query(chunk)
        collection.add(
            ids=[f"{video_data['label']}_{i}"],
            embeddings=[embedding],
            documents=[chunk],
            metadatas=[{
                "video_id": video_data["label"],
                "title": video_data["title"],
                "creator": video_data["creator"],
                "views": video_data["views"],
                "likes": video_data["likes"],
                "comments": video_data["comments"],
                "engagement_rate": video_data["engagement_rate"],
                "follower_count": str(video_data["follower_count"]),
                "url": video_data["url"],
            }]
        )
    print(f"Stored {len(chunks)} chunks for Video {video_data['label']}")

def query_videos(question, video_filter=None, n_results=4):
    collection = client.get_or_create_collection(name="videos")
    embedding = embeddings_model.embed_query(question)
    where = {"video_id": video_filter} if video_filter else None
    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results,
        where=where
    )
    return results

if __name__ == "__main__":
    from ingest import fetch_youtube
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    print("Fetching and embedding video...")
    data = fetch_youtube(url, label="A")
    embed_video(data)
    print("Querying...")
    results = query_videos("what is this video about")
    print("Top chunk:", results["documents"][0][0][:200])