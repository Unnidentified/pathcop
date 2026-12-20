#!/usr/bin/env python3
"""Generate native macOS template menu bar icon derived from pathp Bauhaus geometry."""
import os
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
ARCHIVE_DIR = os.path.join(REPO_ROOT, "assets", "icons", "menubar")
RESOURCES_DIR = os.path.join(REPO_ROOT, "Resources")

# High-resolution SDF canvas (144x144 = 8x @1x, 4x @2x)
H = 144
yy, xx = np.mgrid[0:H, 0:H].astype(np.float32)


def rrect_sdf(px, py, cx, cy, hx, hy, r):
    qx = np.abs(px - cx) - (hx - r)
    qy = np.abs(py - cy) - (hy - r)
    return (
        np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
        + np.minimum(np.maximum(qx, qy), 0.0)
        - r
    )


def mask_from_sdf(sdf):
    return np.clip(0.5 - sdf * 1.5, 0.0, 1.0)


def build_glyph_rgba(size):
    # Nested Bauhaus rounded frames matching 04 Slate Minimal silhouette:
    # outer solid frame, offset middle cutout, offset inner solid square.
    outer = mask_from_sdf(rrect_sdf(xx, yy, 72.0, 72.0, 56.0, 54.0, 18.0))
    middle = mask_from_sdf(rrect_sdf(xx, yy, 79.0, 64.0, 40.0, 38.0, 12.0))
    inner = mask_from_sdf(rrect_sdf(xx, yy, 87.0, 56.0, 25.0, 23.0, 8.0))
    alpha = np.clip(outer * (1.0 - middle) + inner, 0.0, 1.0)

    arr = np.zeros((H, H, 4), dtype=np.uint8)
    arr[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGBA")
    if size != H:
        img = img.resize((size, size), Image.LANCZOS)
    return img


def tint_image(img, rgb):
    out = Image.new("RGBA", img.size, (*rgb, 255))
    out.putalpha(img.getchannel("A"))
    return out


def make_preview(img_1x, img_2x, path):
    sheet = Image.new("RGBA", (360, 140), (240, 240, 242, 255))
    draw = ImageDraw.Draw(sheet)
    # Dark menu bar strip (top) and light menu bar strip (bottom)
    draw.rectangle([0, 0, 360, 70], fill=(38, 38, 40, 255))
    draw.rectangle([0, 70, 360, 140], fill=(238, 238, 242, 255))

    white_2x = tint_image(img_2x, (255, 255, 255))
    dark_2x = tint_image(img_2x, (24, 24, 26))
    white_1x = tint_image(img_1x, (255, 255, 255))
    dark_1x = tint_image(img_1x, (24, 24, 26))

    # Actual size (1x and 2x) plus magnified inspection copy
    sheet.paste(white_1x, (28, 26), white_1x)
    sheet.paste(white_2x, (78, 17), white_2x)
    sheet.paste(white_2x.resize((54, 54), Image.NEAREST), (150, 8), white_2x.resize((54, 54), Image.NEAREST))

    sheet.paste(dark_1x, (28, 96), dark_1x)
    sheet.paste(dark_2x, (78, 87), dark_2x)
    sheet.paste(dark_2x.resize((54, 54), Image.NEAREST), (150, 78), dark_2x.resize((54, 54), Image.NEAREST))

    draw.text((226, 28), "Dark bar (1x / 2x / 3x)", fill=(215, 215, 220, 255))
    draw.text((226, 98), "Light bar (1x / 2x / 3x)", fill=(45, 45, 50, 255))
    sheet.convert("RGB").save(path)


def main():
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    os.makedirs(RESOURCES_DIR, exist_ok=True)

    glyph_source = build_glyph_rgba(512)
    glyph_2x = build_glyph_rgba(36)
    glyph_1x = build_glyph_rgba(18)

    glyph_source.save(os.path.join(ARCHIVE_DIR, "menubar_source_512.png"))
    glyph_1x.save(os.path.join(ARCHIVE_DIR, "MenuBarIcon.png"))
    glyph_2x.save(os.path.join(ARCHIVE_DIR, "MenuBarIcon@2x.png"))
    make_preview(glyph_1x, glyph_2x, os.path.join(ARCHIVE_DIR, "menubar_preview.png"))

    glyph_1x.save(os.path.join(RESOURCES_DIR, "MenuBarIcon.png"))
    glyph_2x.save(os.path.join(RESOURCES_DIR, "MenuBarIcon@2x.png"))
    print("SAVED: MenuBarIcon.png, MenuBarIcon@2x.png, and preview")


if __name__ == "__main__":
    main()
