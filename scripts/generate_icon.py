from PIL import Image, ImageDraw
import os

def create_icon(path):
    dir = os.path.dirname(path)
    if dir and not os.path.exists(dir):
        os.makedirs(dir)

    sizes = [256, 128, 64, 48, 32, 16]
    s = 256
    img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    r = s // 6

    # Gradient background (indigo -> purple)
    bands = s * 2
    for i in range(bands):
        t = i / bands
        red = int(99 * (1 - t) + 168 * t)
        grn = int(102 * (1 - t) + 85 * t)
        blu = int(241 * (1 - t) + 247 * t)
        y0 = int(i * s / bands)
        y1 = int((i + 1) * s / bands)
        draw.rounded_rectangle(
            [(0, y0), (s - 1, y1)], radius=r,
            fill=(red, grn, blu, 255)
        )

    # White CX mark
    sw = max(2, s // 14)
    # "C" arc on the left half, opening right
    draw.arc(
        [s * 0.1, s * 0.15, s * 0.6, s * 0.85],
        start=90, end=270,
        fill=(255, 255, 255, 255),
        width=sw
    )
    # "X" cross strokes on the right
    x_l = s * 0.52
    x_r = s * 0.88
    y_t = s * 0.22
    y_b = s * 0.78
    draw.line([(x_l, y_t), (x_r, y_b)], fill=(255, 255, 255, 255), width=sw)
    draw.line([(x_r, y_t), (x_l, y_b)], fill=(255, 255, 255, 255), width=sw)
    # Arrow flourish on upper-right arm of X
    ax, ay = x_r - s * 0.02, y_t + s * 0.08
    bx, by = x_r - s * 0.05, y_t + s * 0.04
    draw.line([(ax, ay), (x_r, y_t)], fill=(255, 255, 255, 255), width=sw - 1)
    draw.line([(bx, by), (x_r, y_t)], fill=(255, 255, 255, 255), width=sw - 1)

    # Save as ICO — Pillow auto-resizes to requested sizes
    img.save(path, format='ICO', sizes=[(sz, sz) for sz in sizes])
    print(f"  Saved: {path}  sizes={[f'{sz}x{sz}' for sz in sizes]}")

if __name__ == '__main__':
    base = r'C:\Users\User\Desktop\convertx-arabic'
    print("Generating icons...")
    create_icon(os.path.join(base, 'frontend', 'public', 'favicon.ico'))
    create_icon(os.path.join(base, 'desktop', 'electron', 'icon.ico'))
    create_icon(os.path.join(base, 'installer', 'icon.ico'))
    print("Done!")
