import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dark_3d")
os.makedirs(OUT_DIR, exist_ok=True)

# EXACT 04 Slate Minimal palette
SLATE    = np.array([61, 84, 98], dtype=np.float32)
CREAM    = np.array([242, 232, 214], dtype=np.float32)
DEEP_INK = np.array([36, 33, 31], dtype=np.float32)
APRICOT  = np.array([218, 114, 72], dtype=np.float32)

SIZE = 1024
SS = 2
W = SIZE * SS
CX = CY = (W - 1) / 2.0
yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
DX, DY = xx - CX, yy - CY

def rrect_sdf(px, py, hx, hy, r):
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r

def squircle_sdf(px, py, r, power=4.68):
    nx = np.abs(px / r)
    ny = np.abs(py / r)
    d = (nx ** power + ny ** power) ** (1.0 / power)
    return (d - 1.0) * r

def smooth_step(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def bevel_profile(sdf, width, invert=False):
    """Smooth convex height (0 outside, 1 flat plateau inside)."""
    # sdf < 0 inside
    t = np.clip(-sdf / max(width, 1e-4), 0.0, 1.0)
    # Circular quarter-arc bevel for authentic rounded machined plastic edge
    h = np.sqrt(np.maximum(0.0, 2.0 * t - t * t))
    return (1.0 - h) if invert else h

def shade_from_height(rgb, h, light_dir=(-0.48, -0.70, 0.53), bump=1.0, spec_pow=36.0, spec_str=0.0, ambient=0.88, diffuse=0.22):
    """Compute crisp studio lighting from a heightmap."""
    gy, gx = np.gradient(h * bump)
    nx, ny, nz = -gx, -gy, np.ones_like(gx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / norm, ny / norm, nz / norm

    lx, ly, lz = light_dir
    ll = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll

    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    lit = ambient + diffuse * ndotl
    # Subtle cool-shadow falloff where facing away from light
    back = np.clip(-(nx * lx + ny * ly), 0.0, 1.0)
    lit = lit - back * (diffuse * 0.42)

    out = rgb * lit[:, :, None]

    if spec_str > 0.0:
        # Half vector (view = 0,0,1)
        hx, hy, hz = lx, ly, lz + 1.0
        hl = np.sqrt(hx * hx + hy * hy + hz * hz)
        hx, hy, hz = hx / hl, hy / hl, hz / hl
        ndoth = np.clip(nx * hx + ny * hy + nz * hz, 0.0, 1.0)
        spec = (ndoth ** spec_pow) * spec_str
        out = out + spec[:, :, None] * 255.0

    return np.clip(out, 0, 255)

def mask_alpha(sdf):
    return np.clip(0.5 - sdf * 0.5, 0.0, 1.0)

def cast_shadow_layer(sdf, dx_sh, dy_sh, blur_px, strength):
    m = Image.fromarray((mask_alpha(sdf) * 255).astype(np.uint8), mode="L")
    m = m.filter(ImageFilter.GaussianBlur(blur_px))
    arr = np.array(m, dtype=np.float32) / 255.0
    # Shift down-right
    shifted = np.zeros_like(arr)
    sy, sx = int(dy_sh), int(dx_sh)
    y0, y1 = max(0, sy), min(W, W + sy)
    x0, x1 = max(0, sx), min(W, W + sx)
    shifted[y0:y1, x0:x1] = arr[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
    return np.clip(shifted * strength, 0.0, 1.0)

def render_variant(strength_mode):
    # Parameters tuned per mode: flat / subtle / sculpted / hardware
    if strength_mode == "flat":
        bump_body = 0.0
        bump_bezel = 0.0
        bump_cav = 0.0
        bump_inner = 0.0
        bump_btn = 0.0
        sh_bezel = 0.0
        sh_inner = 0.0
        sh_btn = 0.0
        spec_inner = 0.0
        spec_body = 0.0
        inner_ao = 0.0
        bounce = 0.0
        grad_tilt = 0.0
    elif strength_mode == "subtle":
        bump_body = 16.0
        bump_bezel = 22.0
        bump_cav = 20.0
        bump_inner = 18.0
        bump_btn = 14.0
        sh_bezel = 0.28
        sh_inner = 0.22
        sh_btn = 0.24
        spec_inner = 0.14
        spec_body = 0.04
        inner_ao = 0.28
        bounce = 0.10
        grad_tilt = 0.05
    elif strength_mode == "sculpted":
        bump_body = 32.0
        bump_bezel = 40.0
        bump_cav = 38.0
        bump_inner = 34.0
        bump_btn = 24.0
        sh_bezel = 0.42
        sh_inner = 0.30
        sh_btn = 0.34
        spec_inner = 0.24
        spec_body = 0.07
        inner_ao = 0.42
        bounce = 0.18
        grad_tilt = 0.09
    else:  # "deep"
        bump_body = 50.0
        bump_bezel = 58.0
        bump_cav = 54.0
        bump_inner = 48.0
        bump_btn = 32.0
        sh_bezel = 0.56
        sh_inner = 0.40
        sh_btn = 0.44
        spec_inner = 0.32
        spec_body = 0.10
        inner_ao = 0.54
        bounce = 0.24
        grad_tilt = 0.13

    # Exact 04 geometry
    shift_y = -58.0
    s_body  = squircle_sdf(DX, DY, 832.0, power=4.68)
    s_bezel = rrect_sdf(DX + 44, DY - shift_y + 42, 510, 488, 156)
    s_cav   = rrect_sdf(DX - 34, DY - shift_y - 26, 380, 358, 116)
    s_inner = rrect_sdf(DX - 100, DY - shift_y - 92, 232, 218, 78)

    # Bottom 3 controls (exact 04 positions)
    by = 544.0
    s_b1 = np.sqrt((DX + 180) ** 2 + (DY - by) ** 2) - 30.0
    s_b2 = np.sqrt((DX + 80)  ** 2 + (DY - by) ** 2) - 30.0
    s_b3 = rrect_sdf(DX - 95, DY - by, 103, 28, 28)

    # 1. Outer slate body (subtle top-left studio gradient + machined squircle rim)
    h_body = np.array(Image.fromarray(np.clip(bevel_profile(s_body, 66.0) * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)), dtype=np.float32) / 255.0
    base_rgb = np.broadcast_to(SLATE, (W, W, 3)).copy()
    if grad_tilt > 0:
        g = (-(DX + DY) / (W * 0.9))
        base_rgb = np.clip(base_rgb * (1.0 + g[:, :, None] * grad_tilt), 0, 255)
    canvas = shade_from_height(base_rgb, h_body, bump=bump_body, spec_pow=48, spec_str=spec_body, ambient=0.86, diffuse=0.26)

    # Ambient + directional drop shadow from raised cream bezel onto slate body
    if sh_bezel > 0:
        sh1 = cast_shadow_layer(s_bezel, 14, 24, 26, sh_bezel * 0.72)
        sh2 = cast_shadow_layer(s_bezel, 4, 8, 9, sh_bezel * 0.55)
        sh = np.clip(sh1 + sh2, 0.0, 0.72)
        canvas = canvas * (1.0 - sh[:, :, None] * 0.85)

    # 2. Raised cream molded bezel
    m_bezel = mask_alpha(s_bezel)
    h_bezel = np.array(Image.fromarray(np.clip(bevel_profile(s_bezel, 40.0) * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0
    bezel_rgb = np.broadcast_to(CREAM, (W, W, 3)).copy()
    if grad_tilt > 0:
        g = (-(DX + DY) / (W * 1.1))
        bezel_rgb = np.clip(bezel_rgb * (1.0 + g[:, :, None] * grad_tilt * 0.55), 0, 255)
    bezel_lit = shade_from_height(bezel_rgb, h_bezel, bump=bump_bezel, spec_pow=44, spec_str=spec_body * 0.65, ambient=0.90, diffuse=0.22)
    canvas = canvas * (1.0 - m_bezel[:, :, None]) + bezel_lit * m_bezel[:, :, None]

    # 3. Recessed deep-ink screen cavity (carved INWARD with inner top-left AO shadow!)
    m_cav = mask_alpha(s_cav)
    h_cav = -(np.array(Image.fromarray(np.clip(bevel_profile(s_cav, 34.0) * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0)
    cav_rgb = np.broadcast_to(DEEP_INK, (W, W, 3)).copy()
    cav_lit = shade_from_height(cav_rgb, h_cav, bump=bump_cav, spec_pow=28, spec_str=0.0, ambient=0.94, diffuse=0.28)
    # Inner ambient occlusion darkening along top-left edge inside the recess
    if inner_ao > 0:
        ao = np.exp(-np.clip(-s_cav, 0, 120) / 30.0) * mask_alpha(s_cav)
        # Directional top-left inner shadow
        inv_edge = np.clip(1.0 - mask_alpha(rrect_sdf(DX - 34 - 14, DY - shift_y - 26 - 18, 380, 358, 116)), 0.0, 1.0)
        inv_blur = np.array(Image.fromarray((inv_edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)), dtype=np.float32) / 255.0
        ao_total = np.clip(ao * inner_ao * 0.65 + inv_blur * inner_ao * 0.85, 0.0, 0.78)
        cav_lit = cav_lit * (1.0 - ao_total[:, :, None])

    # Subtle warm bounce light cast by the apricot glass onto the surrounding dark cavity
    if bounce > 0:
        glow = np.array(Image.fromarray((mask_alpha(s_inner) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(38)), dtype=np.float32) / 255.0
        cav_lit = np.clip(cav_lit + glow[:, :, None] * APRICOT * bounce, 0, 255)

    canvas = canvas * (1.0 - m_cav[:, :, None]) + cav_lit * m_cav[:, :, None]

    # Drop shadow from apricot raised tile onto dark cavity
    if sh_inner > 0:
        shi = cast_shadow_layer(s_inner, 10, 16, 18, sh_inner)
        canvas = canvas * (1.0 - shi[:, :, None] * m_cav[:, :, None])

    # 4. Sculpted warm apricot inner tile (smooth C2 ceramic bevel + crease-free radial dome)
    m_inner = mask_alpha(s_inner)
    h_raw = bevel_profile(s_inner, 58.0)
    # Gentle Gaussian smooth removes rrect medial-axis diagonal creases completely
    h_inner = np.array(Image.fromarray(np.clip(h_raw * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), dtype=np.float32) / 255.0
    if strength_mode != "flat":
        ix_l = (DX - 100) / 232.0
        iy_l = (DY - shift_y - 92) / 218.0
        rad2 = ix_l * ix_l + iy_l * iy_l
        dome = np.clip(1.0 - rad2 * 0.45, 0.0, 1.0)
        h_inner = h_inner + 0.42 * dome
    inner_rgb = np.broadcast_to(APRICOT, (W, W, 3)).copy()
    if grad_tilt > 0:
        g = (-(DX - 100 + DY - shift_y - 92) / 460.0)
        inner_rgb = np.clip(inner_rgb * (1.0 + g[:, :, None] * grad_tilt * 0.8), 0, 255)
    inner_lit = shade_from_height(inner_rgb, h_inner, light_dir=(-0.45, -0.72, 0.52), bump=bump_inner, spec_pow=22, spec_str=spec_inner, ambient=0.88, diffuse=0.26)
    canvas = canvas * (1.0 - m_inner[:, :, None]) + inner_lit * m_inner[:, :, None]

    # 5. Physical tactile bottom micro-buttons
    for s_btn, col in [(s_b1, APRICOT), (s_b2, DEEP_INK), (s_b3, CREAM)]:
        if sh_btn > 0:
            sb = cast_shadow_layer(s_btn, 4, 8, 8, sh_btn)
            canvas = canvas * (1.0 - sb[:, :, None])
        mb = mask_alpha(s_btn)
        hb = bevel_profile(s_btn, 18.0)
        brgb = np.broadcast_to(col, (W, W, 3)).copy()
        blit = shade_from_height(brgb, hb, bump=bump_btn, spec_pow=28, spec_str=spec_inner * 0.45, ambient=0.88, diffuse=0.28)
        canvas = canvas * (1.0 - mb[:, :, None]) + blit * mb[:, :, None]

    # Downsample 2048 -> 1024
    rgba = np.dstack([np.clip(canvas, 0, 255).astype(np.uint8), (mask_alpha(s_body) * 255).astype(np.uint8)])
    img = Image.fromarray(rgba, mode="RGBA").resize((SIZE, SIZE), Image.LANCZOS)

    # Apply the exact sweet-spot tactile matte grain (strength=5.4, zero blotches!)
    rng = np.random.default_rng(303)
    arr = np.array(img, dtype=np.float32)
    fine = rng.normal(0.0, 5.2, (SIZE, SIZE, 1))
    med = rng.normal(0.0, 1.8, (SIZE // 2, SIZE // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize((SIZE, SIZE), Image.BILINEAR)
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    out = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    return out

modes = [
    ("flat",     "Original Flat (04)"),
    ("subtle",   "3D Subtle"),
    ("sculpted", "3D Sculpted"),
    ("deep",     "3D Deep Hardware"),
]

rendered = []
for key, label in modes:
    im = render_variant(key)
    p = os.path.join(OUT_DIR, f"dark_04_{key}_1024.png")
    im.save(p)
    rendered.append((im, label, p))
    print("SAVED:", p)

# 2x2 comparison sheet + small Dock readability row under each
COLS, ROWS = 2, 2
TILE = 420
PAD_X, PAD_Y = 48, 44
LABEL_H = 50
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (26, 27, 30, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 24)
except Exception:
    font = ImageFont.load_default()

for idx, (im, label, _) in enumerate(rendered):
    tile = im.resize((TILE, TILE), Image.LANCZOS)
    col = idx % COLS
    row = idx // COLS
    tx = PAD_X + col * (TILE + PAD_X)
    ty = PAD_Y + row * (TILE + LABEL_H + PAD_Y)

    sm = tile.split()[3].filter(ImageFilter.GaussianBlur(14))
    sh = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 115))
    sheet.paste(sh, (tx, ty + 10), sm)
    sheet.paste(tile, (tx, ty), tile)

    tw = sd.textbbox((0, 0), label, font=font)[2]
    sd.text((tx + (TILE - tw) // 2, ty + TILE + 12), label, fill=(228, 226, 222, 255), font=font)

comp_path = os.path.join(OUT_DIR, "dark_04_3d_compare.png")
sheet.convert("RGB").save(comp_path)
print("COMPARE:", comp_path)
