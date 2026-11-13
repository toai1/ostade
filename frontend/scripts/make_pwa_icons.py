"""Generate the PWA icons for Ostade (navy field, gold serif monogram)."""
from PIL import Image, ImageDraw, ImageFont
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public")
NAVY = (12, 21, 36, 255)
NAVY_2 = (23, 35, 56, 255)
GOLD = (233, 200, 90, 255)
GOLD_DEEP = (201, 162, 39, 255)
FONT = r"C:\Windows\Fonts\georgiab.ttf"


def make(size, maskable=False):
    img = Image.new("RGB", (size, size), NAVY)
    draw = ImageDraw.Draw(img)

    # A subtle vertical gradient gives the icon some depth without a photo.
    for y in range(size):
        t = y / max(size - 1, 1)
        color = tuple(int(NAVY[i] + (NAVY_2[i] - NAVY[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)

    ring = size * (0.36 if maskable else 0.40)
    cx = cy = size / 2
    width = max(2, int(size * 0.012))
    draw.ellipse(
        [cx - ring, cy - ring, cx + ring, cy + ring],
        outline=GOLD_DEEP,
        width=width,
    )

    # Thin gold bar under the monogram.
    bar_w = size * 0.30
    bar_y = cy + ring * 0.58
    bar_h = max(2, int(size * 0.018))
    draw.rounded_rectangle(
        [cx - bar_w / 2, bar_y, cx + bar_w / 2, bar_y + bar_h],
        radius=bar_h / 2,
        fill=GOLD_DEEP,
    )

    font_size = int(size * (0.44 if maskable else 0.46))
    font = ImageFont.truetype(FONT, font_size)
    text = "O"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(
        (cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1] - size * 0.03),
        text,
        font=font,
        fill=GOLD,
    )

    name = f"icon-{size}{'-maskable' if maskable else ''}.png"
    img.save(os.path.join(OUT, name), "PNG", optimize=True)
    print("wrote", name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make(192)
    make(512)
    make(192, maskable=True)
    make(512, maskable=True)
