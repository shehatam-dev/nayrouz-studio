"""The year's calendar as one picture for a Facebook/Instagram post: posts/coptic-calendar-<YEAR>.jpg (1080×1350, 4:5).

    python3 scripts/make-calendar-card.py   # needs Pillow, and nayrouz-studio-shop beside this repo for the fonts

The dates and Coptic dates come from church_year.py's checked table, never typed here: CARD only picks which
days to show and the short name each gets. Once a post using the picture is up, never replace it in place
(Instagram and Facebook keep the URL); make a new file name instead.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import church_year as cy  # noqa: E402

SITE = Path(__file__).resolve().parent.parent
SHOP = SITE.parent / "nayrouz-studio-shop"
OUT = SITE / "posts" / f"coptic-calendar-{cy.YEAR}.jpg"
NAVY, TOP = (21, 26, 44), (29, 34, 56)
IVORY, GOLD, MID, DIM = (243, 238, 226), (227, 182, 92), (196, 198, 210), (167, 171, 189)
W, H = 1080, 1350

# (DAYS name, the card's short name)
CARD = [
    ("The Nativity of Christ", "The Nativity"),
    ("Theophany", "Theophany"),
    ("Jonah's Fast begins", "Jonah's Fast begins"),
    ("Great Lent begins", "Great Lent begins"),
    ("The Annunciation", "The Annunciation"),
    ("Palm Sunday", "Palm Sunday"),
    ("Pascha, the Feast of the Resurrection", "The Resurrection"),
    ("The Ascension", "The Ascension"),
    ("Pentecost", "Pentecost"),
    ("The Apostles' Fast begins", "The Apostles' Fast begins"),
    ("The Feast of the Apostles Peter and Paul", "Feast of the Apostles"),
    ("The Fast of the Virgin Mary begins", "Fast of the Virgin begins"),
    ("The Assumption of the Virgin Mary", "The Assumption"),
    ("Nayrouz, the Coptic New Year", "Nayrouz, the New Year"),
    ("The Nativity Fast begins", "The Nativity Fast begins"),
]


def font(name: str, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(SHOP / "fonts" / name), size)
    if variation:
        try:
            f.set_variation_by_name(variation)
        except (OSError, ValueError):
            pass
    return f


def main() -> None:
    days = {d.name: d for d in cy.DAYS}
    missing = [name for name, _ in CARD if name not in days]
    if missing:
        raise SystemExit(f"not in church_year.DAYS: {missing}")

    card = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(card)
    for y in range(H):
        t = min(1.0, y / (H * 0.5))
        draw.line([(0, y), (W, y)], fill=tuple(round(TOP[i] + (NAVY[i] - TOP[i]) * t) for i in range(3)))

    icon = Image.open(SHOP / "dist" / "brand" / "shop-icon.png").convert("RGB").resize((128, 128), Image.LANCZOS)
    mask = Image.new("L", (128, 128), 0)
    ImageDraw.Draw(mask).ellipse((4, 4, 124, 124), fill=255)
    card.paste(icon, ((W - 128) // 2, 56), mask)

    title = font("Cinzel-Variable.ttf", 66, "Bold")
    italic = font("CormorantGaramond-Italic-Variable.ttf", 40)
    coptic = font("CormorantGaramond-Italic-Variable.ttf", 37)
    bold, regular = font("Andika-Bold.ttf", 33), font("Andika-Regular.ttf", 33)

    draw.text((W // 2, 228), "COPTIC FEASTS", font=title, fill=IVORY, anchor="mm")
    draw.text((W // 2, 306), f"& FASTS {cy.YEAR}", font=title, fill=IVORY, anchor="mm")
    draw.line([(W // 2 - 70, 362), (W // 2 + 70, 362)], fill=GOLD, width=3)
    draw.text((W // 2, 400), "The Church's year, with its Coptic dates", font=italic, fill=GOLD, anchor="mm")

    y, row = 458, 52
    for i, (name, label) in enumerate(CARD):
        day = days[name]
        d = dt.date.fromisoformat(day.date)
        major = day.kind == cy.MAJOR
        mid = y + i * row + row // 2
        if i:
            draw.line([(90, y + i * row), (W - 90, y + i * row)], fill=(43, 48, 70), width=1)
        draw.text((90, mid), f"{d.strftime('%b')} {d.day}", font=bold, fill=GOLD if major else MID, anchor="lm")
        draw.text((250, mid), label, font=bold if major else regular, fill=GOLD if major else IVORY, anchor="lm")
        draw.text((W - 90, mid), cy.coptic_label(day), font=coptic, fill=DIM, anchor="rm")

    draw.text((W // 2, H - 48), "Every date: nayrouzstudio.com/coptic-calendar", font=italic, fill=GOLD, anchor="mm")
    OUT.parent.mkdir(exist_ok=True)
    card.save(OUT, "JPEG", quality=90, optimize=True, progressive=False)
    print("wrote", OUT.relative_to(SITE), OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
