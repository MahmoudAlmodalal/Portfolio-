"""Render the portfolio's social link card from its existing portrait.

Requires Pillow and DejaVu / Liberation fonts. The resulting JPEG is committed
so link crawlers never need to execute a script or download a web font.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path("/usr/share/fonts/truetype")
cream, ink, accent, border = "#F9F7F0", "#2B1D14", "#9F3600", "#D7C8B8"
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)

art = Image.new("RGB", (1200, 630), cream)
draw = ImageDraw.Draw(art)
draw.rectangle((27, 27, 1172, 602), outline=border, width=2)
draw.rounded_rectangle((803, 55, 1139, 575), 10, fill="#EFE8DC", outline=border, width=2)
draw.line((68, 100, 110, 100), fill=accent, width=3)
sans = "dejavu/DejaVuSans-Bold.ttf"
serif = "liberation2/LiberationSerif-Italic.ttf"
mono = "dejavu/DejaVuSansMono.ttf"
draw.text((127, 87), "PRODUCT ENGINEERING", font=font(mono, 22), fill=accent)
headline = font(sans, 67)
italic = font(serif, 91)
draw.text((68, 164), "Software for", font=headline, fill=ink)
draw.text((68, 251), "busy teams.", font=italic, fill=accent)
draw.line((70, 385, 750, 385), fill=border, width=2)
draw.text((70, 414), "Mahmoud Almodalal", font=font(sans, 34), fill=ink)
draw.text((70, 473), "Booking websites · Business tools · Automation", font=font("dejavu/DejaVuSans.ttf", 24), fill="#5F5148")
draw.text((70, 542), "MAHMOUD-ALMOUDALAL.ME", font=font(mono, 18), fill="#5F5148")
with Image.open(ROOT / "images/mahmoud-headshot.jpg") as photo:
    portrait = ImageOps.fit(photo.convert("RGB"), (306, 449), centering=(0.5, 0.32))
    art.paste(portrait, (818, 70))
draw.text((821, 539), "MAHMOUD ALMODALAL", font=font(mono, 17), fill=ink)
draw.text((1090, 539), "01", font=font(mono, 17), fill=accent)
art.save(ROOT / "images/portfolio-share.jpg", quality=85, optimize=True, progressive=False)
