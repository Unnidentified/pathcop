import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gallery20")
os.makedirs(OUT_DIR, exist_ok=True)

# Clean curated palettes (warm analog Mellel 6 + bold vintage poster twists)
ESPRESSO    = (46, 32, 25)      # #2E2019
CHARCOAL    = (31, 29, 28)      # #1F1D1C
CREAM       = (242, 232, 214)   # #F2E8D6
PAPER_WARM  = (233, 220, 198)   # #E9DCC6
SAND        = (220, 195, 155)   # #DCC39B
TERRACOTTA  = (198, 84, 52)     # #C65434
VERMILION   = (214, 72, 42)     # #D6482A
RUST        = (146, 54, 34)     # #923622
APRICOT     = (218, 114, 72)    # #DA7248
MUSTARD     = (216, 162, 62)    # #D8A23E
SAGE        = (124, 147, 121)   # #7C9379
FOREST      = (38, 42, 34)      # #262A22
OLIVE       = (92, 98, 68)      # #5C6244
INDIGO      = (31, 51, 71)      # #1F3347
SLATE_BLUE  = (61, 84, 98)      # #3D5462
PLUM        = (66, 35, 48)      # #422330
CORAL       = (217, 98, 70)     # #D96246
DUSTY_ROSE  = (198, 122, 114)   # #C67A72
TEAL_DARK   = (29, 71, 73)      # #1D4749

SIZE = 512
SS = 2
W = SIZE * SS
CX = CY = (W - 1) / 2.0

def squircle_mask(size, margin, power=4.6):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    r = c - margin
    d = (np.abs((xx - c) / r) ** power + np.abs((yy - c) / r) ** power) ** (1.0 / power)
    return (np.clip((1.0 - d) * (r * 0.5), 0.0, 1.0) * 255).astype(np.uint8)

def subtle_matte_grain(img_rgba, strength=2.6, seed=1):
    """Very light satin matte finish - clean, zero overdone fibers or blotches."""
    rng = np.random.default_rng(seed)
    arr = np.array(img_rgba, dtype=np.float32)
    h, w, _ = arr.shape
    noise = rng.normal(0.0, strength, (h, w, 1))
    arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

def new_canvas(bg_color):
    return Image.new("RGBA", (W, W), (*bg_color, 255))

def layer_mask(draw_fn):
    m = Image.new("L", (W, W), 0)
    draw_fn(ImageDraw.Draw(m))
    return m

def sdf_mask(sdf_arr):
    return Image.fromarray((np.clip(0.5 - sdf_arr * 0.5, 0.0, 1.0) * 255).astype(np.uint8), mode="L")

def paste_color(canvas, mask, color, alpha=255):
    if alpha < 255:
        m = mask.point(lambda p: int(p * alpha / 255.0))
    else:
        m = mask
    canvas.paste(Image.new("RGBA", (W, W), (*color, 255)), (0, 0), m)

def grid():
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    return xx - CX, yy - CY

def stadium_sdf(px, py, x0, y0, x1, y1, r):
    vx, vy = x1 - x0, y1 - y0
    wx, wy = px - x0, py - y0
    denom = vx * vx + vy * vy
    t = np.clip((wx * vx + wy * vy) / denom, 0.0, 1.0) if denom > 0 else 0.0
    dx = wx - t * vx
    dy = wy - t * vy
    return np.sqrt(dx * dx + dy * dy) - r

def rrect_sdf(px, py, hx, hy, r):
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    out = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return out + inside - r

def rot(px, py, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return px * c - py * s, px * s + py * c

def draw_pill_link(canvas, color_a, color_b, check_a, check_b, angle_deg=0):
    """Crisp woven interlocking link inspired by #4."""
    dx, dy = grid()
    px, py = rot(dx, dy, angle_deg)
    # Two offset capsule rings (outer - inner)
    o1 = rrect_sdf(px + 100, py + 55, 195, 290, 195)
    i1 = rrect_sdf(px + 100, py + 55, 92, 187, 92)
    ring1 = np.maximum(o1, -i1)

    o2 = rrect_sdf(px - 100, py - 55, 195, 290, 195)
    i2 = rrect_sdf(px - 100, py - 55, 92, 187, 92)
    ring2 = np.maximum(o2, -i2)

    m1 = sdf_mask(ring1)
    m2 = sdf_mask(ring2)
    a1 = np.array(m1)
    a2 = np.array(m2)
    m_over = Image.fromarray(np.minimum(a1, a2), mode="L")

    paste_color(canvas, m1, color_a)
    paste_color(canvas, m2, color_b)
    # Horizontal band split inside overlap like a Bauhaus woven check
    band = ((py > -56) & (py < 56))
    cell = (((np.floor((px + 500) / 72).astype(int) + np.floor((py + 500) / 56).astype(int)) % 2) == 0)
    m_check_a = Image.fromarray(np.where(band & cell, np.minimum(a1, a2), 0).astype(np.uint8), mode="L")
    m_check_b = Image.fromarray(np.where(band & ~cell, np.minimum(a1, a2), 0).astype(np.uint8), mode="L")
    paste_color(canvas, m_check_a, check_a)
    paste_color(canvas, m_check_b, check_b)

designs = []

# 01: Refined Check-Link (Espresso)
def d01():
    c = new_canvas(ESPRESSO)
    draw_pill_link(c, CREAM, TERRACOTTA, TERRACOTTA, ESPRESSO, angle_deg=0)
    return c, "01 Check Link"

# 02: Diagonal Woven Cross (Cream)
def d02():
    c = new_canvas(CREAM)
    draw_pill_link(c, ESPRESSO, TERRACOTTA, PAPER_WARM, ESPRESSO, angle_deg=45)
    return c, "02 Diagonal Weave"

# 03: Twin Chain Rings (Terracotta)
def d03():
    c = new_canvas(TERRACOTTA)
    dx, dy = grid()
    r1 = np.abs(np.sqrt((dx + 122) ** 2 + dy ** 2) - 185) - 52
    r2 = np.abs(np.sqrt((dx - 122) ** 2 + dy ** 2) - 185) - 52
    m1, m2 = sdf_mask(r1), sdf_mask(r2)
    paste_color(c, m1, CREAM)
    paste_color(c, m2, ESPRESSO)
    # Over-under weave at upper intersection
    over_mask = sdf_mask(np.where(dy < 0, r1, 1e6))
    paste_color(c, over_mask, CREAM)
    return c, "03 Twin Rings"

# 04: Indigo & Ochre Figure-8 Knot
def d04():
    c = new_canvas(INDIGO)
    dx, dy = grid()
    px, py = rot(dx, dy, -30)
    top = np.abs(np.sqrt(px ** 2 + (py + 135) ** 2) - 150) - 46
    bot = np.abs(np.sqrt(px ** 2 + (py - 135) ** 2) - 150) - 46
    m1, m2 = sdf_mask(top), sdf_mask(bot)
    paste_color(c, m1, CREAM)
    paste_color(c, m2, MUSTARD)
    # Overprint diamond dot where they cross right
    cross = sdf_mask(np.where(px > 0, top, 1e6))
    paste_color(c, cross, CREAM)
    paste_color(c, sdf_mask(np.sqrt(dx ** 2 + dy ** 2) - 42), INDIGO)
    return c, "04 Indigo Knot"

# 05: Cream Triad Balance (refined #5)
def d05():
    c = new_canvas(CREAM)
    m_semi = layer_mask(lambda d: d.pieslice([CX - 285, CY - 285, CX + 285, CY + 285], 90, 270, fill=255))
    paste_color(c, m_semi, ESPRESSO)
    # Smooth rounded wedge top right
    dx, dy = grid()
    # Triangle-like rounded wedge via intersection/blend
    m_dot = layer_mask(lambda d: d.ellipse([CX + 6, CY + 10, CX + 286, CY + 290], fill=255))
    m_pill = layer_mask(lambda d: d.rounded_rectangle([CX + 8, CY - 286, CX + 284, CY - 10], radius=138, fill=255))
    m_tri = layer_mask(lambda d: d.pieslice([CX - 140, CY - 340, CX + 340, CY + 140], 270, 360, fill=255))
    # Clean quarter-circle + circle like refined #5
    paste_color(c, m_dot, TERRACOTTA)
    m_q = layer_mask(lambda d: d.pieslice([CX - 275, CY - 295, CX + 295, CY + 275], 270, 355, fill=255))
    paste_color(c, m_q, MUSTARD)
    # Crisp dark overlap seam
    ov = Image.fromarray(np.minimum(np.array(m_semi), np.array(m_q)), mode="L")
    paste_color(c, ov, RUST)
    return c, "05 Cream Triad"

# 06: Espresso Moon & Pebble
def d06():
    c = new_canvas(ESPRESSO)
    m_moon = layer_mask(lambda d: d.pieslice([CX - 280, CY - 210, CX + 280, CY + 350], 0, 180, fill=255))
    paste_color(c, m_moon, CREAM)
    m_sun = layer_mask(lambda d: d.ellipse([CX - 185, CY - 310, CX + 65, CY - 60], fill=255))
    paste_color(c, m_sun, TERRACOTTA)
    m_sage = layer_mask(lambda d: d.pieslice([CX + 65, CY - 220, CX + 285, CY + 0], 180, 360, fill=255))
    paste_color(c, m_sage, SAGE)
    return c, "06 Moon & Pebble"

# 07: Sandstone Archway
def d07():
    c = new_canvas(PAPER_WARM)
    m_base = layer_mask(lambda d: d.rounded_rectangle([CX - 270, CY + 150, CX + 270, CY + 280], radius=36, fill=255))
    dx, dy = grid()
    arch_outer = rrect_sdf(dx, dy + 40, 220, 250, 220)
    arch_inner = rrect_sdf(dx, dy + 110, 105, 190, 105)
    m_arch = sdf_mask(np.maximum(arch_outer, np.maximum(-arch_inner, dy - 135)))
    paste_color(c, m_arch, TERRACOTTA)
    paste_color(c, m_base, ESPRESSO)
    m_ball = sdf_mask(np.sqrt(dx ** 2 + (dy - 10) ** 2) - 66)
    paste_color(c, m_ball, CREAM)
    return c, "07 Sandstone Arch"

# 08: Sage & Terracotta Collage
def d08():
    c = new_canvas(SAGE)
    m_dome = layer_mask(lambda d: d.pieslice([CX - 300, CY - 260, CX + 220, CY + 260], 180, 360, fill=255))
    m_block = layer_mask(lambda d: d.rounded_rectangle([CX - 300, CY, CX + 220, CY + 150], radius=0, fill=255))
    paste_color(c, m_dome, FOREST)
    paste_color(c, m_block, FOREST)
    m_circ = layer_mask(lambda d: d.ellipse([CX - 10, CY - 150, CX + 310, CY + 170], fill=255))
    paste_color(c, m_circ, TERRACOTTA)
    ov = Image.fromarray(np.minimum(np.maximum(np.array(m_dome), np.array(m_block)), np.array(m_circ)), mode="L")
    paste_color(c, ov, (92, 42, 32))
    m_bar = layer_mask(lambda d: d.rounded_rectangle([CX - 220, CY + 185, CX + 260, CY + 275], radius=45, fill=255))
    paste_color(c, m_bar, CREAM)
    return c, "08 Sage Collage"

# 09: Nested Tunnel Arches
def d09():
    c = new_canvas(ESPRESSO)
    for ox, oy, rad, col in [(-35, 290, 290, CREAM), (5, 290, 210, TERRACOTTA), (45, 290, 128, SAND)]:
        dx, dy = grid()
        arch = rrect_sdf(dx - ox, dy - oy + 260, rad, 270, rad)
        m = sdf_mask(np.maximum(arch, dy - 265))
        paste_color(c, m, col)
    return c, "09 Nested Arches"

# 10: Split Yin-Wave
def d10():
    c = new_canvas(CREAM)
    dx, dy = grid()
    wave = np.sin(dx / 155.0) * 145.0
    m_bot = sdf_mask(wave - dy)
    paste_color(c, m_bot, ESPRESSO)
    # Terracotta center band curving along the wave
    m_band = sdf_mask(np.abs(dy - wave) - 42.0)
    paste_color(c, m_band, TERRACOTTA)
    paste_color(c, sdf_mask(np.sqrt((dx + 150) ** 2 + (dy + 155) ** 2) - 56), ESPRESSO)
    paste_color(c, sdf_mask(np.sqrt((dx - 150) ** 2 + (dy - 155) ** 2) - 56), CREAM)
    return c, "10 Split Wave"

# 11: Swiss Stepped Stairs
def d11():
    c = new_canvas(CREAM)
    bars = [
        (-280, -250,  40, -155, ESPRESSO),
        (-190, -120, 150,  -25, TERRACOTTA),
        (-100,   10, 240,  105, MUSTARD),
        ( -10,  140, 285,  235, ESPRESSO),
    ]
    d = ImageDraw.Draw(c)
    for x0, y0, x1, y1, col in bars:
        d.rounded_rectangle([CX + x0, CY + y0, CX + x1, CY + y1], radius=48, fill=(*col, 255))
    return c, "11 Swiss Steps"

# 12: Double Capsule Echo
def d12():
    c = new_canvas(ESPRESSO)
    dx, dy = grid()
    l1 = rrect_sdf(dx + 100, dy + 40, 145, 255, 145)
    l2 = rrect_sdf(dx - 100, dy - 40, 145, 255, 145)
    m1, m2 = sdf_mask(l1), sdf_mask(l2)
    paste_color(c, m1, CREAM)
    paste_color(c, m2, TERRACOTTA)
    ov = Image.fromarray(np.minimum(np.array(m1), np.array(m2)), mode="L")
    paste_color(c, ov, SAND)
    return c, "12 Double Capsule"

# 13: Vermilion Sliced Disc (Charcoal)
def d13():
    c = new_canvas(CHARCOAL)
    dx, dy = grid()
    m_disc = sdf_mask(np.sqrt((dx + 18) ** 2 + dy ** 2) - 275)
    paste_color(c, m_disc, VERMILION)
    # Two clean cream slices cutting straight through
    m_s1 = layer_mask(lambda d: d.rounded_rectangle([CX - 310, CY - 100, CX + 310, CY - 28], radius=16, fill=255))
    m_s2 = layer_mask(lambda d: d.rounded_rectangle([CX - 310, CY + 28,  CX + 180, CY + 100], radius=16, fill=255))
    paste_color(c, m_s1, CREAM)
    paste_color(c, m_s2, CREAM)
    return c, "13 Sliced Disc"

# 14: Olive & Cream Diamond Quadrants
def d14():
    c = new_canvas(OLIVE)
    dx, dy = grid()
    px, py = rot(dx, dy, 45)
    q = 148
    g = 18
    for sx, sy, col in [(-1, -1, CREAM), (1, -1, ESPRESSO), (-1, 1, ESPRESSO), (1, 1, CREAM)]:
        s = rrect_sdf(px - sx * (q * 0.5 + g), py - sy * (q * 0.5 + g), q * 0.5, q * 0.5, 32)
        paste_color(c, sdf_mask(s), col)
    paste_color(c, sdf_mask(np.sqrt(dx ** 2 + dy ** 2) - 52), TERRACOTTA)
    return c, "14 Olive Diamond"

# 15: Mustard & Espresso Hourglass
def d15():
    c = new_canvas(MUSTARD)
    d = ImageDraw.Draw(c)
    # Two rounded opposing triangles
    m_top = layer_mask(lambda dr: dr.polygon([(CX - 230, CY - 265), (CX + 230, CY - 265), (CX, CY - 45)], fill=255))
    m_bot = layer_mask(lambda dr: dr.polygon([(CX - 230, CY + 265), (CX + 230, CY + 265), (CX, CY + 45)], fill=255))
    # Smooth corners slightly via blur+threshold
    def smooth_poly(m, r=18):
        b = m.filter(ImageFilter.GaussianBlur(r))
        return b.point(lambda p: 255 if p > 128 else 0)
    paste_color(c, smooth_poly(m_top, 10), ESPRESSO)
    paste_color(c, smooth_poly(m_bot, 10), ESPRESSO)
    dx, dy = grid()
    paste_color(c, sdf_mask(np.sqrt(dx ** 2 + dy ** 2) - 68), CREAM)
    return c, "15 Hourglass"

# 16: Slate & Apricot Concentric Tunnel
def d16():
    c = new_canvas(SLATE_BLUE)
    dx, dy = grid()
    m1 = sdf_mask(rrect_sdf(dx + 22, dy + 22, 260, 260, 82))
    paste_color(c, m1, CREAM)
    m2 = sdf_mask(rrect_sdf(dx - 18, dy - 18, 192, 192, 62))
    paste_color(c, m2, ESPRESSO)
    m3 = sdf_mask(rrect_sdf(dx - 52, dy - 52, 118, 118, 42))
    paste_color(c, m3, APRICOT)
    return c, "16 Slate Tunnel"

# 17: Cream Folded Ribbon Zigzag
def d17():
    c = new_canvas(CREAM)
    dx, dy = grid()
    s1 = stadium_sdf(dx, dy, -180, -210, 180, -90, 62)
    s2 = stadium_sdf(dx, dy,  180,  -90, -180, 90, 62)
    s3 = stadium_sdf(dx, dy, -180,   90, 180, 210, 62)
    m1, m2, m3 = sdf_mask(s1), sdf_mask(s2), sdf_mask(s3)
    paste_color(c, m1, ESPRESSO)
    paste_color(c, m3, ESPRESSO)
    paste_color(c, m2, TERRACOTTA)
    # Overprint lens darkening
    ov1 = Image.fromarray(np.minimum(np.array(m1), np.array(m2)), mode="L")
    ov2 = Image.fromarray(np.minimum(np.array(m3), np.array(m2)), mode="L")
    paste_color(c, ov1, RUST)
    paste_color(c, ov2, RUST)
    return c, "17 Ribbon Zigzag"

# 18: Plum & Cream Eclipse
def d18():
    c = new_canvas(PLUM)
    dx, dy = grid()
    paste_color(c, sdf_mask(np.sqrt((dx + 32) ** 2 + (dy - 22) ** 2) - 245), CREAM)
    paste_color(c, sdf_mask(np.sqrt((dx - 110) ** 2 + (dy + 100) ** 2) - 185), CHARCOAL)
    paste_color(c, sdf_mask(np.sqrt((dx - 195) ** 2 + (dy + 185) ** 2) - 42), CORAL)
    return c, "18 Plum Eclipse"

# 19: Espresso Pinwheel
def d19():
    c = new_canvas(ESPRESSO)
    dx, dy = grid()
    for i in range(4):
        px, py = rot(dx, dy, i * 90)
        # Offset rounded tear/petal
        petal = rrect_sdf(px - 108, py + 108, 102, 130, 102)
        col = TERRACOTTA if i % 2 == 0 else CREAM
        paste_color(c, sdf_mask(petal), col)
    paste_color(c, sdf_mask(np.sqrt(dx ** 2 + dy ** 2) - 52), ESPRESSO)
    paste_color(c, sdf_mask(np.sqrt(dx ** 2 + dy ** 2) - 28), SAND)
    return c, "19 Pinwheel"

# 20: Terracotta Domino Card
def d20():
    c = new_canvas(TERRACOTTA)
    dx, dy = grid()
    card = sdf_mask(rrect_sdf(dx, dy, 195, 285, 58))
    paste_color(c, card, CREAM)
    d = ImageDraw.Draw(c)
    # Crisp horizontal rule
    d.rectangle([CX - 150, CY - 8, CX + 150, CY + 8], fill=(*ESPRESSO, 255))
    # Top circle
    d.ellipse([CX - 76, CY - 210, CX + 76, CY - 58], fill=(*ESPRESSO, 255))
    # Bottom two pill bars
    d.rounded_rectangle([CX - 118, CY + 62, CX + 118, CY + 122], radius=30, fill=(*ESPRESSO, 255))
    d.rounded_rectangle([CX - 118, CY + 152, CX + 62, CY + 212], radius=30, fill=(*RUST, 255))
    d.ellipse([CX + 74, CY + 152, CX + 134, CY + 212], fill=(*ESPRESSO, 255))
    return c, "20 Domino"

funcs = [d01,d02,d03,d04,d05,d06,d07,d08,d09,d10,d11,d12,d13,d14,d15,d16,d17,d18,d19,d20]

# Build 5x4 contact sheet (clean dark slate background, crisp labels)
COLS, ROWS = 5, 4
TILE = 256
PAD_X, PAD_Y = 28, 36
LABEL_H = 34
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (28, 28, 30, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 19)
except Exception:
    font = ImageFont.load_default()

mask_512 = Image.fromarray(squircle_mask(SIZE, 44, power=4.7), mode="L")

for idx, fn in enumerate(funcs):
    img_ss, label = fn()
    img_512 = img_ss.resize((SIZE, SIZE), Image.LANCZOS)
    img_512 = subtle_matte_grain(img_512, strength=2.2, seed=100 + idx)
    img_512.putalpha(mask_512)
    img_512.save(os.path.join(OUT_DIR, f"icon_{idx+1:02d}.png"))

    tile_img = img_512.resize((TILE, TILE), Image.LANCZOS)
    col = idx % COLS
    row = idx // COLS
    tx = PAD_X + col * (TILE + PAD_X)
    ty = PAD_Y + row * (TILE + LABEL_H + PAD_Y)

    # Tiny subtle drop shadow on sheet
    sm = tile_img.split()[3].filter(ImageFilter.GaussianBlur(8))
    sh = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 95))
    sheet.paste(sh, (tx, ty + 6), sm)
    sheet.paste(tile_img, (tx, ty), tile_img)

    bbox = sd.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    sd.text((tx + (TILE - tw) // 2, ty + TILE + 6), label, fill=(215, 212, 206, 255), font=font)

sheet_path = os.path.join(OUT_DIR, "gallery_20.png")
sheet.convert("RGB").save(sheet_path)
print("SAVED:", sheet_path)
