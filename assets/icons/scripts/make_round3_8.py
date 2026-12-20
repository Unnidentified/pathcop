import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "round3_8")
os.makedirs(OUT_DIR, exist_ok=True)

# Curated palettes
ESPRESSO    = (46, 32, 25)      # #2E2019
CHARCOAL    = (29, 28, 27)      # #1D1C1B
DEEP_INK    = (36, 33, 31)      # #24211F
CREAM       = (242, 232, 214)   # #F2E8D6
CREAM_SOFT  = (226, 214, 193)   # #E2D6C1
SAND        = (218, 192, 150)   # #DAC096
TERRACOTTA  = (200, 86, 54)     # #C85636
VERMILION   = (216, 72, 42)     # #D8482A
APRICOT     = (218, 114, 72)    # #DA7248
RUST        = (146, 54, 34)     # #923622
MUSTARD     = (216, 162, 62)    # #D8A23E
SAGE        = (122, 146, 119)   # #7A9277
SAGE_DARK   = (92, 112, 90)     # #5C705A
FOREST      = (37, 42, 34)      # #252A22
SLATE_BLUE  = (61, 84, 98)      # #3D5462
SLATE_LIGHT = (98, 124, 140)    # #627C8C

SIZE = 1024
SS = 2
W = SIZE * SS
CX = CY = (W - 1) / 2.0

def squircle_mask(size, margin, power=4.65):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    r = c - margin
    d = (np.abs((xx - c) / r) ** power + np.abs((yy - c) / r) ** power) ** (1.0 / power)
    return (np.clip((1.0 - d) * (r * 0.5), 0.0, 1.0) * 255).astype(np.uint8)

def tactile_matte_grain(img_rgba, strength=5.4, seed=1):
    """Sweet spot: 'a tad more' than 2.2, crisp fine tactile matte, zero cotton fibers or dirty blotches."""
    rng = np.random.default_rng(seed)
    arr = np.array(img_rgba, dtype=np.float32)
    h, w, _ = arr.shape
    fine = rng.normal(0.0, strength, (h, w, 1))
    # Very gentle subtle tooth so it feels printed rather than TV static
    med = rng.normal(0.0, strength * 0.38, (h // 2, w // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize((w, h), Image.BILINEAR)
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

def new_canvas(color):
    return Image.new("RGBA", (W, W), (*color, 255))

def grid():
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    return xx - CX, yy - CY

def rrect_sdf(px, py, hx, hy, r):
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    out = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return out + inside - r

def sdf_mask(sdf_arr):
    return Image.fromarray((np.clip(0.5 - sdf_arr * 0.5, 0.0, 1.0) * 255).astype(np.uint8), mode="L")

def paste_color(canvas, mask, color):
    canvas.paste(Image.new("RGBA", (W, W), (*color, 255)), (0, 0), mask)

def soft_drop(canvas, mask, dy=12, blur=16, alpha=58):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fill = Image.new("RGBA", canvas.size, (15, 12, 10, alpha))
    sm = mask.filter(ImageFilter.GaussianBlur(blur))
    sh.paste(fill, (0, dy), sm)
    return Image.alpha_composite(canvas, sh)

# 01: Slate TV Classic (refined 16 + minimal bottom control bar of 2 dots + 1 pill)
def i01():
    c = new_canvas(SLATE_BLUE)
    dx, dy = grid()
    # Slightly raised eccentric outer cream TV body
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(dx + 32, dy - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_outer, dy=14, blur=20, alpha=65)
    paste_color(c, m_outer, CREAM)

    # Dark screen cutout
    m_screen = sdf_mask(rrect_sdf(dx - 40, dy - shift_y - 36, 368, 342, 110))
    paste_color(c, m_screen, DEEP_INK)

    # Glowing flat apricot-terracotta inner pebble/CRT tube
    m_inner = sdf_mask(rrect_sdf(dx - 102, dy - shift_y - 96, 224, 208, 76))
    paste_color(c, m_inner, APRICOT)

    # Minimal bottom radio/TV controls on the slate body below the bezel
    d = ImageDraw.Draw(c)
    by = CY + 530
    # Left tiny glowing dot (power)
    d.ellipse([CX - 340, by - 46, CX - 248, by + 46], fill=(*APRICOT, 255))
    # Two clean cream micro buttons
    d.ellipse([CX - 180, by - 46, CX - 88, by + 46], fill=(*CREAM_SOFT, 255))
    # Right wide pill slider / tuning bar
    d.rounded_rectangle([CX - 10, by - 44, CX + 340, by + 44], radius=44, fill=(*CREAM, 255))
    # Tiny slate tuning notch inside the bar
    d.ellipse([CX + 216, by - 26, CX + 268, by + 26], fill=(*SLATE_BLUE, 255))
    return c, "01 Slate TV"

# 02: Espresso Radio (warm Braun palette swap of 16 + dials & speaker slits)
def i02():
    c = new_canvas(ESPRESSO)
    dx, dy = grid()
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(dx + 32, dy - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_outer, dy=14, blur=20, alpha=70)
    paste_color(c, m_outer, CREAM)

    m_screen = sdf_mask(rrect_sdf(dx - 40, dy - shift_y - 36, 368, 342, 110))
    paste_color(c, m_screen, CHARCOAL)

    m_inner = sdf_mask(rrect_sdf(dx - 102, dy - shift_y - 96, 224, 208, 76))
    paste_color(c, m_inner, TERRACOTTA)

    # Bottom minimal Braun-style controls: 3 crisp speaker slots left + 2 round knobs right
    d = ImageDraw.Draw(c)
    by = CY + 530
    for i in range(4):
        sx = CX - 340 + i * 76
        d.rounded_rectangle([sx, by - 46, sx + 34, by + 46], radius=17, fill=(*SAND, 255))
    d.ellipse([CX + 70, by - 48, CX + 166, by + 48], fill=(*TERRACOTTA, 255))
    d.ellipse([CX + 224, by - 48, CX + 320, by + 48], fill=(*CREAM, 255))
    return c, "02 Espresso Radio"

# 03: Cream Pocket TV (inverted warm cream body + espresso screen + sage/terracotta dots)
def i03():
    c = new_canvas(CREAM)
    dx, dy = grid()
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(dx + 32, dy - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_outer, dy=12, blur=16, alpha=45)
    paste_color(c, m_outer, ESPRESSO)

    m_screen = sdf_mask(rrect_sdf(dx - 40, dy - shift_y - 36, 368, 342, 110))
    paste_color(c, m_screen, DEEP_INK)

    # Crisp muted sage inner window (nod to 08!)
    m_inner = sdf_mask(rrect_sdf(dx - 102, dy - shift_y - 96, 224, 208, 76))
    paste_color(c, m_inner, TERRACOTTA)

    # Two minimal round controls + pill bar below
    d = ImageDraw.Draw(c)
    by = CY + 530
    d.rounded_rectangle([CX - 340, by - 38, CX - 40, by + 38], radius=38, fill=(*ESPRESSO, 255))
    d.ellipse([CX + 46, by - 44, CX + 134, by + 44], fill=(*SAGE, 255))
    d.ellipse([CX + 204, by - 44, CX + 292, by + 44], fill=(*TERRACOTTA, 255))
    return c, "03 Cream Pocket"

# 04: Slate TV Minimal (EXACT #16 colors + ultra-minimal 3 buttons right on lower edge)
def i04():
    c = new_canvas(SLATE_BLUE)
    dx, dy = grid()
    shift_y = -58
    m_outer = sdf_mask(rrect_sdf(dx + 44, dy - shift_y + 42, 510, 488, 156))
    paste_color(c, m_outer, CREAM)

    m_screen = sdf_mask(rrect_sdf(dx - 34, dy - shift_y - 26, 380, 358, 116))
    paste_color(c, m_screen, DEEP_INK)

    m_inner = sdf_mask(rrect_sdf(dx - 100, dy - shift_y - 92, 232, 218, 78))
    paste_color(c, m_inner, APRICOT)

    # Super subtle Dieter Rams micro-buttons centered right below the frame
    d = ImageDraw.Draw(c)
    by = CY + 544
    d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*APRICOT, 255))
    d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*CREAM, 255))
    return c, "04 Slate Minimal"

# 05: Sage TV Collage (fuses 08 Sage Collage + 16 TV!)
def i05():
    c = new_canvas(SAGE)
    dx, dy = grid()
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(dx + 32, dy - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_outer, dy=12, blur=18, alpha=55)
    paste_color(c, m_outer, FOREST)

    m_screen = sdf_mask(rrect_sdf(dx - 40, dy - shift_y - 36, 368, 342, 110))
    paste_color(c, m_screen, CREAM)

    # Terracotta overlapping disc inside screen (nod to 08!)
    m_sun = sdf_mask(np.sqrt((dx - 122) ** 2 + (dy - shift_y - 102) ** 2) - 180)
    paste_color(c, Image.fromarray(np.minimum(np.array(m_screen), np.array(m_sun)), mode="L"), TERRACOTTA)

    # Bottom flat buttons
    d = ImageDraw.Draw(c)
    by = CY + 530
    d.ellipse([CX - 332, by - 46, CX - 240, by + 46], fill=(*TERRACOTTA, 255))
    d.ellipse([CX - 186, by - 46, CX - 94, by + 46], fill=(*CREAM, 255))
    d.rounded_rectangle([CX - 28, by - 42, CX + 332, by + 42], radius=42, fill=(*FOREST, 255))
    return c, "05 Sage TV"

# 06: Charcoal Sliced TV (fuses 13 Sliced Disc + 16 TV!)
def i06():
    c = new_canvas(CHARCOAL)
    dx, dy = grid()
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(dx + 32, dy - shift_y + 18, 500, 455, 148))
    paste_color(c, m_outer, CREAM)

    m_screen = sdf_mask(rrect_sdf(dx - 32, dy - shift_y - 32, 376, 348, 112))
    paste_color(c, m_screen, CHARCOAL)

    # 13's iconic vermilion sliced disc right inside the TV screen
    m_disc = sdf_mask(np.sqrt((dx - 55) ** 2 + (dy - shift_y - 32) ** 2) - 240)
    paste_color(c, Image.fromarray(np.minimum(np.array(m_screen), np.array(m_disc)), mode="L"), VERMILION)
    d = ImageDraw.Draw(c)
    sy = CY + shift_y + 32
    d.rounded_rectangle([CX - 260, sy - 76, CX + 300, sy - 18], radius=16, fill=(*CREAM, 255))
    d.rounded_rectangle([CX - 260, sy + 18, CX + 170, sy + 76], radius=16, fill=(*CREAM, 255))

    # Minimal bottom buttons
    by = CY + 530
    d.rounded_rectangle([CX - 332, by - 38, CX - 56, by + 38], radius=38, fill=(*SLATE_LIGHT, 255))
    d.ellipse([CX + 38, by - 44, CX + 126, by + 44], fill=(*CREAM, 255))
    d.ellipse([CX + 184, by - 44, CX + 272, by + 44], fill=(*VERMILION, 255))
    return c, "06 Sliced TV"

# 07: Refined Nested Arches (polished 09)
def i07():
    c = new_canvas(ESPRESSO)
    d = ImageDraw.Draw(c)
    # True flat-bottom architectural Bauhaus arches rising from base line
    base_y = CY + 470
    for ox, w_half, h_arch, col in [(-30, 490, 960, CREAM), (28, 355, 720, TERRACOTTA), (82, 220, 470, SAND)]:
        cx_a = CX + ox
        top_y = base_y - h_arch
        # Top semicircle clipped cleanly at base_y
        d.pieslice([cx_a - w_half, top_y, cx_a + w_half, top_y + w_half * 2], 180, 360, fill=(*col, 255))
        if top_y + w_half < base_y:
            d.rectangle([cx_a - w_half, top_y + w_half, cx_a + w_half, base_y], fill=(*col, 255))
    return c, "07 Nested Arches"

# 08: Refined Sliced Disc (polished 13)
def i08():
    c = new_canvas(CHARCOAL)
    dx, dy = grid()
    m_disc = sdf_mask(np.sqrt((dx + 28) ** 2 + dy ** 2) - 530)
    paste_color(c, m_disc, VERMILION)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([CX - 590, CY - 190, CX + 590, CY - 52], radius=32, fill=(*CREAM, 255))
    d.rounded_rectangle([CX - 590, CY + 52,  CX + 350, CY + 190], radius=32, fill=(*CREAM, 255))
    # Tiny balanced cream dot completing the lower cut line
    d.ellipse([CX + 408, CY + 52, CX + 546, CY + 190], fill=(*SAND, 255))
    return c, "08 Sliced Disc"

funcs = [i01, i02, i03, i04, i05, i06, i07, i08]

COLS, ROWS = 4, 2
TILE = 360
PAD_X, PAD_Y = 34, 42
LABEL_H = 44
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (26, 26, 28, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 24)
except Exception:
    font = ImageFont.load_default()

mask_1024 = Image.fromarray(squircle_mask(SIZE, 96, power=4.68), mode="L")

for idx, fn in enumerate(funcs):
    img_ss, label = fn()
    img_1024 = img_ss.resize((SIZE, SIZE), Image.LANCZOS)
    img_1024 = tactile_matte_grain(img_1024, strength=5.4, seed=300 + idx)
    img_1024.putalpha(mask_1024)
    img_1024.save(os.path.join(OUT_DIR, f"r3_{idx+1:02d}.png"))

    tile_img = img_1024.resize((TILE, TILE), Image.LANCZOS)
    col = idx % COLS
    row = idx // COLS
    tx = PAD_X + col * (TILE + PAD_X)
    ty = PAD_Y + row * (TILE + LABEL_H + PAD_Y)

    sm = tile_img.split()[3].filter(ImageFilter.GaussianBlur(12))
    sh = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 105))
    sheet.paste(sh, (tx, ty + 8), sm)
    sheet.paste(tile_img, (tx, ty), tile_img)

    bbox = sd.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    sd.text((tx + (TILE - tw) // 2, ty + TILE + 10), label, fill=(224, 220, 214, 255), font=font)

sheet_path = os.path.join(OUT_DIR, "round3_8.png")
sheet.convert("RGB").save(sheet_path)
print("SAVED:", sheet_path)
