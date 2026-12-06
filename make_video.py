import asyncio, subprocess, sys, os, random
try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "pillow"], check=True)
    from PIL import Image, ImageDraw, ImageFilter
import edge_tts

HOOK = "सलमान खान इस वीकेंड नहीं दिखेंगे... तो कुर्सी पर कौन बैठेगा?"
BODY = ("Bigg Boss 20 के घरवालों के लिए बड़ी खबर है! "
        "सलमान खान इस बार वीकेंड का वार होस्ट नहीं करेंगे। "
        "उनकी जगह करण जौहर घरवालों की क्लास लगाएंगे। "
        "आपको क्या लगता है, कौन बेहतर होस्ट है? कमेंट में बताइए!")
VOICES = {"madhur": "hi-IN-MadhurNeural", "swara": "hi-IN-SwaraNeural"}
W, H = 1080, 1920

def make_bg(path, seed=1):
    random.seed(seed)
    im = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(im)
    top, bot = (120, 10, 25), (10, 5, 30)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(top[i]*(1-t)+bot[i]*t) for i in range(3)))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    for _ in range(6):
        x, y, r = random.randint(0, W), random.randint(0, H), random.randint(250, 500)
        c = random.choice([(255, 200, 0), (255, 60, 60), (255, 120, 0)])
        g.ellipse((x-r, y-r, x+r, y+r), fill=tuple(v//3 for v in c))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    Image.blend(im, glow, 0.55).save(path, quality=92)

def dur(path):
    o = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                        "-of","csv=p=0",path],capture_output=True,text=True).stdout
    return float(o.strip())

def chunks(text, n=3):
    w = text.split()
    return [" ".join(w[i:i+n]) for i in range(0, len(w), n)]

def ts(s):
    h = int(s//3600); m = int(s%3600//60); sec = s%60
    return f"{h}:{m:02d}:{sec:05.2f}"

def build_ass(text, total, path):
    parts = chunks(text)
    weights = [max(len(p), 4) for p in parts]
    scale = total / sum(weights)
    t = 0.0
    lines = []
    for p, wgt in zip(parts, weights):
        d = wgt * scale
        col = random.choice(["&H00FFFF&", "&HFFFFFF&"])
        lines.append(
            f"Dialogue: 0,{ts(t)},{ts(t+d)},Cap,,0,0,0,,"
            f"{{\\an5\\pos(540,960)\\1c{col}\\fscx70\\fscy70\\t(0,140,\\fscx108\\fscy108)\\t(140,240,\\fscx100\\fscy100)}}{p}")
        t += d
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Noto Sans Devanagari,118,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,9,4,5,70,70,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")

async def tts(text, voice, out):
    await edge_tts.Communicate(text, voice, rate="+4%").save(out)

def render(name, voice):
    text = HOOK + " " + BODY
    audio = f"{name}.mp3"
    asyncio.run(tts(text, voice, audio))
    total = dur(audio)
    build_ass(text, total, f"{name}.ass")
    make_bg("bg.jpg")
    fps = 30
    frames = int(total*fps) + 30
    vf = (f"zoompan=z='min(1.0+0.0008*on,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
          f"d={frames}:s={W}x{H}:fps={fps},ass={name}.ass,format=yuv420p")
    subprocess.run(["ffmpeg","-y","-loop","1","-i","bg.jpg","-i",audio,
        "-vf",vf,"-t",f"{total+0.5:.2f}","-c:v","libx264","-preset","veryfast",
        "-c:a","aac","-b:a","160k","-shortest",f"{name}.mp4"],check=True)
    out = subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries",
        "stream=codec_name","-of","csv=p=0",f"{name}.mp4"],capture_output=True,text=True).stdout.strip()
    if not out:
        raise SystemExit("ERROR: audio missing in " + name)
    print("OK", name, "audio:", out, "duration:", round(total,1))

def concat(names, out):
    with open("list.txt", "w") as f:
        for n in names:
            f.write(f"file '{n}.mp4'\n")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i","list.txt","-c","copy",out],check=True)

if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS"):
        subprocess.run("sudo apt-get install -y fonts-noto-core", shell=True, check=True)
    names = []
    for n, v in VOICES.items():
        render("test_" + n, v)
        names.append("test_" + n)
    concat(names, "test.mp4")
    print("DONE test.mp4 (pehle Madhur, phir Swara)")
