"""The bar and the footer every inner page wears, in the home page's look (assets/studio.css), written once.

    python3 scripts/frame.py           # writes them into the pages written by hand (PAGES)
    python3 scripts/frame.py --check   # fails if one differs from what this makes

church_year.py and feast_pages.py call bar() and foot() for the pages they write whole. A page written by hand keeps each
between markers (<!-- bar --> ... <!-- /bar -->) and this fills them in: never edit between the markers. The home page has
its own, since its links are to places on itself, so a change to the site's menu is made here and there together.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
SHOP = "https://nayrouzstudio.etsy.com/"
APP = "https://coptic.nayrouzstudio.com/"

# The site's menu, from an inner page: the home page's own names for its own sections.
MENU = (("#shop", "Shop"), ("#your-name", "Your name in Coptic"), ("#transliterator", "Coptic Transliterator"),
        ("#captions", "Live sermon translation"), ("churches/", "For churches"), ("coptic-calendar/", "Feasts and fasts"))
# For Churches is long and people come to it for one thing, so its menu is its own sections. The Arabic says only what
# that page already said: have an Arabic reader look at anything new.
CHURCHES = (("#live-translation", "Live sermon translation"), ("#transliterator", "The app"), ("#calendar", "Calendar card"),
            ("#sunday-school", "Printables"), ("#servants", "Servants' shirts"))
CHURCHES_AR = (("#live-translation", "ترجمة العظة"), ("#transliterator", "تطبيق Coptic Transliterator"),
               ("#calendar", "التقويم لموقع كنيستك"), ("#sunday-school", "مدارس الأحد"), ("#servants", "قمصان الخدام"))

# The Arabic for "on this page" is too long for a phone's bar beside the brand, so there it is a sign, with the words for a
# screen reader.
LINES = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'

VISITS = "We count visits with Cloudflare Web Analytics, which uses no cookies and nothing that identifies you."
VISITS_AR = "نحصي الزيارات بـ Cloudflare Web Analytics، دون ملفات تعريف الارتباط ودون أي شيء يدل على هويتك."
WHY = "Nayrouz is the Coptic New Year, the feast in September that opens the Church's calendar."
WHY_AR = "لماذا «نيروز»؟ عيد النيروز هو رأس السنة القبطية، في سبتمبر، وبه يبدأ تقويم الكنيسة."
FORM = (" The shirt order form sends what you write to our inbox. For a year the site keeps one anonymous line per request: "
        "the design, the garments, a size range, the month it's needed and the country, never your name, church or email.")


def bar(up: str, links: tuple[tuple[str, str], ...] | None = None, here: str = "", other: str = "",
        words: tuple[str, str] = ("Menu", "Main"), home: str = "") -> str:
    """The brand and a menu, once as a row and once folded. `up` leads to the site's root ("../"); `links` replaces the
    site's menu; `here` is the current page's own link; `other` is a last item (a language), as HTML."""
    items = "\n".join(
        f'        <li><a href="{href if links else up + href}"{" aria-current=" + chr(34) + "page" + chr(34) if href == here else ""}>{name}</a></li>'
        for href, name in (links or MENU))
    if other:
        items += f"\n        <li>{other}</li>"
    label = f' aria-label="{home}"' if home else ""
    return f"""<header class="bar">
  <div class="wrap">
    <a class="brand" href="{up}"{label}>
      <img src="{up}assets/img/cross.svg" alt="" width="44" height="44">
      <span lang="en" dir="ltr">Nayrouz Studio</span>
    </a>
    <nav class="links" aria-label="{words[1]}">
      <ul>
{items}
      </ul>
    </nav>
    <details class="menu">
      <summary>{words[0]}</summary>
      <nav aria-label="{words[1]}">
      <ul>
{items}
      </ul>
      </nav>
    </details>
  </div>
</header>"""


def foot(up: str, ar: bool = False, note: str = "", visits: bool = True) -> str:
    """`note` follows the line on visits; `visits` is False on a page that carries no Cloudflare script, so counts none."""
    words = (("متجر Etsy", "Coptic Transliterator", "الأعياد والأصوام القبطية", "Instagram", "Facebook") if ar else
             ("Etsy shop", "Coptic Transliterator", "Coptic feasts and fasts", "Instagram", "Facebook"))
    churches = "" if ar else f'\n          <li><a href="{up}churches/">For churches</a></li>'
    fine = f'    <p class="fine">{VISITS_AR if ar else VISITS}{note}</p>\n' if visits else ""
    return f"""<footer class="foot">
  <div class="wrap">
    <div class="foot-top">
      <p class="why">{WHY_AR if ar else WHY}</p>
      <nav class="foot-links" aria-label="{'Nayrouz Studio' if ar else 'Footer'}">
        <ul>
          <li><a href="{up}">Nayrouz Studio</a></li>
          <li><a href="{SHOP}">{words[0]}</a></li>
          <li><a href="{APP}">{words[1]}</a></li>
          <li><a href="{up}coptic-calendar/">{words[2]}</a></li>{churches}
          <li><a href="https://www.instagram.com/nayrouzstudio/">{words[3]}</a></li>
          <li><a href="https://www.facebook.com/people/Nayrouz-Studio/61596576921945/">{words[4]}</a></li>
          <li><a href="mailto:hello@nayrouzstudio.com" dir="ltr">hello@nayrouzstudio.com</a></li>
        </ul>
      </nav>
    </div>
{fine}  </div>
</footer>
<script type="module" src="{up}assets/menu.js"></script>"""


# page: (its bar, its footer)
PAGES = {
    "churches/index.html": (
        bar("../", CHURCHES, other='<a href="ar/" hreflang="ar" lang="ar">العربية</a>', words=("Menu", "On this page")),
        foot("../", note=FORM)),
    "churches/ar/index.html": (
        bar("../../", CHURCHES_AR, other='<a href="../" hreflang="en" lang="en" dir="ltr">English</a>',
            words=(f'{LINES}<span class="sr-only">في هذه الصفحة</span>', "في هذه الصفحة"), home="الصفحة الرئيسية لـ Nayrouz Studio"),
        foot("../../", ar=True)),
    "churches/sent/index.html": (bar("../../"), foot("../../", visits=False)),
}


def fill(text: str, name: str, html: str) -> str:
    block = re.compile(rf"<!-- {name}[^>]*-->.*?<!-- /{name} -->", re.DOTALL)
    if len(block.findall(text)) != 1:
        raise SystemExit(f"frame.py: a page needs exactly one <!-- {name} --> ... <!-- /{name} --> block")
    return block.sub(lambda _: f"<!-- {name}: scripts/frame.py writes this -->\n{html}\n<!-- /{name} -->", text, count=1)


def main() -> int:
    stale = []
    for name, (top, bottom) in PAGES.items():
        path = SITE / name
        text = path.read_text(encoding="utf-8")
        want = fill(fill(text, "bar", top), "foot", bottom)
        if text != want:
            stale.append(name)
            if "--check" not in sys.argv:
                path.write_text(want, encoding="utf-8")
    if stale and "--check" in sys.argv:
        print(f"bar or footer out of date: {', '.join(stale)} (run python3 scripts/frame.py)")
        return 1
    print(f"frame: {len(PAGES)} pages", "ok" if "--check" in sys.argv else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
