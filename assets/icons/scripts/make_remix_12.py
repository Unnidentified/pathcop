import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "remix_12")
os.makedirs(OUT_DIR, exist_ok=True)

# Exact shared palette from 04 Slate Minimal + 03 Cream Pocket
SLATE      = (61, 84, 98)     # #3D5462
SLATE_DEEP = (43, 60, 72)     # #2B3C48
CREAM      = (242, 232, 214)  # #F2E8D6
CREAM_SOFT = (224, 212, 190)  # #E0D4BE
ESPRESSO   = (46, 32, 25)     # #2E2019
INK        = (34, 31, 29)     # #221F1D
APRICOT    = (218, 114, 72)   # #DA7248
TERRACOTTA = (200, 86, 54)    # #C85636
SAGE       = (122, 146, 119)  # #7A9277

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
    med = rng.normal(0.0, strength * 0.36, (h // 2, w // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize((w, h), Image.BILINEAR)
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

def grid():
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    return xx - CX, yy - CY

DX, DY = grid()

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

def soft_drop(canvas, mask, dy=12, blur=16, alpha=52):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fill = Image.new("RGBA", canvas.size, (14, 12, 10, alpha))
    sm = mask.filter(ImageFilter.GaussianBlur(blur))
    sh.paste(fill, (0, dy), sm)
    return Image.alpha_composite(canvas, sh)

def draw_tv_stack(canvas, outer_col, mid_col, inner_col, shift_y=-62, shadow_alpha=48, flip_x=False, flip_y=False, centered=False, inner_circle=False, ring_col=None):
    sx = -1.0 if flip_x else 1.0
    sy = -1.0 if flip_y else 1.0
    if centered:
        ox, oy = 0.0, 0.0
        mx, my = 0.0, 0.0
        ix, iy = 0.0, 0.0
    else:
        ox, oy = 40.0 * sx, 38.0 * sy
        mx, my = -34.0 * sx, -26.0 * sy
        ix, iy = -98.0 * sx, -90.0 * sy

    m_outer = sdf_mask(rrect_sdf(DX + ox, DY - shift_y + oy, 505, 476, 152))
    if shadow_alpha > 0:
        canvas = soft_drop(canvas, m_outer, dy=12, blur=18, alpha=shadow_alpha)
    paste_color(canvas, m_outer, outer_col)

    m_mid = sdf_mask(rrect_sdf(DX + mx, DY - shift_y + my, 376, 352, 114))
    paste_color(canvas, m_mid, mid_col)

    if ring_col is not None:
        m_ring = sdf_mask(rrect_sdf(DX + ix, DY - shift_y + iy, 286, 268, 92))
        paste_color(canvas, m_ring, ring_col)
        ihx, ihy, ir = 212, 198, 70
    else:
        ihx, ihy, ir = 230, 216, 76

    if inner_circle:
        m_in = sdf_mask(np.sqrt((DX + ix) ** 2 + (DY - shift_y + iy) ** 2) - 208)
    else:
        m_in = sdf_mask(rrect_sdf(DX + ix, DY - shift_y + iy, ihx, ihy, ir))
    paste_color(canvas, m_in, inner_col)
    return canvas

def buttons_minimal_04(canvas, c_dot1, c_dot2, c_pill, y_off=544, reverse=False):
    d = ImageDraw.Draw(canvas)
    by = CY + y_off
    if not reverse:
        d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*c_dot1, 255))
        d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*c_dot2, 255))
        d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*c_pill, 255))
    else:
        d.rounded_rectangle([CX - 198, by - 28, CX + 8, by + 28], radius=28, fill=(*c_pill, 255))
        d.ellipse([CX + 50, by - 30, CX + 110, by + 30], fill=(*c_dot2, 255))
        d.ellipse([CX + 150, by - 30, CX + 210, by + 30], fill=(*c_dot1, 255))

def buttons_chunky_03(canvas, c_pill, c_dot1, c_dot2, y_off=534, reverse=False):
    d = ImageDraw.Draw(canvas)
    by = CY + y_off
    if not reverse:
        d.rounded_rectangle([CX - 332, by - 38, CX - 38, by + 38], radius=38, fill=(*c_pill, 255))
        d.ellipse([CX + 46, by - 44, CX + 134, by + 44], fill=(*c_dot1, 255))
        d.ellipse([CX + 200, by - 44, CX + 288, by + 44], fill=(*c_dot2, 255))
    else:
        d.ellipse([CX - 288, by - 44, CX - 200, by + 44], fill=(*c_dot2, 255))
        d.ellipse([CX - 134, by - 44, CX - 46, by + 44], fill=(*c_dot1, 255))
        d.rounded_rectangle([CX + 38, by - 38, CX + 332, by + 38], radius=38, fill=(*c_pill, 255))

def two_tone_canvas(top_col, bot_col, split_y=360):
    c = Image.new("RGBA", (W, W), (*top_col, 255))
    d = ImageDraw.Draw(c)
    d.rectangle([0, CY + split_y, W, W], fill=(*bot_col, 255))
    return c

# 12 curated cross-combinations strictly from 04 Slate Minimal + 03 Cream Pocket
def m01():
    # 04 body/bezel + 03 chunky pill/sage/terracotta buttons
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_tv_stack(c, CREAM, INK, TERRACOTTA, shift_y=-66, shadow_alpha=42)
    buttons_chunky_03(c, CREAM, SAGE, APRICOT, y_off=540)
    return c, "01 Slate + 03 Controls"

def m02():
    # 03 cream body + 04 slate outer bezel + espresso/apricot screen + sage dot
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_tv_stack(c, SLATE, INK, APRICOT, shift_y=-66, shadow_alpha=36)
    buttons_chunky_03(c, SLATE, SAGE, TERRACOTTA, y_off=540)
    return c, "02 Cream + Slate Bezel"

def m03():
    # Deep espresso body (03's bezel color) + 04 cream bezel + terracotta + 04 tiny buttons with sage
    c = Image.new("RGBA", (W, W), (*ESPRESSO, 255))
    c = draw_tv_stack(c, CREAM, INK, TERRACOTTA, shift_y=-62, shadow_alpha=52)
    buttons_minimal_04(c, APRICOT, SAGE, CREAM, y_off=544)
    return c, "03 Espresso + Cream TV"

def m04():
    # 04 slate body + 03 espresso outer bezel + cream inner screen + apricot core
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_tv_stack(c, ESPRESSO, CREAM, APRICOT, shift_y=-62, shadow_alpha=48)
    buttons_minimal_04(c, APRICOT, SAGE, CREAM, y_off=544)
    return c, "04 Slate + Espresso"

def m05():
    # Light mode: cream body + crisp slate outer + espresso ring + terracotta core (maximum depth!)
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_tv_stack(c, ESPRESSO, SLATE, TERRACOTTA, shift_y=-64, shadow_alpha=32, ring_col=INK)
    buttons_minimal_04(c, TERRACOTTA, SAGE, ESPRESSO, y_off=544)
    return c, "05 Cream High-Contrast"

def m06():
    # 04 refined: adds 03's sage dot into 04's tiny button bar + slightly richer screen contrast
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_tv_stack(c, CREAM, ESPRESSO, APRICOT, shift_y=-60, shadow_alpha=0)
    buttons_minimal_04(c, APRICOT, SAGE, CREAM, y_off=542)
    return c, "06 Slate + Sage Pip"

def m07():
    # Flipped corner orientation (inner pops up-left) + reversed chunky controls
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_tv_stack(c, CREAM, INK, APRICOT, shift_y=-66, shadow_alpha=42, flip_x=True, flip_y=True)
    buttons_minimal_04(c, TERRACOTTA, SAGE, CREAM, y_off=544, reverse=True)
    return c, "07 Slate Flipped"

def m08():
    # Two-tone hardware deck: slate upper + deep espresso control strip
    c = two_tone_canvas(SLATE, ESPRESSO, split_y=396)
    c = draw_tv_stack(c, CREAM, INK, APRICOT, shift_y=-104, shadow_alpha=48)
    buttons_chunky_03(c, CREAM, SAGE, TERRACOTTA, y_off=582)
    return c, "08 Slate / Espresso Deck"

def m09():
    # Light two-tone hardware deck: cream upper + dusty slate control strip
    c = two_tone_canvas(CREAM, SLATE, split_y=396)
    c = draw_tv_stack(c, ESPRESSO, INK, TERRACOTTA, shift_y=-104, shadow_alpha=36)
    buttons_chunky_03(c, CREAM, SAGE, APRICOT, y_off=582)
    return c, "09 Cream / Slate Deck"

def m10():
    # Centered symmetrical screen + 04 palette + 03's espresso pill-dot-dot balance
    c = Image.new("RGBA", (W, W), (*SLATE, 255))
    c = draw_tv_stack(c, CREAM, INK, APRICOT, shift_y=-66, shadow_alpha=42, centered=True)
    buttons_chunky_03(c, CREAM, SAGE, APRICOT, y_off=542, reverse=True)
    return c, "10 Centered Classic"

def m11():
    # Promotes 03's sage green to main shell + 04's cream bezel/ink/apricot + 04 tiny buttons
    c = Image.new("RGBA", (W, W), (*SAGE, 255))
    c = draw_tv_stack(c, CREAM, INK, TERRACOTTA, shift_y=-62, shadow_alpha=40)
    buttons_minimal_04(c, TERRACOTTA, ESPRESSO, CREAM, y_off=544)
    return c, "11 Sage Shell + 04"

def m12():
    # Cream body + espresso housing + concentric slate ring + apricot rounded core
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    c = draw_tv_stack(c, ESPRESSO, SLATE, APRICOT, shift_y=-64, shadow_alpha=38, inner_circle=True)
    buttons_chunky_03(c, ESPRESSO, SAGE, TERRACOTTA, y_off=540)
    return c, "12 Cream + Slate Lens"

funcs = [m01, m02, m03, m04, m05, m06, m07, m08, m09, m10, m11, m12]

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
    img_1024 = tactile_matte_grain(img_1024, strength=5.4, seed=500 + idx)
    img_1024.putalpha(mask_1024)
    img_1024.save(os.path.join(OUT_DIR, f"remix_{idx+1:02d}.png"))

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

sheet_path = os.path.join(OUT_DIR, "remix_12.png")
sheet.convert("RGB").save(sheet_path)
print("SAVED:", sheet_path)
