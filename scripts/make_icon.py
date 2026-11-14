"""Generate the Ostade app icon (navy rounded square, gold scales of justice).

Matches the in-app logo: primary-800 background with an accent-400 scale glyph.
Run from the project root:  python scripts/make_icon.py
"""
import os
from PIL import Image, ImageDraw

NAVY = (34, 51, 79, 255)      # primary-800
GOLD = (223, 178, 56, 255)    # accent-400
MASTER = 1024
SS = 2                        # supersampling factor

SIZES = [16, 24, 32, 48, 64, 128, 256]

TARGETS = [
    "electron/icon.ico",
    "backend/icon.ico",
    "installer/icon.ico",
    "frontend/public/favicon.ico",
    "frontend/out/favicon.ico",
    "frontend-out/favicon.ico",
]

# electron-builder uses this for macOS (.icns) and Linux icons.
PNG_TARGETS = [
    "electron/icon.png",
]


def draw_scales(d, s):
    """Draw the gold scales glyph. `s` scales 1024-space coordinates."""
    def pt(x, y):
        return (int(x * s), int(y * s))

    stroke = int(34 * s)

    # Stem
    d.rounded_rectangle(
        [*pt(495, 300), *pt(529, 762)], radius=int(17 * s), fill=GOLD
    )
    # Base
    d.rounded_rectangle(
        [*pt(384, 738), *pt(640, 772)], radius=int(17 * s), fill=GOLD
    )
    # Beam
    d.rounded_rectangle(
        [*pt(230, 312), *pt(794, 346)], radius=int(17 * s), fill=GOLD
    )
    # Top knob
    d.ellipse([*pt(494, 274), *pt(530, 310)], fill=GOLD)

    for cx in (247, 777):
        inner = cx - 102
        outer = cx + 102
        # Hanger lines from the beam to the pan rim
        d.line([pt(cx, 330), pt(inner, 600)], fill=GOLD, width=stroke)
        d.line([pt(cx, 330), pt(outer, 600)], fill=GOLD, width=stroke)
        # Pan rim
        d.line([pt(inner, 600), pt(outer, 600)], fill=GOLD, width=stroke)
        # Pan bowl (lower half of an ellipse)
        d.arc(
            [*pt(inner, 480), *pt(outer, 720)],
            start=0,
            end=180,
            fill=GOLD,
            width=stroke,
        )


def build_master():
    size = MASTER * SS
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    inset = int(26 * SS)
    radius = int(size * 0.225)
    d.rounded_rectangle(
        [inset, inset, size - inset, size - inset], radius=radius, fill=NAVY
    )
    draw_scales(d, SS)
    return img.resize((MASTER, MASTER), Image.LANCZOS)


def main():
    master = build_master()
    ico_image = master.resize((256, 256), Image.LANCZOS)

    for target in TARGETS:
        directory = os.path.dirname(target)
        if directory:
            os.makedirs(directory, exist_ok=True)
        ico_image.save(target, format="ICO", sizes=[(s, s) for s in SIZES])
        print(f"wrote {target}")

    for target in PNG_TARGETS:
        directory = os.path.dirname(target)
        if directory:
            os.makedirs(directory, exist_ok=True)
        master.resize((512, 512), Image.LANCZOS).save(target, format="PNG")
        print(f"wrote {target}")

    preview = "scripts/ostade-icon-512.png"
    master.resize((512, 512), Image.LANCZOS).save(preview)
    print(f"wrote {preview}")


if __name__ == "__main__":
    main()
