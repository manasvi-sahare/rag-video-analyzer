"use client";
import { useState, useRef, useEffect } from "react";

interface VideoMeta {
  label: string;
  title: string;
  creator: string;
  views: number;
  likes: number;
  comments: number;
  engagement_rate: number;
  follower_count: any;
  duration: number;
  url: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: { video_id: string; chunk: string }[];
}

export default function Home() {
  const [urlA, setUrlA] = useState("");
  const [urlB, setUrlB] = useState("");
  const [loading, setLoading] = useState(false);
  const [ingested, setIngested] = useState(false);
  const [videoA, setVideoA] = useState<VideoMeta | null>(null);
  const [videoB, setVideoB] = useState<VideoMeta | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [status, setStatus] = useState("");
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleIngest = async () => {
    if (!urlA || !urlB) return;
    setLoading(true);
    setStatus("Fetching transcripts and metadata...");
    try {
      const res = await fetch("http://127.0.0.1:8000/ingest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url_a: urlA, url_b: urlB }),
      });
      const data = await res.json();
      setVideoA(data.video_a);
      setVideoB(data.video_b);
      setIngested(true);
      setStatus("");
      setMessages([{
        role: "assistant",
        content: `Videos loaded! I've analyzed:\n- Video A: "${data.video_a.title}"\n- Video B: "${data.video_b.title}"\n\nAsk me anything about them!`
      }]);
    } catch (e) {
      setStatus("Error connecting to backend. Make sure it's running.");
    }
    setLoading(false);
  };

  const handleChat = async () => {
    if (!input.trim() || streaming) return;
    const question = input.trim();
    setInput("");
    setMessages(prev => [...prev, { role: "user", content: question }]);
    setStreaming(true);

    let answer = "";
    let sources: any[] = [];

    setMessages(prev => [...prev, { role: "assistant", content: "" }]);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question }),
      });

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const text = decoder.decode(value);
        const lines = text.split("\n").filter(l => l.startsWith("data: "));
        for (const line of lines) {
          const raw = line.replace("data: ", "");
          if (raw === "[DONE]") break;
          try {
            const parsed = JSON.parse(raw);
            if (parsed.type === "token") {
              answer += parsed.content;
              setMessages(prev => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  role: "assistant",
                  content: answer,
                };
                return updated;
              });
            } else if (parsed.type === "sources") {
              sources = parsed.content;
              setMessages(prev => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  role: "assistant",
                  content: answer,
                  sources,
                };
                return updated;
              });
            }
          } catch {}
        }
      }
    } catch (e) {
      setMessages(prev => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: "Error getting response. Please try again.",
        };
        return updated;
      });
    }
    setStreaming(false);
  };

  const fmt = (n: number) => n?.toLocaleString() ?? "N/A";

  return (
    <div className="min-h-screen bg-gray-950 text-white flex flex-col">
      <div className="border-b border-gray-800 px-6 py-4">
        <h1 className="text-xl font-semibold">Video RAG Analyzer</h1>
        <p className="text-gray-400 text-sm">Compare two videos with AI</p>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Left panel */}
        <div className="w-96 border-r border-gray-800 flex flex-col p-4 gap-4 overflow-y-auto">
          <div className="flex flex-col gap-2">
            <label className="text-sm text-gray-400">YouTube URL (Video A)</label>
            <input
              className="bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
              placeholder="https://youtube.com/watch?v=..."
              value={urlA}
              onChange={e => setUrlA(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-sm text-gray-400">YouTube URL (Video B)</label>
            <input
              className="bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
              placeholder="https://youtube.com/watch?v=..."
              value={urlB}
              onChange={e => setUrlB(e.target.value)}
            />
          </div>
          <button
            onClick={handleIngest}
            disabled={loading || !urlA || !urlB}
            className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 rounded px-4 py-2 text-sm font-medium transition-colors"
          >
            {loading ? "Analyzing..." : "Analyze Videos"}
          </button>
          {status && <p className="text-yellow-400 text-xs">{status}</p>}

          {videoA && (
            <div className="bg-gray-900 border border-gray-700 rounded p-3 flex flex-col gap-1">
              <div className="flex items-center gap-2 mb-1">
                <span className="bg-blue-600 text-xs px-2 py-0.5 rounded font-medium">A</span>
                <span className="text-sm font-medium truncate">{videoA.title}</span>
              </div>
              <p className="text-gray-400 text-xs">by {videoA.creator}</p>
              <div className="grid grid-cols-2 gap-1 mt-2 text-xs">
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Views</div>
                  <div className="font-medium">{fmt(videoA.views)}</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Engagement</div>
                  <div className="font-medium">{videoA.engagement_rate}%</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Likes</div>
                  <div className="font-medium">{fmt(videoA.likes)}</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Comments</div>
                  <div className="font-medium">{fmt(videoA.comments)}</div>
                </div>
              </div>
            </div>
          )}

          {videoB && (
            <div className="bg-gray-900 border border-gray-700 rounded p-3 flex flex-col gap-1">
              <div className="flex items-center gap-2 mb-1">
                <span className="bg-purple-600 text-xs px-2 py-0.5 rounded font-medium">B</span>
                <span className="text-sm font-medium truncate">{videoB.title}</span>
              </div>
              <p className="text-gray-400 text-xs">by {videoB.creator}</p>
              <div className="grid grid-cols-2 gap-1 mt-2 text-xs">
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Views</div>
                  <div className="font-medium">{fmt(videoB.views)}</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Engagement</div>
                  <div className="font-medium">{videoB.engagement_rate}%</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Likes</div>
                  <div className="font-medium">{fmt(videoB.likes)}</div>
                </div>
                <div className="bg-gray-800 rounded p-2">
                  <div className="text-gray-400">Comments</div>
                  <div className="font-medium">{fmt(videoB.comments)}</div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Chat panel */}
        <div className="flex-1 flex flex-col">
          <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3">
            {!ingested && (
              <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
                Enter two YouTube URLs and click Analyze to start
              </div>
            )}
            {messages.map((msg, i) => (
              <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-2xl rounded-lg px-4 py-2 text-sm ${msg.role === "user" ? "bg-blue-600" : "bg-gray-800"}`}>
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-gray-600">
                      <p className="text-xs text-gray-400 mb-1">Sources:</p>
                      {msg.sources.map((s, j) => (
                        <div key={j} className="text-xs text-gray-400 bg-gray-700 rounded px-2 py-1 mb-1">
                          <span className={`font-medium ${s.video_id === "A" ? "text-blue-400" : "text-purple-400"}`}>
                            Video {s.video_id}
                          </span>: {s.chunk}...
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>

          {ingested && (
            <div className="border-t border-gray-800 p-4 flex gap-2">
              <input
                className="flex-1 bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
                placeholder="Ask about the videos..."
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === "Enter" && handleChat()}
                disabled={streaming}
              />
              <button
                onClick={handleChat}
                disabled={streaming || !input.trim()}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 rounded px-4 py-2 text-sm font-medium transition-colors"
              >
                {streaming ? "..." : "Send"}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}