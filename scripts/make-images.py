"""The hub page's pictures, made from the sibling repos' own files so they stay the studio's real photos and mark.

    python3 scripts/make-images.py      # system python3 (needs Pillow); writes assets/img/

- assets/img/shop/<slug>.jpg: each featured listing's lead photo from nayrouz-studio-shop/photos (Printify
  mockup crops, the same pictures Etsy shows first), squared and cut to 640 px. Change the featured six in
  FEATURED here and in index.html together.
- assets/img/favicon.png: the app's favicon (the gold cross, thickened for small sizes), at 48 px.
- assets/img/og.png (1200x630): the card WhatsApp, Messages, Facebook and Instagram show for a shared link.
  The shop's Etsy icon (the gold-outlined cross on the navy), the name in Cinzel, the line under it in
  Cormorant italic: the same marks and faces as the Etsy banner and the app.

The icons (apple-touch-icon, icon-192, icon-512) and cross.svg are copied as they are from
coptic-transliterator-app/public, which makes them (its scripts/make-icons.py); re-copy after it changes them.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SITE = Path(__file__).resolve().parent.parent
DEV = SITE.parent
SHOP = DEV / "nayrouz-studio-shop"
APP = DEV / "coptic-transliterator-app"
OUT = SITE / "assets" / "img"

NAVY = (21, 26, 44)  # #151a2c, the app's and the captions screen's background
IVORY = (243, 238, 226)  # #f3eee2
GOLD = (227, 182, 92)  # #e3b65c

# slug -> photo under nayrouz-studio-shop/photos (or, for a printable, its built listing image under the shop's dist/)
FEATURED = {
    "coptic-cross-tee": "coptic-cross-tee-worn-back.jpg",
    "kiahk-tasbeha-hoodie": "kiahk-hoodie-worn.jpg",
    "coptic-name-ornament": "keepsakes/name-ornament/01-hanging.jpg",
    "god-is-with-us": "god-is-with-us-hoodie-closeup.jpg",
    "rabbena-mawgood": "rabbena-mawgood-hoodie-worn.jpg",
    "church-of-the-martyrs": "church-of-the-martyrs-crew-worn.jpg",
    "sunday-school-servant": "servant-closeup.jpg",
    "nativity-fast-countdown": "dist/listing/Nativity-Fast-43-Days/01-hero.png",
}
TILE = 640


# Photos with a thin edge of the mockup's white backdrop down one side: (left, top, right, bottom) px trimmed first.
TRIM = {"church-of-the-martyrs": (0, 0, 16, 0)}


def square(img: Image.Image) -> Image.Image:
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    return img.crop((left, top, left + side, top + side))


def shop_tiles() -> None:
    (OUT / "shop").mkdir(parents=True, exist_ok=True)
    for slug, name in FEATURED.items():
        img = Image.open(SHOP / name if name.startswith("dist/") else SHOP / "photos" / name).convert("RGB")
        left, top, right, bottom = TRIM.get(slug, (0, 0, 0, 0))
        img = img.crop((left, top, img.width - right, img.height - bottom))
        img = square(img).resize((TILE, TILE), Image.LANCZOS)
        img.save(OUT / "shop" / f"{slug}.jpg", quality=82, optimize=True, progressive=True)


def favicon() -> None:
    Image.open(APP / "assets" / "images" / "favicon.png").convert("RGBA").resize((48, 48), Image.LANCZOS).save(
        OUT / "favicon.png", optimize=True
    )


def og_card() -> None:
    w, h = 1200, 630
    card = Image.new("RGB", (w, h), NAVY)
    # The screen's soft light from the top: #1d2238 at the top fading to the navy.
    top = (29, 34, 56)
    draw = ImageDraw.Draw(card)
    for y in range(h):
        t = min(1.0, y / (h * 0.6))
        draw.line([(0, y), (w, y)], fill=tuple(round(top[i] + (NAVY[i] - top[i]) * t) for i in range(3)))

    icon = Image.open(SHOP / "dist" / "brand" / "shop-icon.png").convert("RGB")
    # The icon is the cross on a navy square; cut it to a circle so its own square edge never shows.
    size = 300
    icon = icon.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((6, 6, size - 6, size - 6), fill=255)
    card.paste(icon, (120, (h - size) // 2), mask)

    cinzel = ImageFont.truetype(str(SHOP / "fonts" / "Cinzel-Variable.ttf"), 76)
    try:
        cinzel.set_variation_by_name("Bold")
    except (OSError, ValueError):
        pass
    italic = ImageFont.truetype(str(SHOP / "fonts" / "CormorantGaramond-Italic-Variable.ttf"), 44)
    x = 490
    draw.text((x, 205), "NAYROUZ", font=cinzel, fill=IVORY)
    draw.text((x, 290), "STUDIO", font=cinzel, fill=IVORY)
    draw.line([(x + 4, 392), (x + 300, 392)], fill=GOLD, width=3)
    draw.text((x, 412), "Coptic faith & Egyptian heritage", font=italic, fill=GOLD)
    card.save(OUT / "og.png", optimize=True)


if __name__ == "__main__":
    shop_tiles()
    favicon()
    og_card()
    print("wrote", sorted(str(p.relative_to(SITE)) for p in OUT.rglob("*.*")))
