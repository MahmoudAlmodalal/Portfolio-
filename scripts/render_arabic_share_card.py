"""Render the Arabic link-preview art using Pillow with libraqm and Noto Sans Arabic."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path("/usr/share/fonts/truetype")
PAPER, INK, BRICK, LINE, QUIET = "#F9F7F0", "#2B1D14", "#9F3600", "#D7C8B8", "#5F5148"


def arabic(size, weight="Regular"):
    return ImageFont.truetype(str(FONTS / f"noto/NotoSansArabic-{weight}.ttf"), size,
                              layout_engine=ImageFont.Layout.RAQM)


def main():
    art = Image.new("RGB", (1200, 630), PAPER)
    draw = ImageDraw.Draw(art)
    draw.rectangle((27, 27, 1172, 602), outline=LINE, width=2)
    draw.rounded_rectangle((62, 59, 396, 571), 12, fill="#EFE8DC", outline=LINE, width=2)
    with Image.open(ROOT / "images/mahmoud-headshot.jpg") as source:
        portrait = ImageOps.fit(source.convert("RGB"), (302, 402), centering=(.5, .3))
    mask = Image.new("L", portrait.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 301, 401), 100, fill=255)
    art.paste(portrait, (78, 78), mask)
    draw.line((88, 509, 369, 509), fill=LINE, width=2)
    draw.line((1085, 76, 1132, 76), fill=BRICK, width=3)

    def line(label, at_y, face, color, left=426, right=1130):
        area = draw.textbbox((right, at_y), label, font=face, anchor="rt", direction="rtl", language="ar")
        assert area[0] >= left and area[2] <= 1134, (label, area)
        draw.text((right, at_y), label, font=face, anchor="rt", direction="rtl", language="ar", fill=color)

    line("تطوير مواقع وأدوات للفرق", 95, arabic(32, "Bold"), BRICK)
    line("خلّي الشغل اليومي", 180, arabic(70, "Bold"), INK)
    line("أسهل.", 292, arabic(76, "Bold"), BRICK)
    draw.line((433, 405, 1130, 405), fill=LINE, width=2)
    line("محمود المدلل", 439, arabic(42, "Bold"), INK)
    line("مواقع الحجز، أدوات الفرق، أتمتة المهام", 524, arabic(27), QUIET)
    mono = ImageFont.truetype(str(FONTS / "dejavu/DejaVuSansMono.ttf"), 16)
    draw.text((229, 544), "MAHMOUD-ALMOUDALAL.ME", anchor="mm", font=mono, fill=QUIET)
    art.save(ROOT / "images/portfolio-share-ar.jpg", quality=86, optimize=True, progressive=False)


if __name__ == "__main__":
    main()
