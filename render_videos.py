#!/usr/bin/env python3
"""Render the Luxedge India real estate videos.

Output: videos/*.mp4 at 1080x1920, 30 fps, with a generated music bed.
Runs on GitHub Actions (see .github/workflows/render.yml) or locally.
Needs: ffmpeg, Pillow, DejaVu fonts.
"""
import math
import os
import random
import struct
import subprocess
import wave

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(BASE, "build")
OUT = os.path.join(BASE, "videos")
os.makedirs(BUILD, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

W, H = 1080, 1920
SR = 44100
BPM = 116
BEAT = 60.0 / BPM
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
TOP = (9, 25, 48)
BOT = (22, 52, 92)
GOLD = (214, 178, 84)
WHITE = (255, 255, 255)
GREY = (196, 206, 222)
RESAMPLE = Image.Resampling.LANCZOS

_fonts = {}


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def background():
    img = Image.new("RGB", (W, H), TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(round(TOP[i] + (BOT[i] - TOP[i]) * t) for i in range(3)))
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([W - 330, H - 330, W + 330, H + 330], outline=(214, 178, 84, 40), width=5)
    rd.ellipse([W - 230, H - 230, W + 230, H + 230], outline=(214, 178, 84, 30), width=3)
    return Image.alpha_composite(img.convert("RGBA"), ring).convert("RGB")


def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= maxw:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def render_items(d, items, y):
    left = 110
    for it in items:
        kind = it[0]
        if kind == "kicker":
            f = font(BOLD, 46)
            for ln in wrap(d, it[1], f, W - 2 * left):
                d.text((left, y), ln, font=f, fill=GOLD)
                y += 60
            y += 30
        elif kind == "h1":
            f = font(BOLD, 84)
            for ln in wrap(d, it[1], f, W - 2 * left):
                d.text((left, y), ln, font=f, fill=WHITE)
                y += 100
            y += 44
        elif kind == "body":
            f = font(REG, 56)
            for ln in wrap(d, it[1], f, W - 2 * left):
                d.text((left, y), ln, font=f, fill=GREY)
                y += 74
            y += 40
        elif kind in ("bullet", "num"):
            f = font(REG, 58)
            marker = "\u2022" if kind == "bullet" else it[1] + "."
            tx = left + 90
            d.text((left, y), marker, font=font(BOLD, 58), fill=GOLD)
            for ln in wrap(d, it[-1], f, W - tx - left):
                d.text((tx, y), ln, font=f, fill=WHITE)
                y += 76
            y += 36
    return y


def scene(items):
    img = background()
    d = ImageDraw.Draw(img)
    d.text((110, 190), "LUXEDGE INDIA", font=font(BOLD, 46), fill=GOLD)
    d.rectangle([110, 262, 250, 268], fill=GOLD)
    render_items(d, items, 560)
    d.rectangle([110, H - 230, W - 110, H - 228], fill=(60, 84, 120))
    d.text((110, H - 190), "Independent property advisory  |  India", font=font(REG, 38), fill=GREY)
    return img


# Closing card with the three platform logos (drawn here, not official artwork).
ICON = 240
SS = 4
STOPS = [(0.0, (254, 218, 117)), (0.25, (250, 126, 30)), (0.5, (214, 41, 118)),
         (0.75, (150, 47, 191)), (1.0, (79, 91, 213))]


def grad(t):
    for (t0, c0), (t1, c1) in zip(STOPS, STOPS[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return tuple(round(c0[i] + (c1[i] - c0[i]) * u) for i in range(3))
    return STOPS[-1][1]


def logo_youtube():
    s = ICON * SS
    h = int(ICON * 0.72) * SS
    im = Image.new("RGBA", (s, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, h - 1], radius=int(0.22 * h), fill=(255, 0, 0, 255))
    cx, cy = s / 2, h / 2
    d.polygon([(cx - 0.09 * s, cy - 0.2 * h), (cx - 0.09 * s, cy + 0.2 * h), (cx + 0.13 * s, cy)],
              fill=(255, 255, 255, 255))
    return im.resize((ICON, int(ICON * 0.72)), RESAMPLE)


def logo_instagram():
    s = ICON * SS
    base = Image.new("RGB", (s, s))
    px = base.load()
    for y in range(s):
        for x in range(s):
            px[x, y] = grad((x + (s - y)) / (2 * s))
    im = base.convert("RGBA")
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(0.22 * s), fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    white = (255, 255, 255, 255)
    inset = int(0.2 * s)
    d.rounded_rectangle([inset, inset, s - inset, s - inset], radius=int(0.18 * s),
                        outline=white, width=int(0.07 * s))
    r = int(0.18 * s)
    c = s / 2
    d.ellipse([c - r, c - r, c + r, c + r], outline=white, width=int(0.07 * s))
    dr = int(0.045 * s)
    dx, dy = 0.74 * s, 0.26 * s
    d.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=white)
    return im.resize((ICON, ICON), RESAMPLE)


def logo_facebook():
    s = ICON * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=(24, 119, 242, 255))
    f = font(BOLD, int(s * 0.95))
    bb = d.textbbox((0, 0), "f", font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((s - tw) / 2 - bb[0] + s * 0.03, (s - th) / 2 - bb[1]), "f", font=f, fill=(255, 255, 255, 255))
    return im.resize((ICON, ICON), RESAMPLE)


def follow_scene():
    base = scene([("kicker", "FOLLOW LUXEDGE INDIA"), ("h1", "Follow for straight answers.")]).convert("RGBA")
    d = ImageDraw.Draw(base)
    row_cy = 1080
    tiles = [(180, logo_youtube(), "@luxedgeindia"),
             (540, logo_instagram(), "@luxedgeindia"),
             (900, logo_facebook(), "Luxedge India")]
    for cx, icon, handle in tiles:
        base.alpha_composite(icon, (int(cx - icon.width / 2), int(row_cy - icon.height / 2)))
        d.text((cx, 1240), handle, font=font(REG, 40), fill=GREY, anchor="mt")
    return base.convert("RGB")


# Scenes: (id, seconds, items). items=None means the closing logo card.
VIDEOS = [
    ("luxedge_explainer_v2.mp4", [
        ("s1", 5, [("kicker", "THINKING OF BUYING A HOME IN INDIA?"),
                   ("h1", "Here is what Luxedge India does.")]),
        ("s2", 7, [("kicker", "WHO WE ARE"),
                   ("h1", "An independent property advisory."),
                   ("body", "We are not the developer's official website or channel.")]),
        ("s3", 8, [("kicker", "WHAT WE DO"),
                   ("h1", "We help you choose the right home."),
                   ("bullet", "Shortlist homes by budget, area and needs"),
                   ("bullet", "Compare floor plans, prices and payment plans"),
                   ("bullet", "Answer your questions before you visit")]),
        ("s4", 8, [("kicker", "HOW IT WORKS"),
                   ("num", "1", "Tell us what you need"),
                   ("num", "2", "We shortlist the options"),
                   ("num", "3", "We arrange site visits, if you want them")]),
        ("s5", 7, None),
    ]),
    ("luxedge_carpet_area_v1.mp4", [
        ("s1", 5, [("kicker", "BEFORE YOU COMPARE PRICES"),
                   ("h1", "Carpet, built-up or super built-up: what's the difference?")]),
        ("s2", 7, [("kicker", "CARPET AREA"),
                   ("h1", "The usable floor area inside your walls."),
                   ("body", "Under RERA, it leaves out balconies, open terraces and outer walls. Compare homes on this number.")]),
        ("s3", 7, [("kicker", "SUPER BUILT-UP AREA"),
                   ("h1", "Adds shared spaces on top."),
                   ("body", "Lobbies, lifts and staircases are counted too. A rate per sq ft on this figure looks lower, so check the carpet area before you decide.")]),
        ("s4", 8, [("kicker", "THE RULE"),
                   ("h1", "Compare the price per carpet sq ft."),
                   ("bullet", "Get the carpet area in writing, from the builder"),
                   ("bullet", "Check it against the agreement"),
                   ("bullet", "Add stamp duty, registration and GST to the total cost")]),
        ("s5", 7, None),
    ]),
    ("luxedge_buy_checks_v1.mp4", [
        ("s1", 5, [("kicker", "BEFORE YOU BOOK A HOME"),
                   ("h1", "5 checks before you commit.")]),
        ("s2", 9, [("kicker", "CHECK THESE FIRST"),
                   ("bullet", "Is the project RERA registered? Search it on the MahaRERA website."),
                   ("bullet", "Is the title clear? Have a lawyer check the papers."),
                   ("bullet", "Is there an occupancy certificate? For under-construction homes, check the possession date in the agreement.")]),
        ("s3", 8, [("kicker", "CHECK THE NUMBERS"),
                   ("h1", "Ask for the total cost in writing."),
                   ("body", "Price, stamp duty, registration, GST, parking and maintenance charges can all be extra.")]),
        ("s4", 8, [("kicker", "BEFORE YOU PAY"),
                   ("h1", "Read the payment plan line by line."),
                   ("body", "Know when each instalment is due, and what happens if you pay late. This is general information, not legal advice.")]),
        ("s5", 7, None),
    ]),
]


# Music bed: 116 BPM, C major loop (I-V-vi-IV), generated here, no sampled audio.
BARS = [
    {"arp": [72, 76, 79], "bass": 36},
    {"arp": [79, 83, 86], "bass": 43},
    {"arp": [72, 76, 81], "bass": 45},
    {"arp": [77, 81, 84], "bass": 41},
]


def midi_hz(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def add_tone(buf, start, freq, amp, decay, length, harm2=0.0, harm3=0.0):
    i0 = int(start * SR)
    n = int(min(length, decay * 5) * SR)
    w = 2.0 * math.pi * freq / SR
    for k in range(n):
        idx = i0 + k
        if idx >= len(buf):
            break
        t = k / SR
        env = math.exp(-t / decay) * min(1.0, t / 0.004)
        buf[idx] += amp * env * (math.sin(w * k) + harm2 * math.sin(2 * w * k) + harm3 * math.sin(3 * w * k))


def add_kick(buf, start):
    i0 = int(start * SR)
    phase = 0.0
    for k in range(int(0.4 * SR)):
        idx = i0 + k
        if idx >= len(buf):
            break
        t = k / SR
        f = 48.0 + 120.0 * math.exp(-t * 28.0)
        phase += 2.0 * math.pi * f / SR
        buf[idx] += 0.95 * math.exp(-t * 9.0) * math.sin(phase)


def add_noise(buf, start, decay, amp, rnd):
    i0 = int(start * SR)
    prev = 0.0
    for k in range(int(decay * 6 * SR)):
        idx = i0 + k
        if idx >= len(buf):
            break
        x = rnd.uniform(-1.0, 1.0)
        y = x - prev
        prev = x
        buf[idx] += amp * math.exp(-(k / SR) / decay) * y


def build_music(seconds, seed=7):
    rnd = random.Random(seed)
    total = int(seconds * SR)
    buf = [0.0] * total
    bar_len = 4 * BEAT
    for bar_i in range(int(math.ceil(seconds / bar_len)) + 1):
        bar_t = bar_i * bar_len
        if bar_t >= seconds:
            break
        chord = BARS[bar_i % len(BARS)]
        for b in range(4):
            add_kick(buf, bar_t + b * BEAT)
        for b in (1, 3):
            add_noise(buf, bar_t + b * BEAT, 0.09, 0.32, rnd)
        for e in range(8):
            add_noise(buf, bar_t + e * BEAT / 2 + BEAT / 4, 0.03, 0.12, rnd)
        pattern = [0, 0, 12, 0, 0, 0, 12, 0]
        for e in range(8):
            add_tone(buf, bar_t + e * BEAT / 2, midi_hz(chord["bass"] + pattern[e]), 0.38, 0.16, 0.2, harm2=0.25)
        arp = chord["arp"]
        seq = [arp[0], arp[1], arp[2], arp[1]]
        for s16 in range(16):
            add_tone(buf, bar_t + s16 * BEAT / 4, midi_hz(seq[s16 % 4]), 0.16, 0.12, 0.35, harm2=0.5, harm3=0.25)
    fade_in = int(0.3 * SR)
    fade_out = int(1.2 * SR)
    for i in range(total):
        g = 1.0
        if i < fade_in:
            g = i / fade_in
        if i > total - fade_out:
            g *= (total - i) / fade_out
        buf[i] *= g
    peak = max(abs(x) for x in buf) or 1.0
    scale = 0.89 / peak
    return [x * scale for x in buf]


def write_wav(path, mono):
    frames = bytearray()
    for x in mono:
        v = int(max(-1.0, min(1.0, x)) * 32767)
        frames += struct.pack("<hh", v, v)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(frames))


def run(cmd):
    subprocess.run(cmd, check=True)


def encode_scene(png, dur, out_path):
    tmp = out_path[:-4] + ".tmp.mp4"
    vf = "format=yuv420p,loop=-1:1,trim=duration=%s,fade=t=in:st=0:d=0.5,fade=t=out:st=%s:d=0.6" % (dur, dur - 0.6)
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "30", "-i", png,
         "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-r", "30", tmp])
    os.replace(tmp, out_path)


def render_video(filename, scenes):
    seconds = sum(dur for _, dur, _ in scenes)
    clip_dir = os.path.join(BUILD, filename[:-4])
    os.makedirs(clip_dir, exist_ok=True)
    clips = []
    for sid, dur, items in scenes:
        png = os.path.join(clip_dir, sid + ".png")
        (follow_scene() if items is None else scene(items)).save(png)
        clip = os.path.join(clip_dir, sid + ".mp4")
        encode_scene(png, dur, clip)
        clips.append(sid + ".mp4")
    listfile = os.path.join(clip_dir, "list.txt")
    with open(listfile, "w") as fh:
        for c in clips:
            fh.write("file '%s'\n" % c)
    silent = os.path.join(clip_dir, "silent.mp4")
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", listfile, "-c", "copy", silent])
    wav = os.path.join(clip_dir, "music.wav")
    write_wav(wav, build_music(seconds))
    final_tmp = os.path.join(clip_dir, "final.mp4")
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", silent, "-i", wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-shortest", final_tmp])
    os.replace(final_tmp, os.path.join(OUT, filename))
    print("rendered", filename, seconds, "seconds")


if __name__ == "__main__":
    for name, scenes in VIDEOS:
        render_video(name, scenes)
