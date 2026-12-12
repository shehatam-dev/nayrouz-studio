"""The Coptic Transliterator's QR code, for churches to print: churches/coptic-transliterator-qr.svg and .png.

    python3 -m venv /tmp/qrvenv && /tmp/qrvenv/bin/pip install segno
    /tmp/qrvenv/bin/python scripts/make-qr.py

It encodes the short link nayrouzstudio.com/app/ (scripts/links.py), never the app's own address, so a printed code
keeps working wherever the app moves. The short link is printed under the code too, so the two must match. Navy on
white, with the standard four-module quiet zone, and error correction Q so a bulletin's smudge or fold still reads.
churches/handout/ shows the SVG; the PNG (about 1,000 px) is the one to drop into a bulletin or a slide.
"""

from pathlib import Path

import segno

SITE = Path(__file__).resolve().parent.parent
URL = "https://nayrouzstudio.com/app/"
NAVY = "#151a2c"


def main() -> None:
    qr = segno.make(URL, error="q", micro=False)
    out = SITE / "churches"
    out.mkdir(exist_ok=True)
    modules = qr.symbol_size(scale=1, border=4)[0]
    svg = out / "coptic-transliterator-qr.svg"
    qr.save(svg, scale=1, dark=NAVY, light="#ffffff", border=4,
            xmldecl=False, svgns=True, title="QR code: nayrouzstudio.com/app", nl=False)
    # segno writes no viewBox, and without one an <img> of any other size shows the code at 37 px in a corner.
    text = svg.read_text(encoding="utf-8")
    head = f'width="{modules}" height="{modules}"'
    if head not in text:
        raise SystemExit(f"segno's SVG no longer starts with {head}; update make-qr.py")
    svg.write_text(text.replace(head, f'{head} viewBox="0 0 {modules} {modules}" shape-rendering="crispEdges"', 1),
                   encoding="utf-8")
    qr.save(out / "coptic-transliterator-qr.png", scale=max(1, 1000 // modules), dark=NAVY, light="#ffffff", border=4)
    print(f"QR version {qr.version}, {modules} modules with the border: churches/coptic-transliterator-qr.svg/.png")


if __name__ == "__main__":
    main()
