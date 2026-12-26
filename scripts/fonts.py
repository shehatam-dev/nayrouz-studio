"""The studio look's own fonts: assets/fonts/*.woff2, cut down from Google Fonts' sources so the site never asks Google.

    uv run --with fonttools --with brotli python scripts/fonts.py      # needs the network

- ElMessiri.woff2 and ElMessiriArabic.woff2: titles, the two scripts apart so a page loads only what it shows.
- StudioSans.woff2: everything else, weights 400 to 600. IBM Plex Sans, renamed inside and out: its licence reserves the
  name "Plex" for IBM's own files, and a cut-down font is a changed one.
- StudioSansArabic.woff2 (weight 500, the Arabic lines on English pages), -Regular and -SemiBold (the Arabic page): IBM
  Plex Sans Arabic, renamed the same way.

Each font's licence (SIL OFL 1.1) is copied beside it. NotoSansCoptic.woff2, Cinzel.woff2 and Cormorant-Italic.woff2 come
from coptic-transliterator-app instead: the Coptic letters, and the faces of the printed ornament and the name card.
A glyph a page needs that isn't in these ranges falls back to the system's font, so widen the range and re-run.
"""

from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent.parent / "assets" / "fonts"
SOURCE = "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl"

LATIN = "U+0020-007E,U+00A0-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+2013-2014,U+2018-201D,U+2022,U+2026,U+2032-2033,U+2212"
ARABIC = "U+060C,U+061B,U+061F,U+0621-063A,U+0640-0652,U+0660-0669,U+0670-0671"

# file: (folder and file at Google Fonts, the axes to keep, the characters to keep, a new name if the licence needs one)
FONTS = {
    "ElMessiri": ("elmessiri/ElMessiri%5Bwght%5D.ttf", {"wght": (500, 700)}, LATIN, None),
    "ElMessiriArabic": ("elmessiri/ElMessiri%5Bwght%5D.ttf", {"wght": (500, 700)}, "U+0020," + ARABIC, None),
    "StudioSans": ("ibmplexsans/IBMPlexSans%5Bwdth,wght%5D.ttf", {"wdth": 100, "wght": (400, 600)}, LATIN, "NS Sans"),
    "StudioSansArabic": ("ibmplexsansarabic/IBMPlexSansArabic-Medium.ttf", None, "U+0020,U+002E," + ARABIC,
                         "NS Sans Arabic"),
    "StudioSansArabic-Regular": ("ibmplexsansarabic/IBMPlexSansArabic-Regular.ttf", None, "U+0020,U+002E," + ARABIC,
                                 "NS Sans Arabic"),
    "StudioSansArabic-SemiBold": ("ibmplexsansarabic/IBMPlexSansArabic-SemiBold.ttf", None, "U+0020,U+002E," + ARABIC,
                                  "NS Sans Arabic"),
}


def main() -> None:
    for name, (path, axes, chars, called) in FONTS.items():
        font = TTFont(BytesIO(urlopen(f"{SOURCE}/{path}").read()), recalcTimestamp=False)
        options = subset.Options(flavor="woff2", layout_features=["*"], hinting=False, notdef_outline=True,
                                 name_IDs=[0, 1, 2, 3, 4, 5, 6, 13, 14], drop_tables=["meta"])
        sub = subset.Subsetter(options)
        sub.populate(unicodes=subset.parse_unicodes(chars.replace("U+", "")))
        sub.subset(font)
        if axes:  # after the subset: the instancer drops the empty variations the subsetter expects
            font = instancer.instantiateVariableFont(font, axes)
        if called:  # the licence and copyright lines (0, 13, 14) stay IBM's own
            for record in font["name"].names:
                if record.nameID in (1, 3, 4, 6):
                    record.string = called.replace(" ", "") if record.nameID == 6 else called
                elif record.nameID > 14 and "Plex" in str(record):
                    record.string = str(record).replace("IBMPlexSans", called.replace(" ", ""))
        font.flavor = "woff2"
        font.save(OUT / f"{name}.woff2")
        folder, name = path.split("/")[0], name.split("-")[0].replace("ElMessiriArabic", "ElMessiri")
        (OUT / f"OFL-{name}.txt").write_bytes(urlopen(f"{SOURCE}/{folder}/OFL.txt").read())
        print(font["name"].getDebugName(1), "from", folder)


if __name__ == "__main__":
    main()
