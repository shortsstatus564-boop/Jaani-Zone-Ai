import asyncio, subprocess, edge_tts

TEXT = "नमस्ते दोस्तों! यह जानी ज़ोन का पहला टेस्ट वीडियो है। अगर आपको मेरी आवाज़ सुनाई दे रही है, तो सब कुछ ठीक चल रहा है।"

async def main():
    await edge_tts.Communicate(TEXT, "hi-IN-MadhurNeural").save("voice.mp3")

asyncio.run(main())

subprocess.run([
    "ffmpeg", "-y",
    "-f", "lavfi", "-i", "color=c=0x1a1a2e:s=1080x1920:r=30",
    "-i", "voice.mp3", "-shortest",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
    "test.mp4"
], check=True)

out = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "a",
     "-show_entries", "stream=codec_name", "-of", "csv=p=0", "test.mp4"],
    capture_output=True, text=True).stdout.strip()

if not out:
    raise SystemExit("ERROR: audio missing")
print("OK audio:", out)
