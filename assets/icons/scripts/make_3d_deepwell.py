import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dark_3d_deepwell")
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
    return ((nx ** power + ny ** power) ** (1.0 / power) - 1.0) * r

def mask_alpha(sdf):
    return np.clip(0.5 - sdf * 0.5, 0.0, 1.0)

def bevel_smooth(sdf, width, blur=6, invert=False):
    t = np.clip(-sdf / max(width, 1e-4), 0.0, 1.0)
    h = np.sqrt(np.maximum(0.0, 2.0 * t - t * t))
    if invert:
        h = 1.0 - h
    return np.array(Image.fromarray(np.clip(h * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0

def shade_from_height(rgb, h, light_dir=(-0.48, -0.70, 0.53), bump=1.0, spec_pow=36.0, spec_str=0.0, ambient=0.88, diffuse=0.22):
    gy, gx = np.gradient(h * bump)
    nx, ny, nz = -gx, -gy, np.ones_like(gx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    lx, ly, lz = light_dir
    ll = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    lit = ambient + diffuse * ndotl - np.clip(-(nx * lx + ny * ly), 0.0, 1.0) * (diffuse * 0.42)
    out = rgb * lit[:, :, None]
    if spec_str > 0.0:
        hx, hy, hz = lx, ly, lz + 1.0
        hl = np.sqrt(hx * hx + hy * hy + hz * hz)
        spec = (np.clip((nx * hx + ny * hy + nz * hz) / hl, 0.0, 1.0) ** spec_pow) * spec_str
        out = out + spec[:, :, None] * 255.0
    return np.clip(out, 0, 255)

def cast_shadow_outer(sdf, dx_sh, dy_sh, blur_px, strength):
    m = Image.fromarray((mask_alpha(sdf) * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur_px))
    arr = np.array(m, dtype=np.float32) / 255.0
    shifted = np.zeros_like(arr)
    sy, sx = int(dy_sh), int(dx_sh)
    y0, y1 = max(0, sy), min(W, W + sy)
    x0, x1 = max(0, sx), min(W, W + sx)
    shifted[y0:y1, x0:x1] = arr[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
    return np.clip(shifted * strength, 0.0, 1.0)

def inner_well_shadow(sdf_fn, ox, oy, hx, hy, rad, sh_dx, sh_dy, blur_px, ao_width, ao_strength, dir_strength, rim_catch=0.0):
    """True recessed inner cavity shadow: directional top-left overhang shadow + circumferential AO + subtle lower-right catchlight."""
    sdf = sdf_fn(DX - ox, DY - oy, hx, hy, rad)
    inside = mask_alpha(sdf)
    # Outside mask shifted down-right projects the upper-left wall shadow INTO the recessed box!
    wall_outside = 1.0 - mask_alpha(sdf_fn(DX - ox - sh_dx, DY - oy - sh_dy, hx, hy, rad))
    wall_blur = np.array(Image.fromarray((np.clip(wall_outside, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur_px)), dtype=np.float32) / 255.0
    # Circumferential deep ambient occlusion near walls
    ao = np.exp(-np.clip(-sdf, 0.0, ao_width * 4.0) / max(ao_width, 1.0)) * ao_strength
    shade = np.clip(wall_blur * dir_strength + ao, 0.0, 0.88) * inside

    # Optional subtle bright catchlight kissing the lower-right inner edge where light hits the far floor rim
    catch = np.zeros_like(shade)
    if rim_catch > 0:
        far_out = 1.0 - mask_alpha(sdf_fn(DX - ox + sh_dx * 0.45, DY - oy + sh_dy * 0.45, hx, hy, rad))
        far_blur = np.array(Image.fromarray((np.clip(far_out, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(4, blur_px * 0.35))), dtype=np.float32) / 255.0
        catch = np.clip(far_blur * rim_catch, 0.0, 0.45) * inside * (1.0 - np.clip(wall_blur * 1.4, 0, 1))
    return shade, catch, inside

def render_variant(mode):
    if mode == "flat":
        # Non-3D original surface (zero rounded bevels, pure flat planes) WITH crisp stepped deeper inner wells!
        is_flat = True
        bump_body = bump_bezel = bump_cav = bump_inner = bump_btn = 0.0
        sh_bezel = sh_btn = spec_inner = spec_body = grad_tilt = 0.0
        # Crisp flat stepped recess shadows inside the dark box and apricot box
        cav_sh = (22, 26, 22, 46, 0.34, 0.56, 0.00)     # (dx, dy, blur, ao_w, ao_s, dir_s, catch)
        in_sh  = (26, 30, 24, 52, 0.24, 0.48, 0.00)
        well_darken_cav = 0.88
        well_darken_in  = 0.90
        # Subtle crisp inner wall bevel step visible inside top-left of flat boxes
        flat_lip_cav = 0.22
        flat_lip_in  = 0.20
    elif mode == "subtle":
        is_flat = False
        bump_body, bump_bezel, bump_cav, bump_inner, bump_btn = 16.0, 22.0, 28.0, 30.0, 14.0
        sh_bezel, sh_btn = 0.28, 0.24
        spec_inner, spec_body, grad_tilt = 0.0, 0.04, 0.05
        cav_sh = (24, 30, 26, 52, 0.38, 0.62, 0.06)
        in_sh  = (28, 34, 28, 56, 0.28, 0.52, 0.08)
        well_darken_cav = 0.84
        well_darken_in  = 0.88
        flat_lip_cav = flat_lip_in = 0.0
    elif mode == "sculpted":
        is_flat = False
        bump_body, bump_bezel, bump_cav, bump_inner, bump_btn = 32.0, 40.0, 44.0, 44.0, 24.0
        sh_bezel, sh_btn = 0.42, 0.34
        spec_inner, spec_body, grad_tilt = 0.0, 0.07, 0.09
        cav_sh = (30, 38, 32, 62, 0.46, 0.72, 0.10)
        in_sh  = (34, 42, 34, 68, 0.34, 0.60, 0.12)
        well_darken_cav = 0.78
        well_darken_in  = 0.84
        flat_lip_cav = flat_lip_in = 0.0
    else:  # "deep"
        is_flat = False
        bump_body, bump_bezel, bump_cav, bump_inner, bump_btn = 50.0, 58.0, 60.0, 60.0, 32.0
        sh_bezel, sh_btn = 0.56, 0.44
        spec_inner, spec_body, grad_tilt = 0.0, 0.10, 0.13
        cav_sh = (38, 48, 38, 76, 0.54, 0.82, 0.14)
        in_sh  = (42, 52, 40, 82, 0.42, 0.70, 0.16)
        well_darken_cav = 0.72
        well_darken_in  = 0.79
        flat_lip_cav = flat_lip_in = 0.0

    shift_y = -58.0
    s_body  = squircle_sdf(DX, DY, 832.0, power=4.68)
    s_bezel = rrect_sdf(DX + 44, DY - shift_y + 42, 510, 488, 156)
    s_cav   = rrect_sdf(DX - 34, DY - shift_y - 26, 380, 358, 116)
    s_inner = rrect_sdf(DX - 100, DY - shift_y - 92, 232, 218, 78)

    by = 544.0
    s_b1 = np.sqrt((DX + 180) ** 2 + (DY - by) ** 2) - 30.0
    s_b2 = np.sqrt((DX + 80)  ** 2 + (DY - by) ** 2) - 30.0
    s_b3 = rrect_sdf(DX - 95, DY - by, 103, 28, 28)

    # 1. Outer slate body
    base_rgb = np.broadcast_to(SLATE, (W, W, 3)).copy()
    if is_flat:
        canvas = base_rgb
    else:
        if grad_tilt > 0:
            g = -(DX + DY) / (W * 0.9)
            base_rgb = np.clip(base_rgb * (1.0 + g[:, :, None] * grad_tilt), 0, 255)
        h_body = bevel_smooth(s_body, 66.0, blur=8)
        canvas = shade_from_height(base_rgb, h_body, bump=bump_body, spec_pow=48, spec_str=spec_body, ambient=0.86, diffuse=0.26)

    # Outer bezel cast shadow (3D modes only; flat keeps outer silhouette clean)
    if sh_bezel > 0:
        sh1 = cast_shadow_outer(s_bezel, 14, 24, 26, sh_bezel * 0.72)
        sh2 = cast_shadow_outer(s_bezel, 4, 8, 9, sh_bezel * 0.55)
        canvas = canvas * (1.0 - np.clip(sh1 + sh2, 0.0, 0.72)[:, :, None] * 0.85)

    # 2. Cream bezel
    m_bezel = mask_alpha(s_bezel)
    bezel_rgb = np.broadcast_to(CREAM, (W, W, 3)).copy()
    if is_flat:
        bezel_lit = bezel_rgb
    else:
        if grad_tilt > 0:
            g = -(DX + DY) / (W * 1.1)
            bezel_rgb = np.clip(bezel_rgb * (1.0 + g[:, :, None] * grad_tilt * 0.55), 0, 255)
        h_bezel = bevel_smooth(s_bezel, 40.0, blur=6)
        bezel_lit = shade_from_height(bezel_rgb, h_bezel, bump=bump_bezel, spec_pow=44, spec_str=spec_body * 0.65, ambient=0.90, diffuse=0.22)
    canvas = canvas * (1.0 - m_bezel[:, :, None]) + bezel_lit * m_bezel[:, :, None]

    # 3. Deep recessed DARK screen cavity (1st step deeper)
    m_cav = mask_alpha(s_cav)
    cav_rgb = np.broadcast_to(DEEP_INK * well_darken_cav, (W, W, 3)).copy()
    if is_flat:
        cav_lit = cav_rgb
    else:
        # Concave recessed edge carved INWARD
        h_cav = -bevel_smooth(s_cav, 42.0, blur=7)
        cav_lit = shade_from_height(cav_rgb, h_cav, bump=bump_cav, ambient=0.96, diffuse=0.26)

    # Cast deep overhang shadow from cream bezel down into dark cavity
    sh_c, catch_c, _ = inner_well_shadow(rrect_sdf, 34, shift_y + 26, 380, 358, 116, *cav_sh)
    cav_lit = cav_lit * (1.0 - sh_c[:, :, None])
    if flat_lip_cav > 0:
        # Crisp flat architectural step line (looks recessed even with zero 3D shading!)
        step_out = 1.0 - mask_alpha(rrect_sdf(DX - 34 - 18, DY - shift_y - 26 - 20, 380, 358, 116))
        step_band = np.clip(step_out, 0, 1) * m_cav
        cav_lit = cav_lit * (1.0 - step_band[:, :, None] * flat_lip_cav)
    cav_lit = np.clip(cav_lit + catch_c[:, :, None] * np.array([150, 146, 140], dtype=np.float32), 0, 255)
    canvas = canvas * (1.0 - m_cav[:, :, None]) + cav_lit * m_cav[:, :, None]

    # 4. EVEN DEEPER recessed APRICOT floor (2nd step deeper - carved inward, NO bulge!)
    m_inner = mask_alpha(s_inner)
    # Slight warm depth gradient: deeper/richer near upper-left overhang, softly lit toward lower-right floor
    in_rgb = np.broadcast_to(APRICOT * well_darken_in, (W, W, 3)).copy()
    floor_g = ((DX - 100) + (DY - shift_y - 92)) / 520.0
    in_rgb = np.clip(in_rgb * (1.0 + floor_g[:, :, None] * 0.14), 0, 255)

    if is_flat:
        in_lit = in_rgb
    else:
        # Negative heightfield = carved DOWN inside the dark frame (NOT convex pillow!)
        h_in = -bevel_smooth(s_inner, 40.0, blur=7)
        in_lit = shade_from_height(in_rgb, h_in, bump=bump_inner, ambient=0.96, diffuse=0.22)

    # Strong recessed wall shadow cast by dark cavity lip down onto the apricot floor
    sh_i, catch_i, _ = inner_well_shadow(rrect_sdf, 100, shift_y + 92, 232, 218, 78, *in_sh)
    # Tinted deep burnt-umber shadow so apricot stays rich & warm instead of muddy grey!
    shadow_tint = np.array([32, 16, 14], dtype=np.float32)
    in_lit = in_lit * (1.0 - sh_i[:, :, None]) + shadow_tint * (sh_i[:, :, None] * 0.42)
    if flat_lip_in > 0:
        step_in_out = 1.0 - mask_alpha(rrect_sdf(DX - 100 - 18, DY - shift_y - 92 - 20, 232, 218, 78))
        step_in_band = np.clip(step_in_out, 0, 1) * m_inner
        in_lit = in_lit * (1.0 - step_in_band[:, :, None] * flat_lip_in)
    # Subtle warm light catching the bottom-right floor lip inside the deep apricot well
    in_lit = np.clip(in_lit + catch_i[:, :, None] * np.array([255, 198, 152], dtype=np.float32), 0, 255)

    # Slight soft inner bounce inside the dark well walls around apricot hole
    if not is_flat:
        # Subtle warm bounce only right outside the inner apricot rim, muted slightly for depth
        canvas = canvas * (1.0 - m_inner[:, :, None]) + in_lit * m_inner[:, :, None]
    else:
        canvas = canvas * (1.0 - m_inner[:, :, None]) + in_lit * m_inner[:, :, None]

    # 5. Bottom micro-buttons
    for s_btn, col in [(s_b1, APRICOT), (s_b2, DEEP_INK), (s_b3, CREAM)]:
        if sh_btn > 0:
            sb = cast_shadow_outer(s_btn, 4, 8, 8, sh_btn)
            canvas = canvas * (1.0 - sb[:, :, None])
        mb = mask_alpha(s_btn)
        brgb = np.broadcast_to(col, (W, W, 3)).copy()
        if is_flat:
            blit = brgb
        else:
            hb = bevel_smooth(s_btn, 18.0, blur=4)
            blit = shade_from_height(brgb, hb, bump=bump_btn, spec_pow=28, spec_str=0.06, ambient=0.88, diffuse=0.28)
        canvas = canvas * (1.0 - mb[:, :, None]) + blit * mb[:, :, None]

    # Downsample + sweet-spot tactile matte grain (5.2)
    rgba = np.dstack([np.clip(canvas, 0, 255).astype(np.uint8), (mask_alpha(s_body) * 255).astype(np.uint8)])
    img = Image.fromarray(rgba, mode="RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    rng = np.random.default_rng(303)
    arr = np.array(img, dtype=np.float32)
    fine = rng.normal(0.0, 5.2, (SIZE, SIZE, 1))
    med = rng.normal(0.0, 1.8, (SIZE // 2, SIZE // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize((SIZE, SIZE), Image.BILINEAR)
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

modes = [
    ("flat",     "Original (04) Deeper Wells"),
    ("subtle",   "3D Subtle Deeper"),
    ("sculpted", "3D Sculpted Deeper"),
    ("deep",     "3D Deep Hardware Well"),
]

rendered = []
for key, label in modes:
    im = render_variant(key)
    p = os.path.join(OUT_DIR, f"dark_04_well_{key}_1024.png")
    im.save(p)
    rendered.append((im, label, p))
    print("SAVED:", p)

# 2x2 comparison sheet
COLS, ROWS = 2, 2
TILE = 420
PAD_X, PAD_Y = 48, 44
LABEL_H = 50
SHEET_W = COLS * TILE + (COLS + 1) * PAD_X
SHEET_H = ROWS * (TILE + LABEL_H) + (ROWS + 1) * PAD_Y
sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (26, 27, 30, 255))
sd = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 23)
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

comp_path = os.path.join(OUT_DIR, "dark_04_deepwell_compare.png")
sheet.convert("RGB").save(comp_path)
print("COMPARE:", comp_path)
