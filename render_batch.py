#!/usr/bin/env python3
"""Render batch 1 stok 1 bulan: 14 master x Logo A/D, 1080x1920.
Adegan berurutan Arab -> Latin -> Arti -> Motivasi mengikuti VO baku,
teks panjang dipecah per adegan agar tidak meluber. Musik nasyid bergilir."""
import json, subprocess, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
MUSIC = BASE / "assets"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
ARABIC = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
GOLD = (212, 175, 55, 255)
WHITE = (255, 255, 255, 255)
CREAM = (231, 229, 228, 255)

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())

def chunks(text, max_chars):
    words, out, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            out.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    return out

def wrap_fit(draw, text, font_path, start_size, max_w, max_h, arabic=False):
    size = start_size
    while size >= 30:
        font = ImageFont.truetype(font_path, size)
        # lebar rata-rata per karakter untuk perkiraan jumlah karakter per baris
        avg = draw.textlength("بسم الله الرحمن الرحيم" if arabic else "abcdefghijklmnopqrstuvwxyz", font=font) / (22 if arabic else 26)
        width = max(10, int(max_w / max(avg, 1)))
        lines = textwrap.wrap(text, width=width)
        line_h = int(size * 1.45)
        widest = max(draw.textlength(ln, font=font) for ln in lines)
        if widest <= max_w and len(lines) * line_h <= max_h:
            return font, lines, line_h
        size -= 2
    font = ImageFont.truetype(font_path, 30)
    return font, textwrap.wrap(text, width=40), 44

def overlay_png(path, judul, label, text, kind):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    jf = ImageFont.truetype(SANS, 54)
    w = d.textlength(judul, font=jf)
    d.text(((1080 - w) / 2, 292), judul, font=jf, fill=GOLD)
    lf = ImageFont.truetype(SANS_R, 34)
    w = d.textlength(label, font=lf)
    d.text(((1080 - w) / 2, 372), label, font=lf, fill=CREAM)
    conf = {
        "arab": (ARABIC, 60, WHITE, True),
        "latin": (SANS_R, 47, CREAM, False),
        "arti": (SANS, 47, WHITE, False),
        "motivasi": (SANS, 49, GOLD, False),
    }[kind]
    font, lines, line_h = wrap_fit(d, text, conf[0], conf[1], 900, 880, conf[3])
    block_h = len(lines) * line_h
    y = 500 + max(0, (900 - block_h) // 2)
    d.rounded_rectangle([60, y - 36, 1020, y + block_h + 30], radius=28, fill=(0, 0, 0, 110))
    for ln in lines:
        w = d.textlength(ln, font=font)
        d.text(((1080 - w) / 2, y), ln, font=font, fill=conf[2])
        y += line_h
    img.save(path)

def render(m, logo):
    a, b = m["ayat"]
    ayat = f"{a}" if a == b else f"{a}-{b}"
    name = f"{m['tanggal']}-{m['slot']}-al-isra-{ayat}-logo-{logo}.mp4"
    out = BASE / "hasil" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 100000:
        print("lewati", name, flush=True)
        return out
    vo_dir = BASE / "vo" / f"master{m['no']:02d}"
    sections = [
        ("arab", "Ayat", m["arab"], vo_dir / "vo-arab.mp3", 150),
        ("latin", "Latin", m["latin"], vo_dir / "vo-latin.mp3", 180),
        ("arti", "Artinya", m["arti"], vo_dir / "vo-arti.mp3", 230),
        ("motivasi", "Renungan", m["motivasi"], vo_dir / "vo-motivasi.mp3", 170),
    ]
    ov_dir = BASE / "kerja" / "overlay" / f"master{m['no']:02d}"
    ov_dir.mkdir(parents=True, exist_ok=True)
    segments, vo_starts, t = [], [], 1.2
    for kind, label, text, vo, max_chars in sections:
        d = dur(vo)
        vo_starts.append((vo, t))
        parts = chunks(text, max_chars)
        total_chars = sum(len(p) for p in parts)
        pt = t
        for i, part in enumerate(parts):
            pd = d * len(part) / total_chars
            png = ov_dir / f"{kind}-{i}.png"
            overlay_png(png, m["label"], label, part, kind)
            segments.append((png, pt, pt + pd + (0.9 if i == len(parts) - 1 else 0.05)))
            pt += pd
        t += d + 0.9
    total = t + 3.5
    logo_path = ASSETS / f"logo-{logo}.png"
    music = MUSIC / f"musik-{m['musik']}.mp3"
    # Komposit frame per adegan (latar+teks+logo) lalu concat: jauh lebih ringan
    # daripada overlay berlapis 1080x1920 di ffmpeg.
    frame_dir = BASE / "kerja" / "frame" / f"master{m['no']:02d}"
    frame_dir.mkdir(parents=True, exist_ok=True)
    bg = Image.open(ASSETS / "latar-fajar-gelap.jpg").convert("RGBA")
    lg = Image.open(logo_path).convert("RGBA")
    lg.thumbnail((170, 170))
    concat_lines = []
    for i, (png, s0, e0) in enumerate(segments):
        frame = frame_dir / f"logo{logo}-seg{i}.jpg"
        im = bg.copy()
        im.alpha_composite(Image.open(png))
        im.alpha_composite(lg, ((1080 - lg.width) // 2, 70))
        im.convert("RGB").save(frame, quality=88)
        dseg = (e0 - s0) + (1.2 if i == 0 else 0)
        if i == len(segments) - 1:
            dseg = total - s0
        concat_lines.append(f"file '{frame}'\nduration {dseg:.3f}")
    concat_lines.append(f"file '{frame_dir / f'logo{logo}-seg{len(segments)-1}.jpg'}'")
    list_path = frame_dir / f"concat-logo{logo}.txt"
    list_path.write_text("\n".join(concat_lines) + "\n")
    inputs = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
              "-stream_loop", "-1", "-i", str(music)]
    music_idx, vo_idx0 = 1, 2
    for vo, _ in vo_starts:
        inputs += ["-i", str(vo)]
    chain = "[0:v]fps=30,setsar=1,format=yuv420p[vout]"
    chain += f";[{music_idx}:a]volume=0.12,atrim=0:{total},afade=t=out:st={total-1.5}:d=1.5[mus]"
    for i, (_, s0) in enumerate(vo_starts):
        ms = int(round(s0 * 1000))
        chain += f";[{vo_idx0+i}:a]volume=2.0,adelay={ms}|{ms},apad[vo{i}]"
    chain += ";[mus]" + "".join(f"[vo{i}]" for i in range(len(vo_starts)))
    chain += f"amix=inputs={1+len(vo_starts)}:normalize=0[aout]"
    cmd = inputs + ["-filter_complex", chain, "-map", "[vout]", "-map", "[aout]",
                    "-t", str(total), "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
                    "-profile:v", "high", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-color_range", "tv", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2500:]); sys.exit(f"ffmpeg gagal {name}")
    print(f"{name} {total:.1f}dtk", flush=True)
    return out

if __name__ == "__main__":
    masters = json.load(open(BASE / "data/masters.json"))
    only = [int(x) for x in sys.argv[1:]] or None
    for m in masters:
        if only and m["no"] not in only:
            continue
        for logo in ("A", "D"):
            render(m, logo)
    print("render batch selesai")
