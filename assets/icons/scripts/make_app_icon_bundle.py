#!/usr/bin/env python3
"""Generate full-bleed dark and light AppIcon.icon textures and icon.json."""
import json
import os
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SLATE = (61, 84, 98)
CREAM = (242, 232, 214)
ESPRESSO = (46, 32, 25)
DEEP_INK = (36, 33, 31)
APRICOT = (218, 114, 72)

SIZE = 1024
SS = 2
W = SIZE * SS
CX = CY = (W - 1) / 2.0

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
ICON_BUNDLE = os.path.join(REPO_ROOT, "assets", "icons", "final", "AppIcon.icon")
ASSETS_DIR = os.path.join(ICON_BUNDLE, "Assets")
RESOURCES_DIR = os.path.join(REPO_ROOT, "Resources")


def tactile_matte_grain(img_rgba, strength=5.4, seed=1):
    rng = np.random.default_rng(seed)
    arr = np.array(img_rgba, dtype=np.float32)
    h, w, _ = arr.shape
    fine = rng.normal(0.0, strength, (h, w, 1))
    med = rng.normal(0.0, strength * 0.38, (h // 2, w // 2))
    med_img = Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8), mode="L").resize(
        (w, h), Image.BILINEAR
    )
    med_arr = (np.array(med_img, dtype=np.float32) - 128.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fine + med_arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
DX, DY = xx - CX, yy - CY


def rrect_sdf(px, py, hx, hy, r):
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    return (
        np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
        + np.minimum(np.maximum(qx, qy), 0.0)
        - r
    )


def sdf_mask(sdf_arr):
    return Image.fromarray((np.clip(0.5 - sdf_arr * 0.5, 0.0, 1.0) * 255).astype(np.uint8), mode="L")


def paste_color(canvas, mask, color):
    canvas.paste(Image.new("RGBA", (W, W), (*color, 255)), (0, 0), mask)


def soft_drop(canvas, mask):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fill = Image.new("RGBA", canvas.size, (15, 12, 10, 45))
    sh.paste(fill, (0, 12), mask.filter(ImageFilter.GaussianBlur(16)))
    return Image.alpha_composite(canvas, sh)


def make_dark_fullbleed():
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
    # Crop exact pre-mask squircle bounds (96..928 in 1024-space -> 192..1856 in 2048-space)
    # so Icon Composer applies the macOS squircle with zero black bars or double padding.
    cropped = c.crop((192, 192, 1856, 1856)).resize((SIZE, SIZE), Image.LANCZOS)
    return tactile_matte_grain(cropped, strength=5.4, seed=101).convert("RGB")


def make_light_fullbleed():
    c = Image.new("RGBA", (W, W), (*CREAM, 255))
    shift_y = -68
    m_o = sdf_mask(rrect_sdf(DX + 32, DY - shift_y + 18, 500, 455, 148))
    c = soft_drop(c, m_o)
    paste_color(c, m_o, ESPRESSO)
    paste_color(c, sdf_mask(rrect_sdf(DX - 40, DY - shift_y - 36, 368, 342, 110)), SLATE)
    paste_color(c, sdf_mask(rrect_sdf(DX - 102, DY - shift_y - 96, 224, 208, 76)), APRICOT)
    d = ImageDraw.Draw(c)
    by = CY + 544
    d.ellipse([CX - 210, by - 30, CX - 150, by + 30], fill=(*APRICOT, 255))
    d.ellipse([CX - 110, by - 30, CX - 50, by + 30], fill=(*DEEP_INK, 255))
    d.rounded_rectangle([CX - 8, by - 28, CX + 198, by + 28], radius=28, fill=(*ESPRESSO, 255))
    cropped = c.crop((192, 192, 1856, 1856)).resize((SIZE, SIZE), Image.LANCZOS)
    return tactile_matte_grain(cropped, strength=5.4, seed=307).convert("RGB")


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    make_dark_fullbleed().save(os.path.join(ASSETS_DIR, "dark.png"))
    make_light_fullbleed().save(os.path.join(ASSETS_DIR, "light.png"))

    icon_json = {
        "fill": {"solid": "srgb:0.23922,0.32941,0.38431,1.00000"},
        "groups": [
            {
                "layers": [
                    {
                        "image-name": "light.png",
                        "name": "light",
                        "hidden-specializations": [
                            {"appearance": "dark", "value": True},
                            {"appearance": "tinted", "value": True},
                        ],
                    },
                    {
                        "image-name": "dark.png",
                        "name": "dark",
                        "hidden-specializations": [
                            {"appearance": "light", "value": True},
                            {"appearance": "dark", "value": False},
                            {"appearance": "tinted", "value": False},
                        ],
                    },
                ],
                "shadow": {"kind": "none", "opacity": 0},
                "translucency": {"enabled": False, "value": 0},
            }
        ],
        "supported-platforms": {"circles": [], "squares": "shared"},
    }
    with open(os.path.join(ICON_BUNDLE, "icon.json"), "w", encoding="utf-8") as fh:
        json.dump(icon_json, fh, indent=2)
        fh.write("\n")

    with tempfile.TemporaryDirectory() as tmp:
        plist_path = os.path.join(tmp, "partial.plist")
        subprocess.run(
            [
                "xcrun",
                "actool",
                ICON_BUNDLE,
                "--compile",
                tmp,
                "--output-format",
                "human-readable-text",
                "--app-icon",
                "AppIcon",
                "--include-all-app-icons",
                "--enable-on-demand-resources",
                "NO",
                "--target-device",
                "mac",
                "--minimum-deployment-target",
                "11.0",
                "--platform",
                "macosx",
                "--output-partial-info-plist",
                plist_path,
            ],
            check=True,
        )
        compiled_car = os.path.join(tmp, "Assets.car")
        dest_car = os.path.join(RESOURCES_DIR, "Assets.car")
        with open(compiled_car, "rb") as src, open(dest_car, "wb") as dst:
            dst.write(src.read())
        print("UPDATED:", dest_car)


if __name__ == "__main__":
    main()
