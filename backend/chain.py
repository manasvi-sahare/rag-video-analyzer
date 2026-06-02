from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv
import os

load_dotenv()

embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model_name="llama-3.3-70b-versatile",
    temperature=0.3,
    streaming=True,
)

chat_history = []

def build_chain(video_a_meta, video_b_meta):
    vectorstore = Chroma(
        persist_directory="./chroma_db",
        embedding_function=embeddings_model,
        collection_name="videos"
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

    system_prompt = f"""You are an expert social media analyst.
You have analyzed two videos:

Video A: "{video_a_meta['title']}" by {video_a_meta['creator']}
- Views: {video_a_meta['views']:,}
- Likes: {video_a_meta['likes']:,}
- Comments: {video_a_meta['comments']:,}
- Engagement Rate: {video_a_meta['engagement_rate']}%
- Followers: {video_a_meta['follower_count']}
- Duration: {video_a_meta['duration']}s

Video B: "{video_b_meta['title']}" by {video_b_meta['creator']}
- Views: {video_b_meta['views']:,}
- Likes: {video_b_meta['likes']:,}
- Comments: {video_b_meta['comments']:,}
- Engagement Rate: {video_b_meta['engagement_rate']}%
- Followers: {video_b_meta['follower_count']}
- Duration: {video_b_meta['duration']}s

Use the transcript context to answer questions. Always cite which video chunk your answer comes from.
Be specific, analytical and actionable."""

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "Context from transcripts:\n{context}\n\nQuestion: {question}"),
    ])

    def format_docs(docs):
        return "\n\n".join([
            f"[Video {d.metadata['video_id']}]: {d.page_content}"
            for d in docs
        ])

    chain = (
        {
            "context": lambda x: format_docs(retriever.invoke(x["question"])),
            "question": lambda x: x["question"],
            "chat_history": lambda x: x["chat_history"],
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain, retriever

def get_chat_history():
    return chat_history

def add_to_history(question, answer):
    chat_history.append(HumanMessage(content=question))
    chat_history.append(AIMessage(content=answer))

if __name__ == "__main__":
    from ingest import fetch_youtube
    from embeddings import embed_video, client

    url = "https://www.youtube.com/watch?v=aircAruvnKk"
    print("Fetching video...")
    data = fetch_youtube(url, label="A")

    try:
        client.delete_collection("videos")
    except:
        pass

    embed_video(data)

    print("Building chain...")
    chain, retriever = build_chain(data, data)

    question = "What is this video about and what is the engagement rate?"
    print("Asking:", question)
    answer = chain.invoke({
        "question": question,
        "chat_history": []
    })
    print("\nAnswer:", answer)
    add_to_history(question, answer)

    question2 = "What happens in the first few seconds?"
    print("\nAsking:", question2)
    answer2 = chain.invoke({
        "question": question2,
        "chat_history": get_chat_history()
    })
    print("\nAnswer:", answer2)