import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pure_combos_12")
os.makedirs(OUT_DIR, exist_ok=True)

# EXACT 7 colors from 04 Slate Minimal and 03 Cream Pocket (nothing else)
SLATE      = (61, 84, 98)     # 04 body
CREAM      = (242, 232, 214)  # 04 outer bezel / pill, 03 body
ESPRESSO   = (46, 32, 25)     # 03 outer bezel / pill
DEEP_INK   = (36, 33, 31)     # 04 & 03 mid screen, 04 mid dot
APRICOT    = (218, 114, 72)   # 04 inner square / left dot
TERRACOTTA = (200, 86, 54)    # 03 inner square / right dot
SAGE       = (122, 146, 119)  # 03 mid dot

SIZE = 1024
SS = 2
W = SIZE * SS
CX = CY = (W - 1) / 2.0

def squircle_mask(size, margin, power=4.68):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    r = c - margin
    d = (np.abs((xx - c) / r) ** power + np.abs((yy - c) / r) ** power) ** (1.0 / power)
    return (np.clip((1.0 - d) * (r * 0.5), 0.0, 1.0) * 255).astype(np.uint8)

def tactile_matte_grain(img_rgba, strength=5.4, seed=1):
    rng = np.random.default_rng(seed)
    arr = np.array(img_rgba, dtype=np.float32)
    h, w, _ = arr.shape
    fine = rng.normal(0.0, strength, (h, w, 1))
    med = rng.normal(0.0, strength * 0.38, (h // 2, w // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize((w, h), Image.BILINEAR)
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
DX, DY = xx - CX, yy - CY

def rrect_sdf(px, py, hx, hy, r):
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r

def sdf_mask(sdf_arr):
    return Image.fromarray((np.clip(0.5 - sdf_arr * 0.5, 0.0, 1.0) * 255).astype(np.uint8), mode="L")

def paste_color(canvas, mask, color):
    canvas.paste(Image.new("RGBA", (W, W), (*color, 255)), (0, 0), mask)

def soft_drop(canvas, mask):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fill = Image.new("RGBA", canvas.size, (15, 12, 10, 45))
    sh.paste(fill, (0, 12), mask.filter(ImageFilter.GaussianBlur(16)))
    return Image.alpha_composite(canvas, sh)

# EXACT screen geometry from 04 Slate Minimal
def screen_04(canvas, outer, mid, inner, shadow=False):
    shift_y = -58
    m_outer = sdf_mask(rrect_sdf(DX + 44, DY - shift_y + 42, 510, 488, 156))
    if shadow:
        canvas = soft_drop(canvas, m_outer)
    paste_color(canvas, m_outer, outer)
    paste_color(canvas, sdf_mask(rrect_sdf(DX - 34, DY - shift_y - 26, 380, 358, 116)), mid)
    paste_color(canvas, sdf_mask(rrect_sdf(DX - 100, DY - shift_y - 92, 232, 218, 78)), inner)
    return canvas

# EXACT screen geometry from 03 Cream Pocket
def screen_03(canvas, outer, mid, inner, shadow=True):
    shift_y = -68
    m_outer = sdf_mask(rrect_sdf(DX + 32, DY - shift_y + 18, 500, 455, 148))
    if shadow:
        canvas = soft_drop(canvas, m_outer)
    paste_color(canvas, m_outer, outer)
    paste_color(canvas, sdf_mask(rrect_sdf(DX - 40, DY - shift_y - 36, 368, 342, 110)), mid)
    paste_color(canvas, sdf_mask(rrect_sdf(DX - 102, DY - shift_y - 96, 224, 208, 76)), inner)
    return canvas

# EXACT control row from 04 Slate Minimal (order: dot, dot, pill OR pill, dot, dot)
def row_04(canvas, c_dot1, c_dot2, c_pill, pill_left=False):
    d = ImageDraw.Draw(canvas)
    by = CY + 544
    if not pill_left:
        d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*c_dot1, 255))
        d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*c_dot2, 255))
        d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*c_pill, 255))
    else:
        d.rounded_rectangle([CX - 198, by - 28, CX + 8, by + 28], radius=28, fill=(*c_pill, 255))
        d.ellipse([CX + 50, by - 30, CX + 110, by + 30], fill=(*c_dot2, 255))
        d.ellipse([CX + 150, by - 30, CX + 210, by + 30], fill=(*c_dot1, 255))

# EXACT control row from 03 Cream Pocket (order: pill, dot, dot OR dot, dot, pill)
def row_03(canvas, c_pill, c_dot1, c_dot2, dots_left=False):
    d = ImageDraw.Draw(canvas)
    by = CY + 530
    if not dots_left:
        d.rounded_rectangle([CX - 340, by - 38, CX - 40, by + 38], radius=38, fill=(*c_pill, 255))
        d.ellipse([CX + 46, by - 44, CX + 134, by + 44], fill=(*c_dot1, 255))
        d.ellipse([CX + 204, by - 44, CX + 292, by + 44], fill=(*c_dot2, 255))
    else:
        d.ellipse([CX - 292, by - 44, CX - 204, by + 44], fill=(*c_dot2, 255))
        d.ellipse([CX - 134, by - 44, CX - 46, by + 44], fill=(*c_dot1, 255))
        d.rounded_rectangle([CX + 40, by - 38, CX + 340, by + 38], radius=38, fill=(*c_pill, 255))

# 12 PURE combinations using ONLY 04 and 03's exact colors, shapes, and positions
def c01():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, CREAM, DEEP_INK, APRICOT, shadow=False)
    row_03(c, CREAM, SAGE, TERRACOTTA, dots_left=False)
    return c, "01 04 + 03 row"

def c02():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, CREAM, DEEP_INK, TERRACOTTA, shadow=True)
    row_04(c, TERRACOTTA, DEEP_INK, CREAM, pill_left=False)
    return c, "02 04 + 03 shade"

def c03():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, CREAM, DEEP_INK, APRICOT, shadow=False)
    row_04(c, APRICOT, SAGE, CREAM, pill_left=False)
    return c, "03 04 + sage dot"

def c04():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, ESPRESSO, CREAM, APRICOT, shadow=True)
    row_04(c, APRICOT, SAGE, CREAM, pill_left=False)
    return c, "04 04 espresso bezel"

def c05():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, ESPRESSO, DEEP_INK, TERRACOTTA, shadow=True)
    row_04(c, TERRACOTTA, SAGE, ESPRESSO, pill_left=False)
    return c, "05 03 + 04 row"

def c06():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, SLATE, DEEP_INK, TERRACOTTA, shadow=True)
    row_03(c, SLATE, SAGE, TERRACOTTA, dots_left=False)
    return c, "06 03 slate bezel"

def c07():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, ESPRESSO, DEEP_INK, APRICOT, shadow=False)
    row_03(c, ESPRESSO, SAGE, APRICOT, dots_left=False)
    return c, "07 03 flat + apricot"

def c08():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, ESPRESSO, SLATE, APRICOT, shadow=True)
    row_04(c, APRICOT, DEEP_INK, ESPRESSO, pill_left=False)
    return c, "08 03 slate screen"

def c09():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, CREAM, ESPRESSO, TERRACOTTA, shadow=False)
    row_04(c, TERRACOTTA, ESPRESSO, CREAM, pill_left=False)
    return c, "09 04 espresso screen"

def c10():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = screen_04(c, CREAM, DEEP_INK, APRICOT, shadow=False)
    row_04(c, APRICOT, DEEP_INK, CREAM, pill_left=True)
    return c, "10 04 pill left"

def c11():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, ESPRESSO, DEEP_INK, TERRACOTTA, shadow=True)
    row_03(c, ESPRESSO, SAGE, TERRACOTTA, dots_left=True)
    return c, "11 03 dots left"

def c12():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = screen_03(c, ESPRESSO, SLATE, APRICOT, shadow=True)
    row_03(c, ESPRESSO, SAGE, APRICOT, dots_left=True)
    return c, "12 03 slate + dots left"

funcs = [c01, c02, c03, c04, c05, c06, c07, c08, c09, c10, c11, c12]

COLS, ROWS = 4, 3
TILE = 340
PAD_X, PAD_Y = 30, 38
LABEL_H = 42
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (26, 27, 30, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 22)
except Exception:
    font = ImageFont.load_default()

mask_1024 = Image.fromarray(squircle_mask(SIZE, 96, power=4.68), mode="L")

for idx, fn in enumerate(funcs):
    img_ss, label = fn()
    img_1024 = img_ss.resize((SIZE, SIZE), Image.LANCZOS)
    img_1024 = tactile_matte_grain(img_1024, strength=5.4, seed=300 + idx)
    img_1024.putalpha(mask_1024)
    img_1024.save(os.path.join(OUT_DIR, f"pure_{idx+1:02d}.png"))

    tile_img = img_1024.resize((TILE, TILE), Image.LANCZOS)
    col = idx % COLS
    row = idx // COLS
    tx = PAD_X + col * (TILE + PAD_X)
    ty = PAD_Y + row * (TILE + LABEL_H + PAD_Y)

    sm = tile_img.split()[3].filter(ImageFilter.GaussianBlur(12))
    sh = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 100))
    sheet.paste(sh, (tx, ty + 8), sm)
    sheet.paste(tile_img, (tx, ty), tile_img)

    tw = sd.textbbox((0, 0), label, font=font)[2]
    sd.text((tx + (TILE - tw) // 2, ty + TILE + 10), label, fill=(224, 222, 218, 255), font=font)

sheet_path = os.path.join(OUT_DIR, "pure_combos_12.png")
sheet.convert("RGB").save(sheet_path)
print("SAVED:", sheet_path)
