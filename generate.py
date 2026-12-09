#!/usr/bin/env python3
"""Astral Age — pilot serial fantasi 80s New Age space magic.

Program ini menulis satu video MP4 vertikal (720x1280, 48 detik, 10 fps)
seluruhnya dari prosedur: langit nebula, geometri chrome, sigil bercahaya,
seorang hooded traveller orisinal, dan synth pad orisinal. Tidak ada aset
luar: tidak ada klip, foto, musik, logo, atau karakter pinjaman. Semua frame
digambar dengan PIL/numpy, semua suara disintesis dengan numpy, lalu
digabungkan dengan ffmpeg.

Jalankan:  python3 generate.py
Keluaran:  video.mp4  (dan audio.wav sebagai perantara)
"""

import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 10
DURATION = 48.0
N_FRAMES = int(DURATION * FPS)          # 480
SHOT_LEN = 6.0                          # 8 shot x 6 detik
N_SHOTS = 8
OUT_VIDEO = "video.mp4"
OUT_AUDIO = "audio.wav"

rng = random.Random(1987)
np_rng = np.random.default_rng(1987)

# Palet 80s New Age: ungu dalam, magenta nebula, cyan chrome, emas sigil.
INK = (10, 6, 34)
VIOLET = (88, 40, 160)
MAGENTA = (214, 74, 190)
CYAN = (110, 240, 255)
GOLD = (255, 196, 110)
CLOAK = (26, 14, 60)
RIM = (140, 245, 255)

FONT_BIG = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


# ---------------------------------------------------------------- nebula ----
def build_nebula():
    """Kanvas nebula 1080x1920: gradien vertikal + awan warna radial + bintang."""
    nw, nh = 1080, 1920
    yy, xx = np.mgrid[0:nh, 0:nw].astype(np.float32)
    # Langit dasar: biru gelap di atas, ungu pekat di bawah.
    top = np.array([16, 10, 52], np.float32)
    mid = np.array([52, 18, 96], np.float32)
    bot = np.array([24, 8, 48], np.float32)
    t = (yy / nh)[..., None]
    base = np.where(t < 0.55, lerp(top, mid, t / 0.55), lerp(mid, bot, (t - 0.55) / 0.45))
    # Awan nebula: beberapa gumpalan radial lembut.
    blobs = [
        (0.30, 0.22, 420, (150, 60, 170)),
        (0.72, 0.30, 380, (40, 120, 190)),
        (0.55, 0.55, 460, (190, 70, 150)),
        (0.25, 0.72, 360, (60, 60, 160)),
        (0.80, 0.80, 400, (140, 50, 120)),
        (0.48, 0.10, 300, (90, 140, 200)),
    ]
    img = base.copy()
    for fx, fy, rad, col in blobs:
        d2 = ((xx - fx * nw) ** 2 + (yy - fy * nh) ** 2) / (rad * rad)
        glow = np.exp(-d2 * 1.6)[..., None]
        img = img + glow * (np.array(col, np.float32) - img) * 0.55
    # Kabut halus: noise yang diblur.
    noise = np_rng.random((nh // 6, nw // 6)).astype(np.float32)
    nz = np.array(Image.fromarray((noise * 255).astype(np.uint8)).resize((nw, nh), Image.BILINEAR), np.float32) / 255.0
    img = img + (nz[..., None] - 0.5) * 26
    arr = np.clip(img, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(arr, "RGB")
    # Bintang: titik-titik putih/cyan dengan ukuran acak.
    stars = []
    for _ in range(420):
        x = rng.uniform(0, nw)
        y = rng.uniform(0, nh * 0.92)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        c = rng.choice([(255, 255, 255), (200, 240, 255), (255, 220, 180)])
        ph = rng.uniform(0, 6.28)
        stars.append((x, y, r, c, ph))
    return canvas, stars


NEBULA, STARS = build_nebula()


def glow_sprite(size, color):
    """Lingkaran radial bercahaya, dipakai ulang untuk orb, sigil, dan bintang."""
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2)
    a = np.clip(1 - d, 0, 1) ** 2.2
    arr = np.zeros((s, s, 4), np.uint8)
    for i in range(3):
        arr[..., i] = color[i]
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


GLOW_CYAN = glow_sprite(256, (120, 235, 255))
GLOW_MAG = glow_sprite(256, (230, 110, 220))
GLOW_GOLD = glow_sprite(256, (255, 205, 130))
GLOW_WHITE = glow_sprite(256, (255, 255, 255))


def paste_glow(frame, sprite, cx, cy, size, alpha=1.0):
    """Tempel sprite cahaya di tengah (cx, cy) dengan ukuran `size`."""
    sp = sprite.resize((size, size), Image.BILINEAR)
    if alpha < 1.0:
        a = sp.split()[3].point(lambda v: int(v * alpha))
        sp.putalpha(a)
    frame.alpha_composite(sp, (int(cx - size / 2), int(cy - size / 2)))


def chrome_gradient():
    """Gradien chrome vertikal: perak -> cyan -> ungu -> perak."""
    stops = [(235, 245, 255), (170, 225, 255), (120, 160, 230),
             (90, 60, 160), (190, 200, 255), (235, 245, 255)]
    grad = Image.new("RGB", (8, 256))
    px = grad.load()
    for y in range(256):
        f = y / 255 * (len(stops) - 1)
        i = min(int(f), len(stops) - 2)
        fr = f - i
        c = tuple(int(lerp(stops[i][k], stops[i + 1][k], fr)) for k in range(3))
        for x in range(8):
            px[x, y] = c
    return grad.resize((W, H))


CHROME = chrome_gradient()


def fill_poly_chrome(frame, points, outline=None, width=3):
    """Isi poligon dengan gradien chrome lewat mask."""
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    frame.paste(CHROME, (0, 0), mask)
    if outline:
        ImageDraw.Draw(frame).line(points + [points[0]], fill=outline, width=width, joint="curve")


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = np.clip((d - 0.55) * 260, 0, 150).astype(np.uint8)
    ov = np.zeros((H, W, 4), np.uint8)
    ov[..., 3] = a
    return Image.fromarray(ov, "RGBA")


VIGNETTE = vignette()

# ------------------------------------------------------------- traveller ----
def draw_traveller(frame, cx, ground_y, scale, t, pose="stand", flip=False):
    """Hooded traveller orisinal — desain yang sama di semua shot.

    Jubah ungu pekat dengan tepi cyan bercahaya, tudung menutupi wajah,
    dua mata emas menyala, tongkat dengan orb cyan. `scale` = tinggi figur
    dalam piksel; `pose`: stand | reach | walk | kneel.
    """
    s = scale
    dr = ImageDraw.Draw(frame)
    sx = -1 if flip else 1
    # Bayangan kaki.
    dr.ellipse([cx - 0.30 * s, ground_y - 6, cx + 0.30 * s, ground_y + 10],
               fill=(0, 0, 0, 120))
    # Jubah: segitiga lebar dengan ujung bergelombang.
    hem_y = ground_y
    sh_y = ground_y - 0.78 * s
    hip_y = ground_y - 0.30 * s
    cloak = [
        (cx - 0.30 * s, hem_y), (cx - 0.24 * s, hip_y),
        (cx - 0.13 * s, sh_y), (cx + 0.13 * s, sh_y),
        (cx + 0.24 * s, hip_y), (cx + 0.30 * s, hem_y),
        (cx + 0.15 * s, hem_y - 0.03 * s), (cx, hem_y + 0.02 * s),
        (cx - 0.15 * s, hem_y - 0.03 * s),
    ]
    dr.polygon(cloak, fill=CLOAK + (255,))
    # Lipatan jubah: garis-garis vertikal gelap.
    for fx in (-0.16, -0.05, 0.06, 0.17):
        dr.line([(cx + fx * s, sh_y + 0.10 * s), (cx + fx * s * 1.25, hem_y - 0.05 * s)],
                fill=(12, 6, 34, 255), width=max(2, int(0.012 * s)))
    # Tepi jubah bercahaya (rim light) di sisi kanan.
    rim = [(cx + 0.13 * s, sh_y), (cx + 0.24 * s, hip_y),
           (cx + 0.30 * s, hem_y), (cx + 0.15 * s, hem_y - 0.03 * s)]
    dr.line(rim, fill=RIM + (255,), width=max(2, int(0.016 * s)), joint="curve")
    # Tudung: kerucut membulat di atas bahu.
    hood_cx, hood_cy = cx, sh_y - 0.10 * s
    hood = [(cx - 0.14 * s, sh_y + 0.02 * s), (cx - 0.11 * s, hood_cy - 0.10 * s),
            (cx + 0.02 * s, hood_cy - 0.16 * s), (cx + 0.12 * s, hood_cy - 0.06 * s),
            (cx + 0.14 * s, sh_y + 0.02 * s)]
    dr.polygon(hood, fill=(20, 10, 48, 255))
    dr.line(hood + [hood[0]], fill=RIM + (200,), width=max(2, int(0.012 * s)), joint="curve")
    # Wajah bayangan + dua mata emas.
    face_cy = hood_cy - 0.02 * s
    dr.ellipse([cx - 0.075 * s, face_cy - 0.045 * s, cx + 0.075 * s, face_cy + 0.06 * s],
               fill=(5, 2, 16, 255))
    for ex in (-0.032, 0.032):
        paste_glow(frame, GLOW_GOLD, cx + ex * s, face_cy, int(0.05 * s), 0.9)
        dr.ellipse([cx + (ex - 0.012) * s, face_cy - 0.008 * s,
                    cx + (ex + 0.012) * s, face_cy + 0.008 * s],
                   fill=GOLD + (255,))
    # Sigil kecil di dada: lingkaran + titik.
    sig_y = sh_y + 0.22 * s
    dr.ellipse([cx - 0.035 * s, sig_y - 0.035 * s, cx + 0.035 * s, sig_y + 0.035 * s],
               outline=(255, 200, 120, 255), width=max(2, int(0.010 * s)))
    dr.ellipse([cx - 0.010 * s, sig_y - 0.010 * s, cx + 0.010 * s, sig_y + 0.010 * s],
               fill=GOLD + (255,))
    # Tongkat di tangan kanan + orb; lengan digambar agar tongkat menempel.
    staff_x = cx + 0.315 * s * sx
    top_y = ground_y - 1.02 * s
    if pose == "reach":
        top_y = ground_y - 1.18 * s
        staff_x = cx + 0.36 * s * sx
    dr.line([(cx + 0.08 * s * sx, sh_y + 0.16 * s),
             (staff_x, sh_y + 0.38 * s)],
            fill=CLOAK + (255,), width=max(3, int(0.045 * s)))
    dr.line([(staff_x, ground_y), (staff_x, top_y)], fill=(60, 40, 110, 255),
            width=max(3, int(0.018 * s)))
    paste_glow(frame, GLOW_CYAN, staff_x, top_y - 0.02 * s, int(0.22 * s), 0.95)
    dr.ellipse([staff_x - 0.045 * s, top_y - 0.065 * s,
                staff_x + 0.045 * s, top_y + 0.025 * s],
               fill=(200, 250, 255, 255), outline=CYAN + (255,),
               width=max(2, int(0.012 * s)))
    # Lengan terangkat pada pose reach.
    if pose == "reach":
        ax = cx + 0.10 * s * sx
        dr.line([(ax, sh_y + 0.12 * s), (cx + 0.26 * s * sx, sh_y - 0.22 * s)],
                fill=CLOAK + (255,), width=max(3, int(0.05 * s)))
        paste_glow(frame, GLOW_GOLD, cx + 0.28 * s * sx, sh_y - 0.24 * s,
                   int(0.12 * s), 0.8)
    # Langkah pada pose walk: ujung jubah bergeser.
    if pose == "walk":
        step = math.sin(t * 4.0) * 0.05 * s
        dr.polygon([(cx - 0.30 * s, hem_y), (cx - 0.10 * s, hem_y),
                    (cx - 0.05 * s + step, hem_y - 0.10 * s)],
                   fill=(16, 8, 40, 255))


# ----------------------------------------------------------------- sigil ----
def draw_sigil(frame, cx, cy, r, t, color=(255, 200, 120), alpha=0.9):
    """Sigil mandala orisinal: cincin ganda, 12 spoke, rune tick, titik orbit."""
    dr = ImageDraw.Draw(frame)
    a = int(255 * alpha)
    col = color + (a,)
    # Cahaya latar.
    paste_glow(frame, GLOW_GOLD if color[0] > 200 else GLOW_CYAN,
               cx, cy, int(r * 3.2), 0.35 * alpha)
    for rr, wdt in ((r, 4), (r * 0.82, 2), (r * 0.55, 2)):
        dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=wdt)
    # 12 spoke berputar perlahan.
    for k in range(12):
        ang = t * 0.25 + k * math.pi / 6
        x1 = cx + math.cos(ang) * r * 0.55
        y1 = cy + math.sin(ang) * r * 0.55
        x2 = cx + math.cos(ang) * r * 0.82
        y2 = cy + math.sin(ang) * r * 0.82
        dr.line([(x1, y1), (x2, y2)], fill=col, width=3)
        # Rune tick: garis pendek tegak lurus di ujung spoke.
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        px, py = -math.sin(ang) * 7, math.cos(ang) * 7
        dr.line([(mx - px, my - py), (mx + px, my + py)], fill=col, width=2)
    # Segitiga dalam berputar berlawanan arah.
    for sgn in (1, -1):
        pts = []
        for k in range(3):
            ang = -t * 0.35 * sgn + k * 2 * math.pi / 3 + math.pi / 2
            pts.append((cx + math.cos(ang) * r * 0.42, cy + math.sin(ang) * r * 0.42))
        dr.line(pts + [pts[0]], fill=col, width=3, joint="curve")
    # Titik orbit.
    for k in range(3):
        ang = t * 0.6 + k * 2 * math.pi / 3
        ox = cx + math.cos(ang) * r * 0.68
        oy = cy + math.sin(ang) * r * 0.68
        paste_glow(frame, GLOW_WHITE, ox, oy, 16, 0.9)
    # Inti.
    paste_glow(frame, GLOW_WHITE, cx, cy, int(r * 0.5), 0.8)
    dr.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 255, 255, 255))


# -------------------------------------------------------- chrome geometry ----
def draw_pyramid(frame, cx, cy, size, t):
    """Piramida chrome melayang: dua sisi + garis tepi + cahaya bawah."""
    s = size
    bob = math.sin(t * 0.8) * 10
    top = (cx, cy - 0.62 * s + bob)
    bl = (cx - 0.55 * s, cy + 0.34 * s + bob)
    br = (cx + 0.55 * s, cy + 0.34 * s + bob)
    mid = (cx, cy + 0.34 * s + bob)
    fill_poly_chrome(frame, [top, bl, mid], outline=(220, 245, 255, 255), width=3)
    fill_poly_chrome(frame, [top, mid, br], outline=(160, 220, 255, 255), width=3)
    dr = ImageDraw.Draw(frame)
    dr.line([top, bl, br, top], fill=(255, 255, 255, 220), width=3, joint="curve")
    paste_glow(frame, GLOW_CYAN, cx, cy + 0.42 * s + bob, int(s * 0.9), 0.4)


def draw_torus(frame, cx, cy, rx, ry, t, tilt=0.5):
    """Torus chrome: elips luar + dalam, garis sorot berputar."""
    dr = ImageDraw.Draw(frame)
    for k, (rrx, rry, wdt) in enumerate(((rx, ry, 10), (rx * 0.82, ry * 0.82, 6))):
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse([cx - rrx, cy - rry, cx + rrx, cy + rry], outline=255, width=wdt)
        frame.paste(CHROME, (0, 0), mask)
    # Sorot: busur terang yang berputar.
    ang = t * 0.7
    for k in range(6):
        a0 = ang + k * 0.35
        a1 = a0 + 0.5
        dr.arc([cx - rx, cy - ry, cx + rx, cy + ry],
               start=math.degrees(a0), end=math.degrees(a1),
               fill=(255, 255, 255, 220), width=5)


def draw_cube(frame, cx, cy, size, t):
    """Kubus chrome garis: dua persegi offset + penghubung."""
    s = size
    off = 0.28 * s
    rot = math.sin(t * 0.5) * 0.12
    c = math.cos(rot)
    p1 = [(cx - s / 2, cy - s / 2), (cx + s / 2, cy - s / 2),
          (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2)]
    p2 = [(cx - s / 2 + off * c, cy - s / 2 - off), (cx + s / 2 + off * c, cy - s / 2 - off),
          (cx + s / 2 + off * c, cy + s / 2 - off), (cx - s / 2 + off * c, cy + s / 2 - off)]
    dr = ImageDraw.Draw(frame)
    for pts in (p1, p2):
        dr.line(pts + [pts[0]], fill=(200, 240, 255, 230), width=4, joint="curve")
    for a, b in zip(p1, p2):
        dr.line([a, b], fill=(140, 200, 255, 180), width=3)


def draw_portal(frame, cx, cy, r, t):
    """Pusaran portal: busur spiral cyan-magenta berputar ke dalam."""
    dr = ImageDraw.Draw(frame)
    paste_glow(frame, GLOW_MAG, cx, cy, int(r * 3.4), 0.5)
    for k in range(9):
        frac = k / 9
        rr = r * (1 - frac * 0.75)
        a0 = t * 1.2 + k * 0.9
        a1 = a0 + 2.4
        col = (int(lerp(110, 230, frac)), int(lerp(240, 110, frac)), 255, 230)
        dr.arc([cx - rr, cy - rr, cx + rr, cy + rr],
               start=math.degrees(a0), end=math.degrees(a1),
               fill=col, width=max(2, int(10 - frac * 6)))
    paste_glow(frame, GLOW_WHITE, cx, cy, int(r * 0.7), 0.9)


def draw_horizon(frame, y, t):
    """Cakrawala: garis cahaya + lantai reflektif gradien."""
    dr = ImageDraw.Draw(frame)
    dr.line([(0, y), (W, y)], fill=(150, 220, 255, 200), width=3)
    floor = Image.new("RGBA", (W, H - y), (0, 0, 0, 0))
    fd = ImageDraw.Draw(floor)
    for i in range(0, H - y, 6):
        a = int(70 * (1 - i / (H - y)) ** 2)
        fd.line([(0, i), (W, i)], fill=(90, 60, 180, a), width=6)
    frame.alpha_composite(floor, (0, y))
    # Pantulan sigil samar di lantai.
    paste_glow(frame, GLOW_CYAN, W // 2, y + 90, 260, 0.18)

# ------------------------------------------------------------------ shots ----
def base_frame(t, drift_x=0.0, drift_y=0.0, zoom=1.0):
    """Langit nebula + bintang berkelip, dengan drift/zoom pelan."""
    nw, nh = NEBULA.size
    cw, ch = int(W / zoom), int(H / zoom)
    cx = (nw - cw) / 2 + drift_x * 60
    cy = (nh - ch) / 2 + drift_y * 60
    crop = NEBULA.crop((int(cx), int(cy), int(cx + cw), int(cy + ch)))
    frame = crop.resize((W, H), Image.BILINEAR).convert("RGBA")
    dr = ImageDraw.Draw(frame)
    # Bintang berkelip di atas nebula.
    for (sx, sy, r, col, ph) in STARS:
        bx = sx / nw * W + drift_x * 20
        by = sy / nh * H + drift_y * 20
        tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 1.7 + ph))
        a = int(255 * tw)
        dr.ellipse([bx - r, by - r, bx + r, by + r], fill=col + (a,))
    return frame


def shot_frame(shot, lt, t):
    """Satu frame dari shot `shot` pada waktu lokal `lt` (detik)."""
    if shot == 0:  # Pembuka: traveller di punggung bukit, sigil di langit.
        f = base_frame(t, drift_x=math.sin(t * 0.05) * 0.3, zoom=1.05)
        draw_sigil(f, W * 0.68, H * 0.24, 95, t, color=(255, 200, 120))
        paste_glow(f, GLOW_MAG, W * 0.2, H * 0.16, 320, 0.35)
        draw_horizon(f, int(H * 0.74), t)
        draw_traveller(f, W * 0.42, int(H * 0.78), 300, t, pose="stand")
    elif shot == 1:  # Close-up traveller: tudung, mata emas, orb.
        f = base_frame(t, zoom=1.35, drift_y=-0.4)
        draw_sigil(f, W * 0.78, H * 0.22, 70, t, color=(120, 235, 255), alpha=0.7)
        paste_glow(f, GLOW_CYAN, W * 0.5, H * 0.42, 520, 0.35)
        draw_traveller(f, W * 0.5, int(H * 0.92), 640, t, pose="stand")
        draw_horizon(f, int(H * 0.90), t)
    elif shot == 2:  # Piramida chrome di atas laut nebula.
        f = base_frame(t, drift_x=-0.4, zoom=1.0)
        draw_pyramid(f, W * 0.5, H * 0.34, 300, t)
        draw_cube(f, W * 0.16, H * 0.20, 110, t)
        draw_cube(f, W * 0.86, H * 0.58, 80, t + 2)
        draw_horizon(f, int(H * 0.72), t)
        draw_traveller(f, W * 0.30, int(H * 0.76), 210, t, pose="stand", flip=True)
    elif shot == 3:  # Mandala sigil besar, traveller menjangkau.
        f = base_frame(t, zoom=1.15, drift_y=0.3)
        draw_sigil(f, W * 0.5, H * 0.36, 210, t, color=(255, 200, 120))
        draw_horizon(f, int(H * 0.76), t)
        draw_traveller(f, W * 0.5, int(H * 0.80), 260, t, pose="reach")
    elif shot == 4:  # Torus chrome + jembatan cahaya, traveller berjalan.
        f = base_frame(t, drift_x=0.5, zoom=1.1)
        draw_torus(f, W * 0.5, H * 0.30, 250, 95, t)
        draw_horizon(f, int(H * 0.70), t)
        dr = ImageDraw.Draw(f)
        # Jembatan cahaya diagonal.
        for i in range(5):
            yy = int(H * 0.70) + i * 34
            x0 = int(W * 0.5 - (yy - H * 0.70) * 0.9)
            x1 = int(W * 0.5 + (yy - H * 0.70) * 0.9)
            dr.line([(x0, yy), (x1, yy)], fill=(140, 230, 255, 150 - i * 20), width=4)
        wx = W * 0.5 + math.sin(lt * 0.9) * 40
        draw_traveller(f, wx, int(H * 0.74), 230, t, pose="walk")
    elif shot == 5:  # Portal pusaran, traveller melangkah masuk.
        f = base_frame(t, zoom=1.2, drift_y=-0.2)
        draw_portal(f, W * 0.5, H * 0.34, 230, t)
        draw_horizon(f, int(H * 0.74), t)
        draw_traveller(f, W * 0.5, int(H * 0.78), 250, t, pose="walk")
    elif shot == 6:  # Bulan sabit chrome raksasa + padang bintang.
        f = base_frame(t, drift_x=-0.6, zoom=1.0)
        # Sabit: dua lingkaran chrome yang saling menutup.
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse([W * 0.52, H * 0.06, W * 0.52 + 420, H * 0.06 + 420], fill=255)
        md.ellipse([W * 0.52 + 130, H * 0.02, W * 0.52 + 560, H * 0.02 + 420], fill=0)
        f.paste(CHROME, (0, 0), mask)
        ImageDraw.Draw(f).arc([W * 0.52, H * 0.06, W * 0.52 + 420, H * 0.06 + 420],
                              20, 200, fill=(255, 255, 255, 220), width=4)
        paste_glow(f, GLOW_CYAN, W * 0.72, H * 0.24, 380, 0.3)
        draw_horizon(f, int(H * 0.76), t)
        draw_traveller(f, W * 0.32, int(H * 0.80), 220, t, pose="stand")
    else:  # Penutup: traveller + mahkota sigil + judul serial.
        f = base_frame(t, zoom=1.05)
        draw_sigil(f, W * 0.5, H * 0.26, 150, t, color=(255, 200, 120))
        draw_horizon(f, int(H * 0.72), t)
        draw_traveller(f, W * 0.5, int(H * 0.76), 300, t, pose="stand")
        dr = ImageDraw.Draw(f)
        big = ImageFont.truetype(FONT_BIG, 96)
        small = ImageFont.truetype(FONT_REG, 34)
        title = "ASTRAL AGE"
        tw = dr.textlength(title, font=big)
        # Bayangan teks + teks emas.
        dr.text(((W - tw) / 2 + 4, H * 0.80 + 4), title, font=big, fill=(40, 10, 70, 255))
        dr.text(((W - tw) / 2, H * 0.80), title, font=big, fill=(255, 214, 140, 255))
        sub = "EPISODE I  ·  THE HOODED TRAVELLER"
        sw = dr.textlength(sub, font=small)
        dr.text(((W - sw) / 2, H * 0.80 + 118), sub, font=small, fill=(180, 240, 255, 255))
    # Vignette + denyut cahaya lembut di semua shot.
    f.alpha_composite(VIGNETTE)
    pulse = 1.0 + 0.04 * math.sin(t * 1.3)
    arr = np.asarray(f.convert("RGB"), np.float32) * pulse
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ------------------------------------------------------------------ audio ----
def synth_audio():
    """Synth pad orisinal: progresi Am9–Fmaj7–Cmaj7–Em7, arpeggio pentatonik."""
    sr = 44100
    n = int(DURATION * sr)
    t = np.arange(n) / sr
    # Akor (Hz): A2 C3 E3 G3 B3 | F2 A2 C3 E3 G3 | C3 E3 G3 B3 D4 | E2 G2 B2 D3 G3
    chords = [
        [110.0, 130.81, 164.81, 196.0, 246.94],
        [87.31, 110.0, 130.81, 164.81, 196.0],
        [130.81, 164.81, 196.0, 246.94, 293.66],
        [82.41, 98.0, 123.47, 146.83, 196.0],
    ]
    chord_len = DURATION / 4
    sig = np.zeros(n)
    for ci, notes in enumerate(chords):
        s0 = int(ci * chord_len * sr)
        s1 = int(min((ci + 1) * chord_len, DURATION) * sr)
        seg = t[s0:s1] - t[s0]
        env = np.minimum(1.0, seg / 2.5) * np.minimum(1.0, (t[s1 - 1] - t[s0:s1]) / 2.5 + 0.15)
        pad = np.zeros(s1 - s0)
        for f0 in notes:
            for det in (-0.998, 1.0, 1.003):
                pad += np.sin(2 * np.pi * f0 * det * seg) * 0.20
                pad += 0.35 * np.sin(2 * np.pi * f0 * 2 * det * seg) * 0.10
        # Gerak filter lembut: modulasi amplitudo lambat per nada.
        pad *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * seg)
        sig[s0:s1] += pad * env
    # Drone rendah A1.
    sig += 0.12 * np.sin(2 * np.pi * 55.0 * t)
    # Arpeggio pentatonik A minor: A4 C5 D5 E5 G5 A5, satu not per 0.5 detik.
    penta = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 783.99, 659.25]
    step = 0.5
    for i in range(int(DURATION / step)):
        s0 = int(i * step * sr)
        s1 = int(min((i + 1) * step, DURATION) * sr)
        f0 = penta[i % len(penta)]
        seg = t[s0:s1] - t[s0]
        pluck = np.exp(-seg * 3.0) * np.sin(2 * np.pi * f0 * seg)
        pluck += 0.4 * np.exp(-seg * 5.0) * np.sin(2 * np.pi * f0 * 2 * seg)
        sig[s0:s1] += pluck * 0.16
    # Fade in/out + normalisasi.
    fade = np.minimum(1.0, t / 2.0) * np.minimum(1.0, (DURATION - t) / 3.0)
    sig *= fade
    sig /= np.max(np.abs(sig)) * 1.15
    stereo = np.stack([sig, sig * 0.97], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(OUT_AUDIO, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return OUT_AUDIO


# ------------------------------------------------------------------- main ----
def main():
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    synth_audio()
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-",
        "-i", OUT_AUDIO,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-preset", "medium", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        OUT_VIDEO,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tail = []        # 5 frame terakhir shot yang sedang berjalan
    fade_src = None  # 5 frame terakhir shot sebelumnya, untuk crossfade
    cur_shot = 0
    for fi in range(N_FRAMES):
        t = fi / FPS
        shot = min(int(t // SHOT_LEN), N_SHOTS - 1)
        lt = t - shot * SHOT_LEN
        if shot != cur_shot:
            fade_src = tail[:]   # bekukan ekor shot lama
            tail = []
            cur_shot = shot
        frame = shot_frame(shot, lt, t)
        # Crossfade 0.5 detik di awal tiap shot (kecuali shot pertama).
        if fade_src and lt < 0.5:
            k = int(lt * FPS)
            if k < len(fade_src):
                frame = Image.blend(fade_src[k], frame, lt / 0.5)
        if lt >= SHOT_LEN - 0.5:
            tail.append(frame.copy())
            tail = tail[-5:]
        proc.stdin.write(frame.tobytes())
        if fi % 60 == 0:
            print(f"frame {fi}/{N_FRAMES} shot {shot}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        sys.exit(f"ffmpeg gagal (exit {proc.returncode})")
    print(os.path.join(here, OUT_VIDEO))


if __name__ == "__main__":
    main()
