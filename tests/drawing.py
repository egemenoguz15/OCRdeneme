"""Draws made-up receipts. Run it to recreate samples/receipt.jpg."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MARKET = ["ÖRNEK MARKET", "Deneme Mah. Test Sok. No: 1", "", "14.03.2026           15:42", "",
          "EKMEK      %1        15,00", "PEYNİR     %1       185,00", "DETERJAN   %20      240,00",
          "", "TOPLAM           440,00 TL", "", "Bu fiş gerçek değildir."]
TAXI = ["ÖRNEK TAKSİ", "", "02.01.2026", "Mesafe 12 km", "", "", "", "TUTAR 310,00 TL",
        "KDV %20", "", "", ""]


def font() -> ImageFont.ImageFont:
    for name in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(name, 28)
        except OSError:
            continue
    return ImageFont.load_default(28)  # Lacks some Turkish letters.


def draw(*receipts: list[str]) -> Image.Image:
    picture = Image.new("RGB", (620 * len(receipts), 860), "#6b5648")
    pen = ImageDraw.Draw(picture)
    for number, lines in enumerate(receipts):
        left = 60 + 620 * number
        pen.rectangle((left, 50, left + 500, 810), fill="#fbfaf5")
        for row, line in enumerate(lines):
            pen.text((left + 34, 90 + row * 56), line, fill="#222", font=font())
    return picture


if __name__ == "__main__":
    draw(MARKET).save(Path(__file__).parent.parent / "samples" / "receipt.jpg", quality=90)
