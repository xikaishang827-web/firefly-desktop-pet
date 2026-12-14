"""Build the tray / application icon from the user-provided Q-style sticker."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def radial_gradient(size: int, inner, outer) -> Image.Image:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pixels = image.load()
    for y in range(size):
        for x in range(size):
            dx = (x - size / 2) / (size / 2)
            dy = (y - size / 2) / (size / 2)
            distance = min(1.0, math.sqrt(dx * dx + dy * dy))
            pixels[x, y] = tuple(int(inner[i] * (1 - distance) + outer[i] * distance) for i in range(4))
    return image


def main() -> None:
    size = 1024
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)

    halo = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse((92, 92, 932, 932), fill=(116, 232, 197, 100))
    halo = halo.filter(ImageFilter.GaussianBlur(72))
    icon.alpha_composite(halo)

    disc = radial_gradient(size, (52, 126, 112, 255), (7, 32, 34, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((162, 162, 862, 862), fill=255)
    icon.paste(disc, (0, 0), mask)
    draw.ellipse((160, 160, 864, 864), outline=(170, 238, 214, 240), width=16)
    draw.ellipse((188, 188, 836, 836), outline=(255, 244, 196, 100), width=5)

    sticker = Image.open(ASSETS / "pet_idle.png").convert("RGBA")
    sticker = sticker.resize((690, 690), Image.Resampling.LANCZOS)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.alpha_composite(sticker, (167, 176))
    clip = Image.new("L", (size, size), 0)
    ImageDraw.Draw(clip).ellipse((198, 198, 826, 826), fill=255)
    icon.paste(layer, (0, 0), clip)

    icon.save(ASSETS / "firefly_icon_512.png")
    icon.save(ASSETS / "firefly.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    print("saved firefly.ico and firefly_icon_512.png")


if __name__ == "__main__":
    main()
