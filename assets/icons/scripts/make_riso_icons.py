import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "risograph_trio")
os.makedirs(OUT_DIR, exist_ok=True)

# Warm analog Mellel 6 inspired palette
TERRACOTTA = (196, 84, 53)     # #C45435
RUST_DARK  = (146, 56, 36)     # #923824
CREAM      = (242, 231, 210)   # #F2E7D2
SAND       = (220, 196, 158)   # #DCC49E
ESPRESSO   = (49, 34, 27)      # #31221B
UMBER      = (74, 49, 38)      # #4A3126
BG_SLATE   = (34, 34, 36)      # Clean neutral presentation backdrop

SIZE = 1024
SS = 2  # 2x supersampling for razor sharp anti-aliasing
W = SIZE * SS

def squircle_mask(size, margin, power=4.6):
    """Superellipse macOS-like icon mask."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    r = c - margin
    nx = np.abs((xx - c) / r)
    ny = np.abs((yy - c) / r)
    d = (nx ** power + ny ** power) ** (1.0 / power)
    # Anti-alias over ~1.5 pixels
    alpha = np.clip((1.0 - d) * (r * 0.5), 0.0, 1.0)
    return (alpha * 255).astype(np.uint8)

def add_riso_grain(img_rgba, strength=14, speckle_prob=0.045, seed=42):
    """Authentic Mellel 6 / Spotify tactile analog print grain."""
    rng = np.random.default_rng(seed)
    arr = np.array(img_rgba, dtype=np.float32)
    h, w, _ = arr.shape
    # Fine monochrome grain
    noise = rng.normal(0.0, strength, (h, w, 1))
    # Subtle coarser paper fiber grain
    small_h, small_w = h // 2, w // 2
    coarse = rng.normal(0.0, strength * 0.55, (small_h, small_w))
    coarse_img = Image.fromarray(np.clip(coarse + 128, 0, 255).astype(np.uint8), mode="L").resize((w, h), Image.BILINEAR)
    coarse_arr = (np.array(coarse_img, dtype=np.float32) - 128.0)[:, :, None]
    # Sparse risograph cream/dark ink flecks
    roll = rng.random((h, w))
    fleck = np.zeros((h, w, 1), dtype=np.float32)
    fleck[roll < speckle_prob * 0.5] = -26.0
    fleck[roll > 1.0 - speckle_prob * 0.5] = 22.0

    rgb = arr[:, :, :3] + noise + coarse_arr + fleck
    # Very slight warm shift in bright noise
    arr[:, :, :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

def soft_paper_shadow(canvas, shape_mask, offset=(0, 8), blur=18, alpha=85):
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fill = Image.new("RGBA", canvas.size, (20, 12, 9, alpha))
    sm = shape_mask.filter(ImageFilter.GaussianBlur(blur))
    shadow.paste(fill, offset, sm)
    return Image.alpha_composite(canvas, shadow)

def finalize_icon(icon_layer_ss, filename, seed=1):
    # Downsample to 1024 with LANCZOS
    icon_1024 = icon_layer_ss.resize((SIZE, SIZE), Image.LANCZOS)
    mask_arr = squircle_mask(SIZE, margin=102, power=4.7)
    mask = Image.fromarray(mask_arr, mode="L")

    # Apply grain ONLY inside the icon squircle
    grained = add_riso_grain(icon_1024, strength=10.5, speckle_prob=0.055, seed=seed)
    grained.putalpha(mask)

    # Save transparent PNG
    png_path = os.path.join(OUT_DIR, filename + ".png")
    grained.save(png_path)

    # Also save preview on clean neutral dark-grey matte canvas so edges read accurately
    bg = Image.new("RGBA", (SIZE, SIZE), (*BG_SLATE, 255))
    # Subtle drop shadow behind icon
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    sm = mask.filter(ImageFilter.GaussianBlur(22))
    shadow.paste(Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 110)), (0, 16), sm)
    bg = Image.alpha_composite(bg, shadow)
    bg = Image.alpha_composite(bg, grained)
    prev_path = os.path.join(OUT_DIR, filename + "_preview.png")
    bg.convert("RGB").save(prev_path)
    print(prev_path)

def draw_thick_arc(draw, cx, cy, r_mid, thickness, start_deg, end_deg, color, rounded_caps=True):
    """Draw a thick smooth ring arc with rounded pill caps."""
    bbox = [cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid]
    steps = max(48, int(abs(end_deg - start_deg) * 1.5))
    pts = []
    for i in range(steps + 1):
        ang = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + r_mid * math.cos(ang), cy + r_mid * math.sin(ang)))
    draw.line(pts, fill=color, width=int(thickness), joint="curve")
    if rounded_caps:
        hr = thickness / 2.0
        for px, py in (pts[0], pts[-1]):
            draw.ellipse([px - hr, py - hr, px + hr, py + hr], fill=color)

# CONCEPT 1: "Analog Orbit" - LocalSend-style segmented geometric ring in terracotta + cream on espresso
c1 = Image.new("RGBA", (W, W), (*ESPRESSO, 255))
# Subtle inner bevel-free lighter inner disk for depth
d1 = ImageDraw.Draw(c1)
cx = cy = W / 2.0

# 6 chunky terracotta arcs
m_arcs = Image.new("L", (W, W), 0)
da = ImageDraw.Draw(m_arcs)
r_ring = 500
thick = 112
for k in range(6):
    a0 = k * 60 + 13
    a1 = a0 + 34
    draw_thick_arc(da, cx, cy, r_ring, thick, a0, a1, 255)
c1 = soft_paper_shadow(c1, m_arcs, offset=(0, 10), blur=20, alpha=90)
# Slight risograph shadow offset in deep rust
rust_layer = Image.new("RGBA", (W, W), (*RUST_DARK, 255))
c1.paste(rust_layer, (-10, 10), m_arcs)
c1.paste(Image.new("RGBA", (W, W), (*TERRACOTTA, 255)), (0, 0), m_arcs)

# Center cream disc + playful off-center espresso crescent/dot (suggests dual layers)
m_disc = Image.new("L", (W, W), 0)
ImageDraw.Draw(m_disc).ellipse([cx - 245, cy - 245, cx + 245, cy + 245], fill=255)
c1 = soft_paper_shadow(c1, m_disc, offset=(0, 10), blur=18, alpha=80)
c1.paste(Image.new("RGBA", (W, W), (*CREAM, 255)), (0, 0), m_disc)

# Small bold terracotta dot tucked slightly off-center (warm pulse / node)
dot_r = 76
ImageDraw.Draw(c1).ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(*ESPRESSO, 255))
# Tiny crisp sand ring accent
finalize_icon(c1, "riso_1_orbit", seed=11)

# CONCEPT 2: "Overprint Tiles" - Two overlapping rounded geometric shapes on terracotta (Parallels x Mellel 6 riso overprint)
c2 = Image.new("RGBA", (W, W), (*TERRACOTTA, 255))
# Mask A (lower-left): warm cream rounded square
mA = Image.new("L", (W, W), 0)
ImageDraw.Draw(mA).rounded_rectangle([cx - 490, cy - 170, cx + 120, cy + 440], radius=128, fill=255)
# Mask B (upper-right): deep espresso rounded square
mB = Image.new("L", (W, W), 0)
ImageDraw.Draw(mB).rounded_rectangle([cx - 120, cy - 440, cx + 490, cy + 170], radius=128, fill=255)

# Overlap intersection mask
arrA = np.array(mA)
arrB = np.array(mB)
mAB = Image.fromarray(np.minimum(arrA, arrB), mode="L")

c2 = soft_paper_shadow(c2, mA, offset=(0, 12), blur=22, alpha=70)
c2 = soft_paper_shadow(c2, mB, offset=(0, 12), blur=22, alpha=70)

# Risograph slight misregistration feel: shadow sand edge under mA
c2.paste(Image.new("RGBA", (W, W), (*CREAM, 255)), (0, 0), mA)
c2.paste(Image.new("RGBA", (W, W), (*ESPRESSO, 255)), (0, 0), mB)
# Overprint intersection in warm rust-sand punch!
c2.paste(Image.new("RGBA", (W, W), (*SAND, 255)), (0, 0), mAB)
# Clean subtle inner geometric dot inside intersection
ImageDraw.Draw(c2).ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=(*RUST_DARK, 255))
finalize_icon(c2, "riso_2_overprint", seed=22)

# CONCEPT 3: "Framed Rhythm" - Spotify thick terracotta frame + espresso face + 3 playful cream geometric glyphs (stacked arcs / waves)
c3 = Image.new("RGBA", (W, W), (*TERRACOTTA, 255))
inner_mask_arr = squircle_mask(W, margin=365, power=4.7)
inner_mask = Image.fromarray(inner_mask_arr, mode="L")
c3.paste(Image.new("RGBA", (W, W), (*ESPRESSO, 255)), (0, 0), inner_mask)

# Inside: bold minimal geometric "split stack" mark in cream (3 chunky asymmetric pill bars)
# Top bar slightly left, middle bar full center with a small warm gap, bottom bar slightly right -> hints at transfer/flow/path
m_bars = Image.new("L", (W, W), 0)
db = ImageDraw.Draw(m_bars)
# Slight playful -6 deg tilt like Spotify's energy
bar_layer = Image.new("L", (W, W), 0)
dbl = ImageDraw.Draw(bar_layer)
dbl.rounded_rectangle([cx - 350, cy - 235, cx + 190, cy - 125], radius=55, fill=255)
dbl.rounded_rectangle([cx - 350, cy - 55,  cx + 350, cy + 55],  radius=55, fill=255)
dbl.rounded_rectangle([cx - 190, cy + 125, cx + 350, cy + 235], radius=55, fill=255)
# Bold terracotta circle accents on the alternating open ends
rot_bars = bar_layer.rotate(0, resample=Image.BICUBIC)
c3 = soft_paper_shadow(c3, rot_bars, offset=(0, 8), blur=14, alpha=80)
c3.paste(Image.new("RGBA", (W, W), (*CREAM, 255)), (0, 0), rot_bars)

# Two vibrant terracotta dots completing the negative space
d3 = ImageDraw.Draw(c3)
d3.ellipse([cx + 240, cy - 235, cx + 350, cy - 125], fill=(*TERRACOTTA, 255))
d3.ellipse([cx - 350, cy + 125, cx - 240, cy + 235], fill=(*TERRACOTTA, 255))
finalize_icon(c3, "riso_3_framed", seed=33)

