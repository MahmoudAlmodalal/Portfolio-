"""Produce narrow-screen renditions without modifying the original captures."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "images" / "live"


def main():
    for name in ("2wash", "edutracker", "clientmore", "andalusia-cms", "souqi-market", "bookflow", "docu-sort"):
        with Image.open(ROOT / f"{name}.webp") as source:
            height = round(source.height * 480 / source.width)
            thumbnail = source.convert("RGB").resize((480, height), Image.Resampling.LANCZOS)
            thumbnail.save(ROOT / f"{name}-480.webp", quality=83, method=6)


if __name__ == "__main__":
    main()
