import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "positions_16")
os.makedirs(OUT_DIR, exist_ok=True)

# EXACT colors from 04 Slate Minimal and 03 Cream Pocket (nothing else)
SLATE      = (61, 84, 98)     # 04 body
CREAM      = (242, 232, 214)  # 04 bezel/pill, 03 body
ESPRESSO   = (46, 32, 25)     # 03 bezel/pill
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

# Generic exact-layer screen drawer preserving exact 04/03 proportions
def draw_screen(canvas, outer, mid, inner, sx=0, sy=-58, dir_x=1, dir_y=1, centered=False, is_03=False, shadow=False, scale=1.0):
    if is_03:
        ohx, ohy, orad = 500 * scale, 455 * scale, 148 * scale
        mhx, mhy, mrad = 368 * scale, 342 * scale, 110 * scale
        ihx, ihy, irad = 224 * scale, 208 * scale, 76 * scale
        ox, oy = 32 * scale, 18 * scale
        mx, my = -40 * scale, -36 * scale
        ix, iy = -102 * scale, -96 * scale
    else:
        ohx, ohy, orad = 510 * scale, 488 * scale, 156 * scale
        mhx, mhy, mrad = 380 * scale, 358 * scale, 116 * scale
        ihx, ihy, irad = 232 * scale, 218 * scale, 78 * scale
        ox, oy = 44 * scale, 42 * scale
        mx, my = -34 * scale, -26 * scale
        ix, iy = -100 * scale, -92 * scale

    if centered:
        # Center outer frame cleanly at (sx, sy); mid and inner share center
        m_o = sdf_mask(rrect_sdf(DX - sx, DY - sy, ohx, ohy, orad))
        if shadow: canvas = soft_drop(canvas, m_o)
        paste_color(canvas, m_o, outer)
        paste_color(canvas, sdf_mask(rrect_sdf(DX - sx, DY - sy, mhx, mhy, mrad)), mid)
        paste_color(canvas, sdf_mask(rrect_sdf(DX - sx, DY - sy, ihx, ihy, irad)), inner)
        return canvas

    # Apply directional cascade sign around outer frame center
    dx_o = DX - sx + ox * dir_x
    dy_o = DY - sy + oy * dir_y
    dx_m = DX - sx + mx * dir_x
    dy_m = DY - sy + my * dir_y
    dx_i = DX - sx + ix * dir_x
    dy_i = DY - sy + iy * dir_y

    # Re-center the outer box center so flips stay inside the exact same slot!
    # Original 04 outer center is at (-44, sy-42); pull outer center to (sx, sy) when dir changes
    shift_fx = ox * dir_x
    shift_fy = oy * dir_y
    m_o = sdf_mask(rrect_sdf(dx_o - shift_fx, dy_o - shift_fy, ohx, ohy, orad))
    if shadow: canvas = soft_drop(canvas, m_o)
    paste_color(canvas, m_o, outer)
    paste_color(canvas, sdf_mask(rrect_sdf(dx_m - shift_fx, dy_m - shift_fy, mhx, mhy, mrad)), mid)
    paste_color(canvas, sdf_mask(rrect_sdf(dx_i - shift_fx, dy_i - shift_fy, ihx, ihy, irad)), inner)
    return canvas

# Helper: exact original 04 & 03 baselines pixel-for-pixel
def orig_04():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    shift_y = -58
    paste_color(c, sdf_mask(rrect_sdf(DX + 44, DY - shift_y + 42, 510, 488, 156)), CREAM)
    paste_color(c, sdf_mask(rrect_sdf(DX - 34, DY - shift_y - 26, 380, 358, 116)), DEEP_INK)
    paste_color(c, sdf_mask(rrect_sdf(DX - 100, DY - shift_y - 92, 232, 218, 78)), APRICOT)
    d = ImageDraw.Draw(c)
    by = CY + 544
    d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*APRICOT, 255))
    d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*CREAM, 255))
    return c, "ORG Dark (04)"

def orig_03():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    shift_y = -68
    m_o = sdf_mask(rrect_sdf(DX + 32, DY - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_o)
    paste_color(c, m_o, ESPRESSO)
    paste_color(c, sdf_mask(rrect_sdf(DX - 40, DY - shift_y - 36, 368, 342, 110)), DEEP_INK)
    paste_color(c, sdf_mask(rrect_sdf(DX - 102, DY - shift_y - 96, 224, 208, 76)), TERRACOTTA)
    d = ImageDraw.Draw(c)
    by = CY + 530
    d.rounded_rectangle([CX - 340, by - 38, CX - 40, by + 38], radius=38, fill=(*ESPRESSO, 255))
    d.ellipse([CX + 46, by - 44, CX + 134, by + 44], fill=(*SAGE, 255))
    d.ellipse([CX + 204, by - 44, CX + 292, by + 44], fill=(*TERRACOTTA, 255))
    return c, "ORG Light (03)"

def horiz_04(canvas, y_off):
    d = ImageDraw.Draw(canvas)
    by = CY + y_off
    d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*APRICOT, 255))
    d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*CREAM, 255))

def horiz_03(canvas, y_off):
    d = ImageDraw.Draw(canvas)
    by = CY + y_off
    d.rounded_rectangle([CX - 340, by - 38, CX - 40, by + 38], radius=38, fill=(*ESPRESSO, 255))
    d.ellipse([CX + 46, by - 44, CX + 134, by + 44], fill=(*SAGE, 255))
    d.ellipse([CX + 204, by - 44, CX + 292, by + 44], fill=(*TERRACOTTA, 255))

def vert_04(canvas, x_off):
    d = ImageDraw.Draw(canvas)
    bx = CX + x_off
    d.ellipse([bx - 30, CY - 210, bx + 30, CY - 150], fill=(*APRICOT, 255))
    d.ellipse([bx - 30, CY - 110, bx + 30, CY - 50], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([bx - 28, CY - 8, bx + 28, CY + 198], radius=28, fill=(*CREAM, 255))

def vert_03(canvas, x_off):
    d = ImageDraw.Draw(canvas)
    bx = CX + x_off
    d.ellipse([bx - 44, CY - 292, bx + 44, CY - 204], fill=(*TERRACOTTA, 255))
    d.ellipse([bx - 44, CY - 134, bx + 44, CY - 46], fill=(*SAGE, 255))
    d.rounded_rectangle([bx - 38, CY + 40, bx + 38, CY + 340], radius=38, fill=(*ESPRESSO, 255))

# 01: 04 controls on TOP
def p01():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    horiz_04(c, -544)
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=96, dir_x=1, dir_y=1, is_03=False, shadow=False)
    return c, "01 04 top row"

# 02: 03 controls on TOP
def p02():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    horiz_03(c, -530)
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=0, sy=96, dir_x=1, dir_y=1, is_03=True, shadow=True)
    return c, "02 03 top row"

# 03: 04 inner cascaded top-left
def p03():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=-100, dir_x=-1, dir_y=-1, is_03=False, shadow=False)
    horiz_04(c, 544)
    return c, "03 04 top-left"

# 04: 04 inner cascaded top-right
def p04():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=-100, dir_x=1, dir_y=-1, is_03=False, shadow=False)
    horiz_04(c, 544)
    return c, "04 04 top-right"

# 05: 03 centered concentric layers
def p05():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=0, sy=-86, centered=True, is_03=True, shadow=True)
    horiz_03(c, 530)
    return c, "05 03 centered"

# 06: 04 centered concentric layers
def p06():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=-96, centered=True, is_03=False, shadow=False)
    horiz_04(c, 544)
    return c, "06 04 centered"

# 07: 04 vertical controls on RIGHT
def p07():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=-96, sy=0, dir_x=1, dir_y=1, is_03=False, shadow=False, scale=0.90)
    vert_04(c, 532)
    return c, "07 04 side right"

# 08: 03 vertical controls on RIGHT
def p08():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=-106, sy=0, dir_x=1, dir_y=1, is_03=True, shadow=True, scale=0.90)
    vert_03(c, 530)
    return c, "08 03 side right"

# 09: 04 vertical controls on LEFT
def p09():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=96, sy=0, dir_x=-1, dir_y=1, is_03=False, shadow=False, scale=0.90)
    vert_04(c, -532)
    return c, "09 04 side left"

# 10: 03 vertical controls on LEFT
def p10():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=106, sy=0, dir_x=-1, dir_y=1, is_03=True, shadow=True, scale=0.90)
    vert_03(c, -530)
    return c, "10 03 side left"

# 11: 04 split bottom (dots pinned left bezel edge, pill pinned right)
def p11():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=-96, dir_x=1, dir_y=1, is_03=False, shadow=False)
    d = ImageDraw.Draw(c)
    by = CY + 544
    d.ellipse([CX - 500, by - 30, CX - 440, by + 30], fill=(*APRICOT, 255))
    d.ellipse([CX - 400, by - 30, CX - 340, by + 30], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([CX + 294, by - 28, CX + 500, by + 28], radius=28, fill=(*CREAM, 255))
    return c, "11 04 split bot"

# 12: 03 split bottom (pill pinned left bezel edge, dots pinned right)
def p12():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=0, sy=-86, dir_x=1, dir_y=1, is_03=True, shadow=True)
    d = ImageDraw.Draw(c)
    by = CY + 530
    d.rounded_rectangle([CX - 494, by - 38, CX - 194, by + 38], radius=38, fill=(*ESPRESSO, 255))
    d.ellipse([CX + 266, by - 44, CX + 354, by + 44], fill=(*SAGE, 255))
    d.ellipse([CX + 406, by - 44, CX + 494, by + 44], fill=(*TERRACOTTA, 255))
    return c, "12 03 split bot"

# 13: 04 dots above screen, pill below screen
def p13():
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_screen(c, CREAM, DEEP_INK, APRICOT, sx=0, sy=0, dir_x=1, dir_y=1, is_03=False, shadow=False, scale=0.84)
    d = ImageDraw.Draw(c)
    ty = CY - 556
    d.ellipse([CX - 82, ty - 30, CX - 22, ty + 30], fill=(*APRICOT, 255))
    d.ellipse([CX + 22, ty - 30, CX + 82, ty + 30], fill=(*DEEP_INK, 255))
    by = CY + 556
    d.rounded_rectangle([CX - 103, by - 28, CX + 103, by + 28], radius=28, fill=(*CREAM, 255))
    return c, "13 04 split top/bot"

# 14: 03 dots above screen, pill below screen
def p14():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_screen(c, ESPRESSO, DEEP_INK, TERRACOTTA, sx=0, sy=0, dir_x=1, dir_y=1, is_03=True, shadow=True, scale=0.84)
    d = ImageDraw.Draw(c)
    ty = CY - 550
    d.ellipse([CX - 114, ty - 44, CX - 26, ty + 44], fill=(*SAGE, 255))
    d.ellipse([CX + 26, ty - 44, CX + 114, ty + 44], fill=(*TERRACOTTA, 255))
    by = CY + 550
    d.rounded_rectangle([CX - 150, by - 38, CX + 150, by + 38], radius=38, fill=(*ESPRESSO, 255))
    return c, "14 03 split top/bot"

funcs = [orig_04, orig_03, p01, p02, p03, p04, p05, p06, p07, p08, p09, p10, p11, p12, p13, p14]

COLS, ROWS = 4, 4
TILE = 310
PAD_X, PAD_Y = 28, 34
LABEL_H = 38
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (26, 27, 30, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 20)
except Exception:
    font = ImageFont.load_default()

mask_1024 = Image.fromarray(squircle_mask(SIZE, 96, power=4.68), mode="L")

for idx, fn in enumerate(funcs):
    img_ss, label = fn()
    img_1024 = img_ss.resize((SIZE, SIZE), Image.LANCZOS)
    img_1024 = tactile_matte_grain(img_1024, strength=5.4, seed=400 + idx)
    img_1024.putalpha(mask_1024)
    img_1024.save(os.path.join(OUT_DIR, f"pos_{idx+1:02d}.png"))

    tile_img = img_1024.resize((TILE, TILE), Image.LANCZOS)
    col = idx % COLS
    row = idx // COLS
    tx = PAD_X + col * (TILE + PAD_X)
    ty = PAD_Y + row * (TILE + LABEL_H + PAD_Y)

    # Subtle highlight border card behind the two original baselines
    if idx < 2:
        sd.rounded_rectangle([tx - 10, ty - 10, tx + TILE + 10, ty + TILE + LABEL_H + 4],
                             radius=18, outline=(120, 124, 132, 255), width=2)

    sm = tile_img.split()[3].filter(ImageFilter.GaussianBlur(10))
    sh = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 100))
    sheet.paste(sh, (tx, ty + 7), sm)
    sheet.paste(tile_img, (tx, ty), tile_img)

    tw = sd.textbbox((0, 0), label, font=font)[2]
    fill_col = (242, 232, 214, 255) if idx < 2 else (218, 216, 212, 255)
    sd.text((tx + (TILE - tw) // 2, ty + TILE + 8), label, fill=fill_col, font=font)

sheet_path = os.path.join(OUT_DIR, "positions_16.png")
sheet.convert("RGB").save(sheet_path)
print("SAVED:", sheet_path)
