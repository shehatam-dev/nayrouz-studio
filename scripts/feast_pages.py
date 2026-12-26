"""One page for each major feast and fast, for people who search "Coptic Christmas 2027" or "when is Coptic Easter":
coptic-calendar/<slug>/index.html, written from church_year.py's checked table.

    python3 scripts/feast_pages.py           # writes the pages
    python3 scripts/feast_pages.py --check   # fails if a page differs from what this makes, or the words name a date
                                             # the table doesn't know, or the sitemap leaves a page out

Every date on these pages comes from church_year.py (DAYS, EDGES, pascha()), so a page can't disagree with the
calendar. The words are checked the same way as the calendar's: each "Month D" must be a date the table knows (or be
in NOT_DATES, said on purpose), and each "N days, to Month D" must count right. Western Easter is worked out here
(the Gregorian computus) and is only ever named beside the Coptic Pascha, to say why the two differ.

The words follow what the shop's reviewed packs already say (nayrouz-studio-shop printables/theophany.py,
nativity_fast.py): the Laqqan on the eve, the Kiahk praises growing longer, the Theophany foods as family custom.
Fasting rules stop at what every Coptic family would agree on, and always defer to the father of confession.
Adding a year: church_year.py first, then check every sentence here still holds (a weekday or a "five weeks" is
worked out, but "most parishes pray the liturgy on the eve" is a claim).

Slugs are addresses: once a page is up, never change its slug (search engines and other sites link to it). The year
lives in the title, never in the address, so each year's page replaces the last at the same address.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import church_year as cy  # noqa: E402
import frame  # noqa: E402

SITE = cy.SITE
OUT = SITE / "coptic-calendar"
SITEMAP = SITE / "sitemap.xml"
YEAR = cy.YEAR
# Dates said on purpose that are not in the table: the Julian calendar's name for January 7, and Nayrouz's usual
# date, named by the rule (cy.nayrouz: September 11 unless the next year is a Gregorian leap year).
NOT_DATES = {"December 25", "September 11"}
NUMBER_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def western_easter(year: int) -> dt.date:
    """Easter in the Gregorian reckoning (the anonymous Gregorian algorithm, Meeus)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


@dataclass(frozen=True)
class Row:
    date: str
    name: str
    kind: str


@dataclass(frozen=True)
class Feast:
    slug: str
    name: str                       # the page's title, before the year: "Coptic Christmas"
    tagline: str                    # under the title, the dates worked out already
    description: str                # meta description
    lede: str
    sections: tuple[tuple[str, str], ...]
    rows: tuple[Row, ...]
    shop: tuple[str, str] | None = None

    @property
    def dye(self) -> str:
        """The page's colour: its feast's season's, as on the home page's ring."""
        date = next(d.date for d in cy.DAYS if cy.PAGES.get(d.name) == self.slug)
        dye = next((s.dye for s in cy.SEASONS if s.start <= date <= s.end), None)
        if dye is None:
            raise SystemExit(f"feast_pages.py: {self.slug} ({date}) falls in none of church_year's seasons, so it has no colour")
        return dye


def day(name: str) -> dt.date:
    return cy.find(name)


def row(name: str) -> Row:
    d = next(x for x in cy.DAYS if x.name == name)
    return Row(d.date, d.name, d.kind)


def edge(date: str, name: str, kind: str) -> Row:
    if date not in cy.EDGES:
        raise SystemExit(f"feast_pages: {date} {name} is not in church_year.EDGES")
    return Row(date, name, kind)


def wd(d: dt.date) -> str:
    return f"{d.strftime('%A')}, {cy.md(d)}"


def coptic(d: dt.date) -> str:
    _, m, n = cy.to_coptic(d)
    return f"{cy.MONTHS[m - 1]} {n}"


def feasts() -> list[Feast]:
    nativity, theophany = day("The Nativity of Christ"), day("Theophany")
    jonah, jonah_pascha, lent = day("Jonah's Fast begins"), day("Jonah's Pascha"), day("Great Lent begins")
    pascha, west = cy.pascha(YEAR), western_easter(YEAR)
    nayrouz = day("Nayrouz, the Coptic New Year")
    apostles = day("The Apostles' Fast begins")
    weeks = (pascha - west).days // 7
    after_west = ("on the same day as Western Easter" if weeks == 0 else
                  f"{NUMBER_WORDS[weeks] if weeks < len(NUMBER_WORDS) else weeks} week{'s' if weeks != 1 else ''} "
                  f"after Western Easter on {cy.md(west)}")
    jonah_end = jonah_pascha - dt.timedelta(days=1)
    lent_end = pascha - dt.timedelta(days=1)
    fast_began = cy.nayrouz(YEAR - 284) + dt.timedelta(days=75)   # Hatour 16 of the year before
    kiahk = cy.nayrouz(YEAR - 284) + dt.timedelta(days=90)        # Kiahk 1 of the year before
    # Theophany is Toba 11: January 19, or January 20 in a Gregorian leap year. The page names the other date.
    leap = YEAR % 4 == 0 and (YEAR % 100 != 0 or YEAR % 400 == 0)
    next_leap = next(y for y in range(YEAR + 1, YEAR + 9) if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0))
    theophany_other = (f"In other years it is {cy.md(theophany - dt.timedelta(days=1))}." if leap else
                       f"In a Gregorian leap year it falls a day later, on {cy.md(theophany + dt.timedelta(days=1))}, "
                       f"as it next does in {next_leap}.")
    pascha_why = ("This year Coptic Pascha and Western Easter fall on the same day." if weeks == 0 else
                  f"The Church still reckons Pascha by the old Julian rule, so in {YEAR} Coptic Pascha comes "
                  f"{after_west}.")
    return [
        Feast(
            "coptic-christmas", "Coptic Christmas",
            f"The Nativity of Christ · {wd(nativity)}",
            f"Coptic Christmas {YEAR} is on {wd(nativity)}: the Nativity of Christ, {coptic(nativity)} in the Coptic "
            f"calendar. With the Nativity Fast, Kiahk, the Paramoun and the feasts that follow.",
            f"The Coptic Orthodox Church celebrates the Nativity of Christ on {coptic(nativity)} in the Coptic "
            f"calendar: {cy.md(nativity)} in ours (December 25 by the old Julian count). In {YEAR} it falls on a "
            f"{nativity.strftime('%A')}.",
            (("The Nativity Fast and Kiahk",
              f"The feast ends the Nativity Fast, which began on {cy.md(fast_began)}, {fast_began.year}. Its last weeks "
              f"fall in Kiahk, from {cy.md(kiahk)}, when the Midnight Praises, the Tasbeha, grow longer, with many "
              f"hymns to St. Mary. The last day of the fast is the Paramoun, on {cy.md(nativity - dt.timedelta(days=1))}."),
             ("Christmas Eve",
              f"On the night of the Paramoun, {cy.md(nativity - dt.timedelta(days=1))}, the Church prays the Christmas "
              f"Liturgy, and families break the fast together after it."),
             ("After the feast",
              f"The Circumcision follows on {cy.md(day('The Circumcision'))}, and Theophany, the Baptism of Christ, "
              f"on {cy.md(theophany)}.")),
            (edge(fast_began.isoformat(), "The Nativity Fast begins", cy.FAST),
             edge(kiahk.isoformat(), "The month of Kiahk begins", cy.SEASON),
             row("Paramoun of the Nativity"), row("The Nativity of Christ"), row("The Circumcision"), row("Theophany")),
            ("Shop Kiahk and the Nativity", cy.FEASTS_AND_FASTS),
        ),
        Feast(
            "theophany", "Theophany",
            f"Eid El-Ghetas · {wd(theophany)}",
            f"Theophany (Epiphany) {YEAR}, Eid El-Ghetas, is on {wd(theophany)} ({coptic(theophany)}): the Baptism of Christ in "
            f"the Jordan, the Paramoun and the Laqqan on the eve, and the feast's oranges, sugarcane and taro.",
            f"Theophany (Epiphany), Eid El-Ghetas, celebrates the Baptism of Christ in the Jordan. It is {coptic(theophany)} in the "
            f"Coptic calendar: in {YEAR}, {wd(theophany)}. {theophany_other}",
            (("The Holy Trinity revealed",
              "Theophany means “God shows Himself.” When John baptized Christ in the Jordan, the Holy Spirit came "
              "down like a dove, and the Father's voice came from heaven: “This is my beloved Son, in whom I am "
              "well pleased” (Matthew 3:17, KJV)."),
             ("The Paramoun and the Laqqan",
              f"The day before the feast, {cy.md(theophany - dt.timedelta(days=1))}, is its Paramoun. On the eve the "
              f"priest prays the Laqqan over water in a basin, and God blesses it, as Christ blessed the waters of the "
              f"Jordan; then he signs the people's foreheads with the blessed water."),
             ("Oranges, sugarcane and taro",
              "Many Coptic families keep the feast with oranges, sugarcane and taro (qolqas), and in parts of Egypt "
              "children have long made lanterns from oranges. What each one means is family teaching, passed down at "
              "home."),
             ("After the feast",
              f"The Wedding at Cana, where Christ turned water into wine, follows on {cy.md(day('The Wedding at Cana'))}.")),
            (row("Paramoun of Theophany"), row("Theophany"), row("The Wedding at Cana")),
            ("Shop the feasts", cy.FEASTS_AND_FASTS),
        ),
        Feast(
            "jonahs-fast", "Jonah's Fast",
            f"{wd(jonah)} to {wd(jonah_end)}",
            f"Jonah's Fast {YEAR}, the Fast of Nineveh, runs from {wd(jonah)} to {wd(jonah_end)}, with Jonah's Pascha "
            f"on {cy.md(jonah_pascha)}: two weeks before Coptic Great Lent.",
            f"Jonah's Fast, the Fast of Nineveh, is three days, to {cy.md(jonah_end)}, two weeks before Great Lent. "
            f"Jonah's Pascha follows on {wd(jonah_pascha)}.",
            (("Why Jonah",
              "The Church fasts with the people of Nineveh, who repented when Jonah preached to them (Jonah 3). It "
              "also remembers Jonah in the belly of the great fish, the sign Christ gave of His own burial and "
              "resurrection (Matthew 12:40)."),
             ("How it is kept",
              "Its prayers, hymns and readings follow the pattern of Great Lent, and across its three days the Church "
              "reads the Book of Jonah. How strictly it is kept differs from family to family, so ask your father of "
              "confession."),
             ("Then Great Lent",
              f"Great Lent begins two weeks after the fast begins, on {wd(lent)}.")),
            (row("Jonah's Fast begins"), row("Jonah's Pascha"), row("Great Lent begins")),
        ),
        Feast(
            "great-lent", "Great Lent",
            f"{wd(lent)} to {wd(lent_end)}",
            f"Coptic Great Lent {YEAR} runs from {wd(lent)} to {wd(lent_end)}, with Palm Sunday on "
            f"{cy.md(day('Palm Sunday'))} and Pascha on {cy.md(pascha)}, with the dates of Holy Week.",
            f"The Coptic Orthodox Church keeps Great Lent for fifty-five days, to {cy.md(lent_end)}, and celebrates "
            f"Pascha on {cy.md(pascha)}. {pascha_why}",
            (("Fifty-five days",
              "A week of preparation, then the Holy Forty Days of Christ's fast in the wilderness, then Lazarus Saturday "
              "and the Week of Pascha."),
             ("How it is kept",
              "It is the longest and most important fast of the Church's year. The fast has two parts: going without "
              "food and drink for a time each day, then eating only vegan food, with no meat, dairy, eggs or fish. Your "
              "father of confession can tell you how to keep it."),
             ("Holy Week",
              f"Lazarus Saturday is {cy.md(day('Lazarus Saturday'))} and Palm Sunday {cy.md(day('Palm Sunday'))}. "
              f"Covenant Thursday follows on {cy.md(day('Covenant Thursday'))}, Good Friday on "
              f"{cy.md(day('Good Friday'))} and Joyous Saturday on {cy.md(day('Joyous Saturday'))}.")),
            (row("Great Lent begins"), row("The Annunciation"), row("Lazarus Saturday"), row("Palm Sunday"),
             row("Covenant Thursday"), row("Good Friday"), row("Joyous Saturday"),
             row("Pascha, the Feast of the Resurrection")),
            ("Shop scripture and prayer", cy.SCRIPTURE),
        ),
        Feast(
            "coptic-easter", "Coptic Easter",
            f"The Feast of the Resurrection · {wd(pascha)}",
            f"Coptic Easter {YEAR}, the Feast of the Resurrection, is on {wd(pascha)} ({coptic(pascha)}), "
            f"{after_west}. With the Holy Fifty Days, the Ascension and Pentecost.",
            f"The Coptic Orthodox Church celebrates Pascha, the Feast of the Resurrection, on {wd(pascha)} in {YEAR}: "
            f"{coptic(pascha)} in the Coptic calendar. {pascha_why}",
            (("The night of the feast",
              f"On the night of Joyous Saturday, {cy.md(pascha - dt.timedelta(days=1))}, the Church prays the feast's "
              f"liturgy, with the Resurrection procession, and families break the fast together after it."),
             ("The Holy Fifty Days",
              f"From Pascha to Pentecost, on {cy.md(day('Pentecost'))}, there is no fasting at all, not even on "
              f"Wednesdays and Fridays. Thomas Sunday is {cy.md(day('Thomas Sunday'))}, and the Ascension "
              f"{wd(day('The Ascension'))}."),
             ("Then the Apostles' Fast",
              f"The Apostles' Fast begins the day after Pentecost, {cy.md(apostles)}, and "
              f"ends with the Feast of the Apostles Peter and Paul on "
              f"{cy.md(day('The Feast of the Apostles Peter and Paul'))}.")),
            (row("Palm Sunday"), row("Good Friday"), row("Pascha, the Feast of the Resurrection"),
             row("Thomas Sunday"), row("The Ascension"), row("Pentecost"), row("The Apostles' Fast begins")),
            ("Shop the Coptic cross", cy.COPTIC_CROSS),
        ),
        Feast(
            "nayrouz", "Nayrouz",
            f"The Coptic New Year · {wd(nayrouz)}",
            f"Nayrouz {YEAR}, the Coptic New Year, is on {wd(nayrouz)}: Tout 1 of the year {YEAR - 283} of the "
            f"Martyrs. Why the Coptic calendar counts from AD 284, and its thirteen months.",
            f"Nayrouz is the Coptic New Year, Tout 1, the first day of the Church's calendar. In {YEAR} it falls on "
            f"{wd(nayrouz)} and begins the year {YEAR - 283} of the Martyrs. In most years it is September 11; it "
            f"moves a day later when the next year is a Gregorian leap year.",
            (("The Era of the Martyrs",
              "The Coptic calendar counts its years from AD 284, when Diocletian became emperor. His persecution made "
              "so many martyrs in Egypt that the Church named its era for them: the years are Anno Martyrum, A.M. "
              "Families keep the feast with red dates: many say the red is the martyrs' blood, the white inside their "
              "pure hearts, and the hard stone their faith."),
             ("Thirteen months",
              "Twelve months of thirty days each, from Tout to Mesra, and then the little month of Nasie: five days, "
              "or six in a Coptic leap year."),
             ("The Feast of the Cross",
              f"The Feast of the Cross follows on {wd(day('The Feast of the Cross'))}.")),
            (row("Nayrouz, the Coptic New Year"), row("The Feast of the Cross")),
            ("Shop Coptic heritage", cy.HERITAGE),
        ),
    ]


def known() -> set[tuple[int, int]]:
    # The table's dates, plus those worked out here: Western Easter, the last day of Jonah's Fast, and Theophany's
    # date in the other kind of year (Toba 11 is a day later in a Gregorian leap year).
    jonah_end = day("Jonah's Pascha") - dt.timedelta(days=1)
    theophany = day("Theophany")
    dates = {d.date for d in cy.DAYS} | set(cy.EDGES) | {
        western_easter(YEAR).isoformat(), jonah_end.isoformat(),
        (theophany + dt.timedelta(days=1)).isoformat(), (theophany - dt.timedelta(days=1)).isoformat()}
    return {(int(d[5:7]), int(d[8:10])) for d in dates}


def problems(pages: list[Feast]) -> list[str]:
    out = []
    ok = known()
    slugs = [f.slug for f in pages]
    if len(set(slugs)) != len(slugs):
        out.append("two pages share a slug")
    for f in pages:
        if not re.fullmatch(r"[a-z][a-z0-9-]*", f.slug) or f.slug == "embed":
            out.append(f"{f.slug}: a slug is lower-case words joined by hyphens, and never 'embed'")
        texts = [("tagline", f.tagline), ("description", f.description), ("lede", f.lede)] + [
            (h, p) for h, p in f.sections]
        for where, text in texts:
            # Spans ("N days, to Month D") are counted from the day the page is about (its PAGES day); the rest
            # must be known dates.
            start = day(next(n for n, sl in cy.PAGES.items() if sl == f.slug))
            for word, month, d in cy.SPAN.findall(text):
                n, end = cy.number(word), cy.next_on_or_after(start, month, int(d))
                if n is None or (end - start).days + 1 != n:
                    out.append(f"{f.slug} {where}: '{word} days, to {month} {d}' doesn't count from {start}")
            for month, d in cy.MENTION.findall(cy.SPAN.sub("", text)):
                if (cy.MONTH_NAMES.index(month) + 1, int(d)) not in ok and f"{month} {d}" not in NOT_DATES:
                    out.append(f"{f.slug} {where}: names {month} {d}, which is not a date in the table")
        dates = [r.date for r in f.rows]
        if dates != sorted(dates):
            out.append(f"{f.slug}: rows out of date order")
        if f.shop and not f.shop[1].startswith(cy.SHOP):
            out.append(f"{f.slug}: shop link must start with {cy.SHOP}")
    for name, slug in cy.PAGES.items():
        if slug not in slugs:
            out.append(f"church_year.PAGES links {name!r} to {slug}/, which this script doesn't write")
    sitemap = SITEMAP.read_text(encoding="utf-8")
    for f in pages:
        if f"<loc>https://nayrouzstudio.com/coptic-calendar/{f.slug}/</loc>" not in sitemap:
            out.append(f"sitemap.xml leaves out coptic-calendar/{f.slug}/")
    return out


def render(f: Feast, pages: list[Feast]) -> str:
    e = html.escape
    title = f"{f.name} {YEAR}"
    url = f"https://nayrouzstudio.com/coptic-calendar/{f.slug}/"
    linked = {p.slug: p for p in pages}
    by_name = {name: slug for name, slug in cy.PAGES.items()}
    rows = []
    for r in f.rows:
        d = dt.date.fromisoformat(r.date)
        slug = by_name.get(r.name)
        name = (f'<a href="../{slug}/">{e(r.name)}</a>' if slug and slug != f.slug and slug in linked else e(r.name))
        rows.append(f'        <tr role="row" class="kind-{r.kind.split()[0].lower()}">'
                    f'<td role="cell" class="when"><time datetime="{r.date}">{d.strftime("%a, %b")} {d.day}'
                    f'{", " + str(d.year) if d.year != YEAR else ""}</time></td>'
                    f'<th scope="row" role="rowheader"><span class="day-name">{name}</span> '  # a space, as in church_year.py
                    f'<span class="tag">{e(r.kind)}</span></th>'
                    f'<td role="cell" class="coptic">{e(coptic(d))}</td></tr>')
    sections = "\n".join(f"""      <div><h2>{e(h)}</h2>
      <p>{e(p)}</p></div>""" for h, p in f.sections)
    others = "\n".join(f'        <li><a data-dye="{p.dye}" href="../{p.slug}/">{e(p.name)}</a></li>' for p in pages if p.slug != f.slug)
    shop = (f'\n          <a class="btn btn-indigo" href="{e(f.shop[1])}">{e(f.shop[0])} on Etsy</a>' if f.shop else "")
    ground = re.search(rf'\[data-dye="{f.dye}"\] {{ --ground: (#\w+)', cy.LOOK.read_text(encoding="utf-8"))[1]
    return f"""<!doctype html>
<html lang="en" data-dye="{f.dye}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Written by scripts/feast_pages.py from church_year.py's table: edit there and run both, never this file. -->
<title>{e(title)} · Nayrouz Studio</title>
<meta name="description" content="{e(f.description)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="{ground}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Nayrouz Studio">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(f.description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://nayrouzstudio.com/assets/img/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Nayrouz Studio gold Coptic cross on navy, with the words Coptic faith and Egyptian heritage.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="../../assets/img/favicon.png">
<link rel="apple-touch-icon" href="../../assets/img/apple-touch-icon.png">
<link rel="preload" href="../../assets/fonts/ElMessiri.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../../assets/fonts/StudioSans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../../assets/studio.css?v={cy.css_version()}">
{cy.BEACON}
</head>
<body>
<a class="skip" href="#about">Skip to the page</a>
{frame.bar("../../")}
<main>
  <div class="top">
    <div class="wrap">
      <h1>{e(title)}</h1>
      <p class="tagline">{e(f.tagline)}</p>
      <p class="lede">{e(f.lede)}</p>
    </div>
  </div>
  <div class="woven"></div>

  <section id="dates" class="dates" aria-labelledby="dates-title">
    <div class="wrap"><div class="month">
      <h2 id="dates-title">The dates</h2>
      <table class="days" role="table" aria-labelledby="dates-title">
      <thead class="sr-only" role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Date</th><th scope="col" role="columnheader">Feast or fast</th><th scope="col" role="columnheader">Coptic date</th></tr></thead>
      <tbody role="rowgroup">
{chr(10).join(rows)}
      </tbody>
      </table>
    </div></div>
  </section>

  <section id="about" class="plain" aria-label="About {e(f.name)}">
    <div class="wrap prose">
{sections}
      <div><span></span><div class="telling">
        <p class="note">Your parish's own schedule comes first, and your father of confession can tell you how to keep each fast. Every date here is from our <a href="../">Coptic feasts and fasts {YEAR}</a>: its major and minor feasts and its fasts are checked against the Coptic Orthodox Church Network's list, and the other days are worked out from the Coptic calendar. If one differs from your church's calendar, please <a href="mailto:hello@nayrouzstudio.com?subject={e(title.replace(' ', '%20').replace("'", '%27'))}">tell us</a>.</p>
        <div class="actions">{shop}
          <a class="btn btn-line" href="../">See the whole year</a>
        </div>
      </div></div>
    </div>
  </section>

  <nav class="plain" aria-labelledby="more-title">
    <div class="wrap telling">
      <h2 id="more-title">More of the Church's year</h2>
      <ul class="others">
{others}
      </ul>
    </div>
  </nav>
</main>
{frame.foot("../../")}
</body>
</html>
"""


def main() -> int:
    pages = feasts()
    found = problems(pages)
    for p in found:
        print("FAIL feast pages:", p)
    if found:
        return 1
    check = "--check" in sys.argv
    stale = []
    for f in pages:
        path = OUT / f.slug / "index.html"
        want = render(f, pages)
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != want:
                stale.append(str(path.relative_to(SITE)))
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(want, encoding="utf-8")
    if stale:
        print(f"feast pages out of date: {', '.join(stale)} (run python3 scripts/feast_pages.py)")
        return 1
    print(f"feast pages: {len(pages)}", "ok" if check else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
