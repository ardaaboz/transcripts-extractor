import os
import time
import random
import subprocess
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import GenericProxyConfig


def get_recent_video_ids(channel_url, limit=30):
    """Get the most recent video IDs from a YouTube channel"""
    try:
        print(f"Getting {limit} most recent videos...")

        cmd = [
            'yt-dlp',
            '--flat-playlist',
            '--print', 'id',
            '--playlist-end', str(limit),  # Only get the first N videos (most recent)
            f"{channel_url}/videos"
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        video_ids = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]

        print(f"Found {len(video_ids)} recent videos")
        return video_ids[:limit]  # Extra safety to ensure we don't exceed limit

    except Exception as e:
        print(f"Error getting video IDs: {e}")
        return []


def extract_recent_transcripts_with_proxy(channel_url, output_dir="recent_transcripts", limit=30, language=['tr']):
    """Extract transcripts with various IP ban workarounds"""

    os.makedirs(output_dir, exist_ok=True)

    # Get recent video IDs
    video_ids = get_recent_video_ids(channel_url, limit)

    if not video_ids:
        print("❌ No video IDs found")
        return

    print(f"Processing {len(video_ids)} recent videos...")

    # Method 1: Try with very long delays first
    print("\n🔄 Method 1: Using long delays to avoid detection...")
    ytt_api = YouTubeTranscriptApi()

    successful = 0
    failed = 0

    for i, video_id in enumerate(video_ids, 1):
        print(f"\n[{i}/{len(video_ids)}] Processing: {video_id}")

        transcript_file = os.path.join(output_dir, f"{video_id}.txt")
        if os.path.exists(transcript_file):
            print(f"⏭️  Already exists: {video_id}.txt")
            continue

        try:
            # Try with retry mechanism
            max_retries = 2
            fetched_transcript = None

            for attempt in range(max_retries):
                try:
                    fetched_transcript = ytt_api.fetch(video_id, languages=language)
                    break
                except Exception as e:
                    if "blocking requests" in str(e) or "RequestBlocked" in str(e):
                        print(f"   IP blocked detected on attempt {attempt + 1}")
                        if attempt < max_retries - 1:
                            wait_time = random.uniform(30, 60)  # Wait 30-60 seconds
                            print(f"   Waiting {wait_time:.0f} seconds before retry...")
                            time.sleep(wait_time)
                        else:
                            raise e
                    else:
                        raise e

            if fetched_transcript is None:
                raise Exception("Failed after retries")

            # Extract and save
            full_text = "\n".join([snippet.text for snippet in fetched_transcript.snippets])

            with open(transcript_file, "w", encoding="utf-8") as f:
                f.write(f"Video ID: {video_id}\n")
                f.write(f"URL: https://www.youtube.com/watch?v={video_id}\n")
                f.write(f"Language: {fetched_transcript.language}\n")
                f.write("-" * 50 + "\n\n")
                f.write(full_text)

            print(f"✅ Saved: {video_id}.txt ({len(full_text)} chars)")
            successful += 1

            # Very long delay to avoid detection
            delay = random.uniform(15, 30)  # 15-30 seconds between requests
            print(f"   Waiting {delay:.0f} seconds to avoid detection...")
            time.sleep(delay)

        except Exception as e:
            error_msg = str(e)
            print(f"❌ Failed: {video_id} - {error_msg[:80]}...")
            failed += 1

            # If we get blocked, take a longer break
            if "blocking requests" in error_msg or "RequestBlocked" in error_msg:
                print("🛑 IP ban detected. Taking a 5-minute break...")
                time.sleep(300)  # 5 minutes
            else:
                time.sleep(random.uniform(5, 15))

    print(f"\n🎉 Processing complete!")
    print(f"✅ Successful: {successful}/{len(video_ids)}")
    print(f"❌ Failed: {failed}")

    # If we failed on many videos due to IP ban, suggest alternatives
    if failed > len(video_ids) * 0.3:  # More than 30% failure rate
        print("\n💡 High failure rate detected. Consider these alternatives:")
        print("   1. Wait a few hours and run the script again")
        print("   2. Use a VPN to change your IP address")
        print("   3. Use mobile data instead of your current internet")
        print("   4. Set up a proxy (see setup_proxy_example() function)")


def setup_proxy_example():
    """Example of how to set up different proxy types"""
    print("🔧 PROXY SETUP EXAMPLES:")
    print("\n1. Free HTTP Proxy (find one at free-proxy-list.net):")
    print(
        "   proxy_config = GenericProxyConfig(proxies={'http': 'http://1.2.3.4:8080', 'https': 'http://1.2.3.4:8080'})")

    print("\n2. Tor Proxy (if you have Tor installed):")
    print(
        "   proxy_config = GenericProxyConfig(proxies={'http': 'socks5://127.0.0.1:9050', 'https': 'socks5://127.0.0.1:9050'})")

    print("\n3. Then use: ytt_api = YouTubeTranscriptApi(proxy_config=proxy_config)")


def extract_with_breaks(channel_url, output_dir="recent_transcripts", limit=30, language=['tr']):
    """Extract transcripts with automatic long breaks when blocked"""

    os.makedirs(output_dir, exist_ok=True)
    video_ids = get_recent_video_ids(channel_url, limit)

    if not video_ids:
        return

    ytt_api = YouTubeTranscriptApi()
    successful = 0
    consecutive_failures = 0

    for i, video_id in enumerate(video_ids, 1):
        print(f"\n[{i}/{len(video_ids)}] Processing: {video_id}")

        transcript_file = os.path.join(output_dir, f"{video_id}.txt")
        if os.path.exists(transcript_file):
            print(f"⏭️  Already exists")
            continue

        try:
            fetched_transcript = ytt_api.fetch(video_id, languages=language)
            full_text = "\n".join([snippet.text for snippet in fetched_transcript.snippets])

            with open(transcript_file, "w", encoding="utf-8") as f:
                f.write(f"Video ID: {video_id}\n")
                f.write(f"URL: https://www.youtube.com/watch?v={video_id}\n")
                f.write("-" * 50 + "\n\n")
                f.write(full_text)

            print(f"✅ Success! ({len(full_text)} chars)")
            successful += 1
            consecutive_failures = 0

            # Normal delay
            time.sleep(random.uniform(10, 20))

        except Exception as e:
            consecutive_failures += 1
            print(f"❌ Failed: {str(e)[:60]}...")

            # If we get multiple failures in a row, take a long break
            if consecutive_failures >= 3:
                print(f"🛑 Multiple failures detected. Taking a 10-minute break...")
                time.sleep(600)  # 10 minutes
                consecutive_failures = 0
            else:
                time.sleep(random.uniform(30, 60))

    print(f"\n✅ Final result: {successful}/{len(video_ids)} transcripts extracted")


if __name__ == "__main__":
    CHANNEL_URL = "https://www.youtube.com/@PortalVideo"
    OUTPUT_DIR = "portal_recent_30"
    LIMIT = 30
    LANGUAGE = ['tr']

    print("🎬 Recent Videos Transcript Extractor (IP Ban Resistant)")
    print(f"Channel: {CHANNEL_URL}")
    print(f"Limit: {LIMIT} most recent videos")
    print(f"Language: {LANGUAGE}")
    print("-" * 60)

    # Choose extraction method
    print("Choose extraction method:")
    print("1. Standard with long delays (recommended)")
    print("2. With automatic break system")

    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "2":
        extract_with_breaks(CHANNEL_URL, OUTPUT_DIR, LIMIT, LANGUAGE)
    else:
        extract_recent_transcripts_with_proxy(CHANNEL_URL, OUTPUT_DIR, LIMIT, LANGUAGE)

    print("\n💡 If you still get IP banned, try:")
    print("   - Using a VPN")
    print("   - Switching to mobile data")
    print("   - Waiting a few hours")
    setup_proxy_example()