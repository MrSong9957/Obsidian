# -*- coding: utf-8 -*-
"""给 GTA6 游戏开场（批次 K）的成片叠游戏界面：标题、菜单、HUD、地名、小地图和电子提示音。

用处
成片里不出文字（用户 2026-12-14 定的），界面文字在后期叠上去。这个脚本生成叠层并渲染。

用法
在工作区根目录运行：
    预览：python -I rules/视频制作补充/gta_ui_overlay.py preview <视频> <输出目录>
    渲染：python -I rules/视频制作补充/gta_ui_overlay.py render <超分视频> <成片.mp4>

预览：从视频里抽第 2、13、20、27.5 秒四帧，叠上界面，存四张 PNG 和一张四格总览。
输入的视频必须是 1920×1080、已经裁过水印的（例：审片版）。
渲染：超分文件（3416×1920）裁水印、缩到 1920×1080，叠界面，混入提示音，
响度抬到 −16 LUFS 附近，限幅。输出文件已存在时拒绝运行。

叠层文件（ASS 字幕、小地图 PNG、提示音 WAV）生成到系统临时目录的 zx_novel 下。
ffmpeg 在这个目录里运行，滤镜里只写文件名，不写盘符，省得转义冒号。
版面（1920×1080）：
- 0 到 4 秒：左上角标题 VICE LEGENDS 和小字 STREET EDITION。左边竖排四条菜单，第一条粉色高亮。
- 10 到 16 秒：右下角地名 VICE CITY · SUNSET。
- 16 到 24 秒：左上 WANTED 加五颗空心星，右上 CASH $88,000，左下圆形小地图，上方 OCEAN DRIVE。
- 24 到 30 秒：标题和菜单重新淡入，第 27 秒高亮条从第一条移到第二条。
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

FFMPEG_DIR = r"D:\Program Files (x86)\FFmpeg\ffmpeg-9.1-full_build\bin"
WORK = os.path.join(tempfile.gettempdir(), "zx_novel")
W, H, FPS = 1920, 1080, 24
DURATION = 30.05
MENU = ("SINGLE PLAYER", "MULTIPLAYER", "SETTINGS", "QUIT GAME")
PREVIEW_TIMES = (2, 13, 20, 27.5)
PINK = "&H00A53EFF"
BAR = "m 0 0 l 536 0 l 536 72 l 0 72"
ASS, PNG, WAV = "gta_ui.ass", "gta_minimap.png", "gta_cue.wav"
MAP_XY = (50, 730)
MAP_SHOW = (16, 24)
TARGET_LUFS = -16.0


def ffmpeg(*args):
    """在 WORK 里跑 ffmpeg。滤镜里的叠层文件只写文件名，别的路径都要传绝对路径。"""
    os.makedirs(WORK, exist_ok=True)
    exe = os.path.join(FFMPEG_DIR, "ffmpeg.exe")
    r = subprocess.run([exe, "-hide_banner", "-nostats", *args], cwd=WORK,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(r.stderr[-1500:])
    return r.stderr


def ffprobe(path):
    exe = os.path.join(FFMPEG_DIR, "ffprobe.exe")
    r = subprocess.run([exe, "-v", "error", "-show_entries",
                        "stream=codec_type,start_time:format=duration", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(r.stderr[-1500:])
    return json.loads(r.stdout)


def loudness(path):
    tail = ffmpeg("-i", path, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-")
    tail = tail[tail.rfind("Summary:"):]
    i = tail[tail.rfind("I:"):]
    return float(i[2:].split("LUFS")[0])


def ts(sec):
    return "%d:%02d:%05.2f" % (int(sec // 3600), int(sec % 3600 // 60), sec % 60)


def star(cx, cy, r):
    pts = []
    for k in range(10):
        a = math.radians(-90 + 36 * k)
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return "m " + " l ".join("%.1f %.1f" % p for p in pts)


def build_ass():
    ev = []

    def add(layer, start, end, style, text):
        ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, ts(start), ts(end), style, text))

    # 第一段：0 到 4 秒，标题和菜单
    add(2, 0.20, 4.00, "Title", "{\\an7\\pos(72,40)\\fad(500,400)}VICE LEGENDS")
    add(2, 0.35, 4.00, "Sub", "{\\an7\\pos(80,170)\\fad(500,400)\\fsp14}STREET EDITION")
    for i, item in enumerate(MENU):
        y = 564 + 100 * i
        add(0, 0.50, 4.00, "Shape", "{\\an7\\pos(64,%d)\\p1\\c&H000000&\\alpha&H66&\\fad(450,400)}%s{\\p0}" % (y, BAR))
        add(2, 0.50, 4.00, "Menu", "{\\pos(92,%d)\\fad(450,400)}%s" % (y + 36, item))
    add(1, 0.50, 4.00, "Shape", "{\\an7\\pos(64,564)\\p1\\c%s\\alpha&H18&\\fad(450,400)}%s{\\p0}" % (PINK, BAR))
    # 地名角标：10 到 16 秒
    add(2, 10.30, 15.70, "Place", "{\\an3\\pos(1860,1022)\\fad(500,500)\\alpha&H30&}VICE CITY · SUNSET")
    # HUD：16 到 24 秒
    hud = "\\fad(250,250)"
    add(2, 16.00, 24.00, "Hud", "{\\an7\\pos(60,36)%s}WANTED" % hud)
    for k in range(5):
        add(2, 16.00, 24.00, "Shape",
            "{\\an7\\pos(%d,90)\\p1\\bord2\\alpha&H18&\\1a&HFF&\\3c&HFFFFFF&%s}%s{\\p0}" % (60 + 46 * k, hud, star(19, 20, 18)))
    add(2, 16.00, 24.00, "Hud",
        "{\\an9\\pos(1860,36)%s\\fs30\\c&H00D6D6D6&}CASH  {\\fs46\\c&H00FFFFFF&}$88,000" % hud)
    add(2, 16.00, 24.00, "Hud", "{\\an8\\pos(200,722)%s\\fs28}OCEAN DRIVE" % hud)
    # 第五段：24 到 30 秒，标题和菜单重新淡入
    add(2, 24.30, 30.10, "Title", "{\\an7\\pos(72,40)\\fad(700,0)}VICE LEGENDS")
    add(2, 24.50, 30.10, "Sub", "{\\an7\\pos(80,170)\\fad(600,0)\\fsp14}STREET EDITION")
    for i, item in enumerate(MENU):
        y = 564 + 100 * i
        at = 24.50 + 0.12 * i
        add(0, at, 30.10, "Shape", "{\\an7\\pos(64,%d)\\p1\\c&H000000&\\alpha&H66&\\fad(400,0)}%s{\\p0}" % (y, BAR))
        add(2, at, 30.10, "Menu", "{\\pos(92,%d)\\fad(400,0)}%s" % (y + 36, item))
    # 高亮条下移的起止时间从这一行出现（24.50 秒）算起，所以是 2500 到 3200 毫秒
    add(1, 24.50, 30.10, "Shape",
        "{\\an7\\move(64,564,64,664,2500,3200)\\p1\\c%s\\alpha&H18&\\fad(400,0)}%s{\\p0}" % (PINK, BAR))

    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Impact,120,&H00FFFFFF,&H00FFFFFF,&H00141414,&H90000000,0,0,0,0,100,100,2,0,1,6,3,7,0,0,0,1
Style: Sub,Arial,36,&H00DCEEFF,&H00DCEEFF,&H00141414,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,7,0,0,0,1
Style: Menu,Arial,46,&H00FFFFFF,&H00FFFFFF,&H00141414,&H90000000,-1,0,0,0,100,100,1,0,1,3,1,4,0,0,0,1
Style: Hud,Arial,34,&H00FFFFFF,&H00FFFFFF,&H00141414,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,7,0,0,0,1
Style: Place,Arial,46,&H00FFFFFF,&H00FFFFFF,&H00141414,&H90000000,-1,0,0,0,100,100,2,0,1,4,2,7,0,0,0,1
Style: Shape,Arial,20,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(os.path.join(WORK, ASS), "w", encoding="utf-8") as fh:
        fh.write(head + "\n".join(ev) + "\n")


def build_map():
    s = 300
    base = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(base).ellipse((0, 0, s - 1, s - 1), fill=(12, 18, 26, 200), outline=(240, 240, 245, 210), width=4)
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(0, 190), (70, 170), (150, 185), (300, 150), (300, 300), (0, 300)], fill=(44, 96, 150, 170))
    road = (228, 228, 232, 190)
    d.line([(160, 0), (140, 300)], fill=road, width=7)
    for y in (80, 150, 220):
        d.line([(0, y + 8), (300, y - 8)], fill=road, width=5)
    d.line([(40, 0), (230, 300)], fill=road, width=4)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse((3, 3, s - 4, s - 4), fill=255)
    layer.putalpha(Image.composite(layer.split()[3], Image.new("L", (s, s), 0), mask))
    im = Image.alpha_composite(base, layer)
    d = ImageDraw.Draw(im)
    d.polygon([(150, 126), (136, 166), (150, 157), (164, 166)], fill=(255, 255, 255, 255), outline=(20, 20, 30, 255))
    d.ellipse((194, 209, 206, 221), fill=(255, 62, 165, 255), outline=(255, 255, 255, 230))
    im.save(os.path.join(WORK, PNG))


def build_cue():
    sr = 48000
    t = np.arange(int(DURATION * sr)) / sr
    cue = np.zeros_like(t)

    def tone(at, freq, decay, amp):
        tau = t - at
        m = tau >= 0
        cue[m] += amp * np.sin(2 * np.pi * freq * tau[m]) * np.exp(-decay * tau[m])

    def sweep(at, f0, f1, dur, amp):
        tau = t - at
        m = (tau >= 0) & (tau <= dur)
        ph = 2 * np.pi * (f0 * tau[m] + (f1 - f0) * tau[m] ** 2 / (2 * dur))
        cue[m] += amp * np.sin(ph) * np.sin(np.pi * tau[m] / dur)

    # 菜单选中（第 1 段）、HUD 出现、菜单淡入、高亮条下移
    tone(0.35, 1320, 28, 0.036)
    tone(0.45, 1760, 32, 0.030)
    tone(16.08, 880, 22, 0.030)
    tone(16.20, 1175, 24, 0.027)
    sweep(24.50, 520, 940, 0.35, 0.025)
    tone(27.05, 1500, 45, 0.032)
    pcm = (np.clip(cue, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(WORK, WAV), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(pcm.tobytes())


def graph(prep, map_input):
    """视频滤镜链。prep 是叠字幕之前对主画面做的事。map_input 是小地图 PNG 是第几个输入。"""
    return ("[0:v]%s[bg];"
            "[%d:v]format=rgba,fade=t=in:st=%d:d=0.3:alpha=1,fade=t=out:st=%d:d=0.3:alpha=1[map];"
            "[bg][map]overlay=%d:%d:enable='between(t,%d,%d)':shortest=1,format=yuv420p[v]"
            % (prep, map_input, MAP_SHOW[0], MAP_SHOW[1] - 0.3, MAP_XY[0], MAP_XY[1], MAP_SHOW[0], MAP_SHOW[1]))


def preview(video, out_dir):
    video, out_dir = os.path.abspath(video), os.path.abspath(out_dir)
    build_ass()
    build_map()
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for t in PREVIEW_TIMES:
        out = os.path.join(out_dir, "K-GTA6游戏开场界面样片-%04.1f秒.png" % t)
        if os.path.exists(out):
            sys.exit("输出已存在，不覆盖：" + out)
        ffmpeg("-copyts", "-ss", str(t), "-i", video, "-loop", "1", "-framerate", str(FPS), "-i", PNG,
               "-filter_complex", graph("ass=" + ASS, 1), "-map", "[v]", "-frames:v", "1", out)
        frames.append(out)
    sheet = os.path.join(out_dir, "K-GTA6游戏开场界面样片-四格总览.png")
    canvas = Image.new("RGB", (W, H))
    for i, f in enumerate(frames):
        canvas.paste(Image.open(f).convert("RGB").resize((W // 2, H // 2), Image.LANCZOS),
                     ((i % 2) * (W // 2), (i // 2) * (H // 2)))
    canvas.save(sheet)
    print("preview frames:", len(frames))


def mix(upscaled, gain, out):
    start = next(s for s in ffprobe(upscaled)["streams"] if s["codec_type"] == "audio").get("start_time", "0")
    try:
        start = float(start)
    except ValueError:
        start = 0.0
    ffmpeg("-y", "-i", upscaled, "-i", WAV, "-filter_complex",
           "[0:a]atrim=start=%.6f,asetpts=PTS-STARTPTS[main];"
           "[1:a]aformat=channel_layouts=stereo[cue];"
           "[main][cue]amix=inputs=2:duration=first:normalize=0,volume=%.1fdB,alimiter=limit=0.89:level=disabled[a]" % (start, gain),
           "-map", "[a]", "-ac", "2", "-c:a", "pcm_s16le", out)


def render(upscaled, out):
    upscaled, out = os.path.abspath(upscaled), os.path.abspath(out)
    if os.path.exists(out):
        sys.exit("输出已存在，不覆盖：" + out)
    build_ass()
    build_map()
    build_cue()
    mixed = os.path.join(WORK, "gta_mixed.wav")
    gain = TARGET_LUFS - loudness(upscaled)
    for _ in range(3):
        mix(upscaled, gain, mixed)
        got = loudness(mixed)
        print("gain %.1f dB -> %.1f LUFS" % (gain, got))
        if abs(got - TARGET_LUFS) <= 0.3:
            break
        gain += TARGET_LUFS - got
    ffmpeg("-y", "-i", upscaled, "-i", mixed, "-loop", "1", "-framerate", str(FPS), "-i", PNG,
           "-filter_complex", graph("setpts=PTS-STARTPTS,crop=3160:1776:128:0,scale=%d:%d:flags=lanczos,setsar=1,ass=%s" % (W, H, ASS), 2),
           "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print("saved", out)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "preview":
        preview(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 4 and sys.argv[1] == "render":
        render(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
