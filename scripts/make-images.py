"""The hub page's pictures, made from the sibling repos' own files so they stay the studio's real photos and mark.

    uv run --with pillow --with numpy --with scipy python scripts/make-images.py          # writes assets/img/
    uv run --with pillow --with numpy --with scipy python scripts/make-images.py --shop   # the featured photos only

- assets/img/shop/<slug>-<width>.jpg or .webp: the pictures of listings on the home page and churches/, from nayrouz-studio-shop/photos
  (Printify mockups of the real listings). A photo on the mockup's white is cut out (webp, see-through), because the page
  puts it on one of the studio's dye colours; one with a room behind it stays whole. Change FEATURED here and the .shop
  tiles in index.html together, and look at every new cutout on its colour: white left between an arm and a body, or a
  soft shadow kept as grey, shows at once.
- assets/img/favicon.png: the app's favicon (the gold cross, thickened for small sizes), at 48 px.
- assets/img/app-our-father.webp is not made here: it is the app itself, coptic.nayrouzstudio.com/library/raising-of-incense/
  our-father on a 390 px phone at 2x, cut to its top 1,900 px (the frame on the home page needs 1,886 at its narrowest). Take
  it again when the app's look changes.
- assets/img/og.png (1200x630): the card WhatsApp, Messages, Facebook and Instagram show for a shared link.
  The shop's Etsy icon (the gold-outlined cross on the navy), the name in Cinzel, the line under it in
  Cormorant italic: the same marks and faces as the Etsy banner and the app.

The icons (apple-touch-icon, icon-192, icon-512) and cross.svg are copied as they are from
coptic-transliterator-app/public, which makes them (its scripts/make-icons.py); re-copy after it changes them.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

SITE = Path(__file__).resolve().parent.parent
DEV = SITE.parent
SHOP = DEV / "nayrouz-studio-shop"
APP = DEV / "coptic-transliterator-app"
OUT = SITE / "assets" / "img"

NAVY = (21, 26, 44)  # #151a2c, the app's and the captions screen's background
IVORY = (243, 238, 226)  # #f3eee2
GOLD = (227, 182, 92)  # #e3b65c

# slug: (photo under nayrouz-studio-shop/photos, or a printable's built listing image under its dist/; how to treat it;
# the widths to write). "whole" keeps the photo, squared. "cut" takes the mockup's white away, "cut-soft" its grey
# shadow too (for a thing on the floor; on a pale garment it would eat the folds).
FEATURED = {
    "kiahk-tasbeha-hoodie": ("kiahk-hoodie-worn.jpg", "whole", (1240, 700)),
    "church-of-the-martyrs": ("church-of-the-martyrs-crew-worn.jpg", "cut", (1000, 700)),
    "coptic-cross-tee": ("coptic-cross-tee-back-close.jpg", "cut", (640,)),
    "coptic-cross-blanket": ("coptic-cross-blanket-sofa.jpg", "cut-soft", (720,)),
    "rabbena-mawgood": ("rabbena-mawgood-tee-worn.jpg", "cut", (700,)),
    "nativity-fast-countdown": ("dist/listing/Nativity-Fast-43-Days/01-hero.png", "whole", (700,)),
    "sunday-school-servant": ("servant-personalized-tee-worn.jpg", "cut", (700,)),  # churches/; its tile shows the top alone
    "my-coptic-alphabet": ("dist/listing/My-Coptic-Alphabet/01-hero.png", "whole", (700,)),
}


def square(img: Image.Image) -> Image.Image:
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    return img.crop((left, top, left + side, top + side))


def cutout(img: Image.Image, soft: bool) -> Image.Image:
    """The photo with its white backdrop see-through, cropped to what is left."""
    a = np.asarray(img.convert("RGB")).astype(int)
    low, high = a.min(axis=2), a.max(axis=2)
    if soft:  # near-white, or a neutral grey wide enough to be a shadow rather than a thread
        clear = ndimage.binary_opening((low >= 196) & (high - low <= 9), iterations=2) | (low >= 250)
    else:
        clear = low >= 240
    patch, n = ndimage.label(clear)
    keep = {*patch[0], *patch[-1], *patch[:, 0], *patch[:, -1]} - {0}
    if not soft:  # the gaps between an arm and the body are white patches of their own; a small one only if it is pure
        # white, which no print is (the studio's light ink is a cream)
        sizes = ndimage.sum(clear, patch, range(1, n + 1))
        whiteness = ndimage.mean(low, patch, range(1, n + 1))
        keep |= {i + 1 for i, (size, white) in enumerate(zip(sizes, whiteness))
                 if size > clear.size // 1400 or (size > clear.size // 12000 and white >= 250)}
    away = ndimage.binary_dilation(np.isin(patch, list(keep)), iterations=3 if soft else 2)
    part, n = ndimage.label(~away)
    thing = part == 1 + int(np.argmax(ndimage.sum(~away, part, range(1, n + 1))))
    if soft:
        thing = ndimage.binary_fill_holes(thing)
    mask = Image.fromarray((thing * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.9))
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out.crop(mask.getbbox())


def shop_tiles() -> None:
    (OUT / "shop").mkdir(parents=True, exist_ok=True)
    for slug, (name, how, widths) in FEATURED.items():
        img = Image.open(SHOP / name if name.startswith("dist/") else SHOP / "photos" / name)
        img = square(img.convert("RGB")) if how == "whole" else cutout(img, soft=how == "cut-soft")
        for width in widths:
            size = (width, round(img.height * width / img.width))
            tile = img.resize(size, Image.LANCZOS)
            if how == "whole":
                path = OUT / "shop" / f"{slug}-{width}.jpg"
                tile.save(path, quality=80, optimize=True, progressive=True)
            else:
                path = OUT / "shop" / f"{slug}-{width}.webp"
                tile.save(path, quality=82, method=6)
            print(path.relative_to(SITE), size, path.stat().st_size)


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
    if "--shop" not in sys.argv:
        favicon()
        og_card()
