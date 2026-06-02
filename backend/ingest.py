import yt_dlp
import re
import json
from youtube_transcript_api import YouTubeTranscriptApi

def get_youtube_id(url):
    match = re.search(r"v=([^&]+)", url)
    return match.group(1) if match else url.split("/")[-1]

def compute_engagement(likes, comments, views):
    if views == 0:
        return 0
    return round((likes + comments) / views * 100, 4)

def fetch_youtube(url, label="A"):
    vid_id = get_youtube_id(url)

    fetcher = YouTubeTranscriptApi()
    try:
        transcript_data = fetcher.fetch(vid_id)
    except:
        transcript_list = fetcher.list(vid_id)
        transcript_data = transcript_list.find_generated_transcript(
            [t.language_code for t in transcript_list]
        ).fetch()

    transcript = " ".join([t.text for t in transcript_data])

    opts = {
        "quiet": True,
        "skip_download": True,
        "cookiefile": "cookies.txt",
        "format": "bestaudio/best/worst",
        "ignore_no_formats_error": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    likes = info.get("like_count") or 0
    comments = info.get("comment_count") or 0
    views = info.get("view_count") or 0

    return {
        "label": label,
        "video_id": vid_id,
        "url": url,
        "transcript": transcript,
        "title": info.get("title"),
        "creator": info.get("uploader"),
        "views": views,
        "likes": likes,
        "comments": comments,
        "upload_date": info.get("upload_date"),
        "duration": info.get("duration"),
        "follower_count": info.get("channel_follower_count", "N/A"),
        "hashtags": info.get("tags", []),
        "engagement_rate": compute_engagement(likes, comments, views),
    }

def fetch_instagram(url, label="B"):
    opts = {
        "quiet": True,
        "skip_download": True,
        "cookiefile": "cookies.txt",
        "format": "bestaudio/best/worst",
        "ignore_no_formats_error": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    transcript = info.get("description") or "No transcript available for this Instagram video."

    likes = info.get("like_count") or 0
    comments = info.get("comment_count") or 0
    views = info.get("view_count") or 0

    return {
        "label": label,
        "video_id": info.get("id", label),
        "url": url,
        "transcript": transcript,
        "title": info.get("title") or info.get("description", "Instagram Reel")[:60],
        "creator": info.get("uploader") or info.get("channel", "Unknown"),
        "views": views,
        "likes": likes,
        "comments": comments,
        "upload_date": info.get("upload_date"),
        "duration": info.get("duration"),
        "follower_count": info.get("channel_follower_count", "N/A"),
        "hashtags": info.get("tags", []),
        "engagement_rate": compute_engagement(likes, comments, views),
    }

def fetch_video(url, label="A"):
    if "instagram.com" in url:
        return fetch_instagram(url, label)
    return fetch_youtube(url, label)

if __name__ == "__main__":
    url = "https://www.youtube.com/watch?v=aircAruvnKk"
    print("Fetching video data...")
    data = fetch_video(url, label="A")
    data_copy = data.copy()
    data_copy["transcript"] = data_copy["transcript"][:200] + "..."
    print(json.dumps(data_copy, indent=2))
    print("\nTranscript length:", len(data["transcript"]), "characters")