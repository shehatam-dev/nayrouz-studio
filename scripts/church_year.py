"""The Church's year on the site: the feasts-and-fasts page and the hub's "this season" strip, from one table.

    python3 scripts/church_year.py           # writes coptic-calendar/index.html, its church-year.json, and the strip in index.html
    python3 scripts/church_year.py --check   # fails if a date is wrong or either file differs from what this makes

(Not calendar.py: that name would shadow Python's own calendar module for anything this script imports.)

Every date in DAYS is written out by hand AND checked a second way, so a typo can't reach the page:
a fixed feast names its Coptic date (`coptic=`), and the Gregorian date must convert back to it; a movable one
names its distance from Pascha (`pascha=`), and must sit exactly there. Pascha itself comes from the Julian
computus (Meeus), the rule the Coptic Church keeps. The words are checked only as far as words can be: every
"Month D" in a season line or a day's note must be SOME date the table knows (not necessarily the one the
sentence means, nor in the right year), and every "N days, to Month D" must count right (inclusive). Write a
length that way, or `problems()` refuses it. A season's "when" is built from its start and end. Anything else
in the words (which feast falls on which date, a weekday) is the reviewer's job.

The 2027 table was checked against copticchurch.net's 2027 feast list (Dec 2026), and reviewed twice. The
Coptic year 1743 (Sep 2026 to Sep 2027) is a leap year, so 1744 starts a day late: Nayrouz on Sep 12, the
Feast of the Cross on Sep 28, the Nativity Fast from Nov 26 (copticchurch.net). The Nativity stays January 7
(as in 2023-24, the last such year: copticchurch.net and suscopts.org both listed the fast Nov 26 to Jan 6 and
the Nativity Jan 7), so that fast is 42 days, not 43; nayrouz-studio-shop's CLAUDE.md records the same rule.
Add the next year before the last season ends (--check warns 60 days ahead), checked the same way.

coptic-calendar/church-year.json is the same table as data (no shop links): the Coptic Transliterator app
(coptic-transliterator-app) keeps a copy of it for its Calendar tab, refreshed with that repo's
scripts/sync-church-year.mjs. Change its shape and the app's churchYear.ts with it; `version` says which shape.

SEASONS feed the hub's strip: the season a visitor is in, or the next one if it starts within LOOKAHEAD days.
Each season's start and end must be dates the table knows. A shop link uses a section id from
nayrouz-studio-shop's sections.toml, through the shop's own address (Etsy's Share & Save credits only those).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
PAGE = SITE / "coptic-calendar" / "index.html"
DATA = SITE / "coptic-calendar" / "church-year.json"
HUB = SITE / "index.html"
YEAR = 2027
LOOKAHEAD = 30
WARN_DAYS = 60

MONTHS = ("Tout", "Baba", "Hatour", "Kiahk", "Toba", "Amshir", "Baramhat", "Baramouda", "Bashans", "Paona",
          "Abib", "Mesra", "Nasie")
SHOP = "https://nayrouzstudio.etsy.com/"
FEASTS_AND_FASTS = SHOP + "?section_id=61491922"
SCRIPTURE = SHOP + "?section_id=61506307"
COPTIC_CROSS = SHOP + "?section_id=61491928"
HERITAGE = SHOP + "?section_id=61491930"
# The same snippet as the hub's <head>: change the two together.
BEACON = """<!-- Cloudflare Web Analytics: counts visits with no cookies and nothing that identifies a visitor. Its token is
     public (it only says which site a count belongs to). On the hub and the calendar only: the short links
     move on at once, and the Meta policy pages aren't for visitors. -->
<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "8311ae0c378a459a92926266ef4914cb"}'></script>"""


def pascha(year: int) -> dt.date:
    """Orthodox Pascha: Meeus's Julian computus, moved to the Gregorian calendar (+13 days, right 1900–2099)."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return dt.date(year, month, day + 1) + dt.timedelta(days=13)


def nayrouz(coptic_year: int) -> dt.date:
    """1 Tout: September 11, or the 12th when the next Gregorian year is a leap year (right 1900–2099)."""
    year = coptic_year + 283
    following = year + 1
    leap = following % 4 == 0 and (following % 100 != 0 or following % 400 == 0)
    return dt.date(year, 9, 12 if leap else 11)


def to_coptic(day: dt.date) -> tuple[int, int, int]:
    """(Coptic year, month 1–13, day) of a Gregorian date."""
    cy = day.year - 283 if day >= nayrouz(day.year - 283) else day.year - 284
    month, d = divmod((day - nayrouz(cy)).days, 30)
    return cy, month + 1, d + 1


@dataclass(frozen=True)
class Day:
    date: str
    name: str
    kind: str                      # shown beside the name
    coptic: tuple[int, int] | None = None   # (month, day): the date must convert to it
    pascha: int | None = None      # days from Pascha: the date must sit there
    note: str = ""


MAJOR, MINOR, FEAST, FAST, HOLY, SEASON = "Major feast", "Minor feast", "Feast", "Fast", "Holy Week", "Season"

DAYS = [
    Day("2027-01-06", "Paramoun of the Nativity", FAST, coptic=(4, 28), note="The last day of the Nativity Fast"),
    Day("2027-01-07", "The Nativity of Christ", MAJOR, coptic=(4, 29)),
    Day("2027-01-14", "The Circumcision", MINOR, coptic=(5, 6)),
    Day("2027-01-18", "Paramoun of Theophany", FAST, coptic=(5, 10)),
    Day("2027-01-19", "Theophany", MAJOR, coptic=(5, 11), note="The Baptism of Christ in the Jordan"),
    Day("2027-01-21", "The Wedding at Cana", MINOR, coptic=(5, 13)),
    Day("2027-02-15", "The Entrance of the Lord into the Temple", MINOR, coptic=(6, 8)),
    Day("2027-02-22", "Jonah's Fast begins", FAST, pascha=-69, note="Three days, to February 24"),
    Day("2027-02-25", "Jonah's Pascha", FEAST, pascha=-66),
    Day("2027-03-08", "Great Lent begins", FAST, pascha=-55, note="Fifty-five days, to May 1, with Holy Week"),
    Day("2027-04-07", "The Annunciation", MAJOR, coptic=(7, 29)),
    Day("2027-04-24", "Lazarus Saturday", HOLY, pascha=-8),
    Day("2027-04-25", "Palm Sunday", MAJOR, pascha=-7),
    Day("2027-04-29", "Covenant Thursday", MINOR, pascha=-3),
    Day("2027-04-30", "Good Friday", HOLY, pascha=-2),
    Day("2027-05-01", "Joyous Saturday", HOLY, pascha=-1),
    Day("2027-05-02", "Pascha, the Feast of the Resurrection", MAJOR, pascha=0,
        note="The Holy Fifty Days begin: no fasting until Pentecost"),
    Day("2027-05-09", "Thomas Sunday", MINOR, pascha=7),
    Day("2027-06-01", "The Entry of the Lord into Egypt", MINOR, coptic=(9, 24)),
    Day("2027-06-10", "The Ascension", MAJOR, pascha=39),
    Day("2027-06-20", "Pentecost", MAJOR, pascha=49),
    Day("2027-06-21", "The Apostles' Fast begins", FAST, pascha=50, note="Twenty-one days, to July 11"),
    Day("2027-07-12", "The Feast of the Apostles Peter and Paul", FEAST, coptic=(11, 5)),
    Day("2027-08-07", "The Fast of the Virgin Mary begins", FAST, coptic=(12, 1), note="Fifteen days, to August 21"),
    Day("2027-08-19", "The Transfiguration", MINOR, coptic=(12, 13)),
    Day("2027-08-22", "The Assumption of the Virgin Mary", FEAST, coptic=(12, 16)),
    Day("2027-09-12", "Nayrouz, the Coptic New Year", FEAST, coptic=(1, 1), note="The year 1744 of the Martyrs begins"),
    Day("2027-09-28", "The Feast of the Cross", FEAST, coptic=(1, 17)),
    Day("2027-11-26", "The Nativity Fast begins", FAST, coptic=(3, 16),
        note="Forty-two days, to January 6; the Nativity is on January 7, 2028"),
    Day("2027-12-11", "The month of Kiahk begins", SEASON, coptic=(4, 1), note="The month of the midnight praises"),
]

# Dates outside the page's year that a season or a line names, each checked against its Coptic date like DAYS.
EDGES = {
    "2026-11-25": (3, 16),   # the 2026 Nativity Fast begins (Hatour 16, 1743)
    "2026-12-10": (4, 1),    # Kiahk 1, 1743
    "2028-01-06": (4, 27),   # the 2027 Nativity Fast's last day (Kiahk 27, 1744)
    "2028-01-07": (4, 28),   # the Nativity, 2028: kept on January 7 (Kiahk 28 in a year after a leap year)
}


@dataclass(frozen=True)
class Season:
    start: str
    end: str
    name: str
    line: str
    shop: tuple[str, str] | None = None   # (label, address)

    @property
    def when(self) -> str:
        a, b = dt.date.fromisoformat(self.start), dt.date.fromisoformat(self.end)
        return f"{md(a)} to {b.day}" if a.month == b.month else f"{md(a)} to {md(b)}"


SEASONS = [
    Season("2026-11-25", "2027-01-06", "The Nativity Fast",
           "Forty-three days, to January 6; the Nativity follows on January 7. Kiahk, the month of the midnight "
           "praises, runs from December 10.", ("Shop Kiahk and the Nativity", FEASTS_AND_FASTS)),
    Season("2027-01-07", "2027-01-21", "The Nativity and Theophany",
           "The Nativity on January 7, the Circumcision on January 14, Theophany on January 19 and the Wedding "
           "at Cana on January 21.", ("Shop the feasts", FEASTS_AND_FASTS)),
    Season("2027-02-22", "2027-02-25", "Jonah's Fast",
           "Three days, to February 24, for the repentance of Nineveh; Jonah's Pascha follows on February 25. "
           "Great Lent begins on March 8."),
    Season("2027-03-08", "2027-05-01", "Great Lent and Holy Week",
           "Fifty-five days, to May 1: the Holy Forty Days, then Palm Sunday on April 25 and Holy Week.",
           ("Shop scripture and prayer", SCRIPTURE)),
    Season("2027-05-02", "2027-06-20", "The Holy Fifty Days",
           "Christ is risen! Pascha on May 2, the Ascension on June 10 and Pentecost on June 20.",
           ("Shop the Coptic cross", COPTIC_CROSS)),
    Season("2027-06-21", "2027-07-12", "The Apostles' Fast",
           "Twenty-one days, to July 11, from the day after Pentecost; the Feast of the Apostles Peter and Paul "
           "follows on July 12."),
    Season("2027-08-07", "2027-08-22", "The Fast of the Virgin Mary",
           "Fifteen days, to August 21; the Feast of the Assumption follows on August 22. The Transfiguration "
           "falls on August 19."),
    Season("2027-09-12", "2027-09-28", "Nayrouz",
           "The Coptic New Year: the year 1744 of the Martyrs begins on September 12, and the Feast of the "
           "Cross follows on September 28.", ("Shop Coptic heritage", HERITAGE)),
    Season("2027-11-26", "2028-01-06", "The Nativity Fast",
           "Forty-two days, to January 6; the Nativity follows on January 7. Kiahk, the month of the midnight "
           "praises, runs from December 11.", ("Shop Kiahk and the Nativity", FEASTS_AND_FASTS)),
]

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
MENTION = re.compile(r"\b(" + "|".join(MONTH_NAMES) + r") (\d{1,2})\b")
SPAN = re.compile(r"\b([A-Za-z]+(?:-[A-Za-z]+)?) days, to (" + "|".join(MONTH_NAMES) + r") (\d{1,2})\b")
ANY_DAYS = re.compile(r"\b([A-Za-z0-9]+(?:-[A-Za-z]+)?) days\b")   # lower-case "days": "the Holy Fifty Days" is a name
UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen").split()
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def number(word: str) -> int | None:
    w = word.lower()
    if w in UNITS:
        return UNITS.index(w)
    tens, _, unit = w.partition("-")
    if tens in TENS and (not unit or unit in UNITS[1:10]):
        return TENS[tens] + (UNITS.index(unit) if unit else 0)
    return None


def next_on_or_after(start: dt.date, month: str, day: int) -> dt.date:
    m = MONTH_NAMES.index(month) + 1
    d = dt.date(start.year, m, day)
    return d if d >= start else dt.date(start.year + 1, m, day)


def words_problems(where: str, start: dt.date, text: str, known: set[tuple[int, int]]) -> list[str]:
    out = []
    # A fast's last day ("N days, to Month D") is checked by its count from the start instead.
    for month, day in MENTION.findall(SPAN.sub("", text)):
        if (MONTH_NAMES.index(month) + 1, int(day)) not in known:
            out.append(f"{where}: names {month} {day}, which is not a date in DAYS or EDGES")
    spans = SPAN.findall(text)
    for word, month, day in spans:
        n, end = number(word), next_on_or_after(start, month, int(day))
        if n is None:
            out.append(f"{where}: can't read {word!r} as a number")
        elif (end - start).days + 1 != n:
            out.append(f"{where}: {start} to {end} is {(end - start).days + 1} days, not {n}")
    if len(ANY_DAYS.findall(text)) != len(spans):
        out.append(f"{where}: write a length as 'N days, to Month D' so it can be counted")
    return out


def problems() -> list[str]:
    out = []
    p = pascha(YEAR)
    last = None
    for day in DAYS:
        d = dt.date.fromisoformat(day.date)
        if last and d <= last:
            out.append(f"{day.date} {day.name}: out of order")
        last = d
        if (day.coptic is None) == (day.pascha is None):
            out.append(f"{day.date} {day.name}: give exactly one of coptic= or pascha=")
        if day.coptic and to_coptic(d)[1:] != day.coptic:
            _, m, dd = to_coptic(d)
            out.append(f"{day.date} {day.name}: that is {MONTHS[m - 1]} {dd}, not "
                       f"{MONTHS[day.coptic[0] - 1]} {day.coptic[1]}")
        if day.pascha is not None and (d - p).days != day.pascha:
            out.append(f"{day.date} {day.name}: {(d - p).days} days from Pascha ({p}), not {day.pascha}")
    for date, coptic in EDGES.items():
        _, m, dd = to_coptic(dt.date.fromisoformat(date))
        if (m, dd) != coptic:
            out.append(f"EDGES {date}: that is {MONTHS[m - 1]} {dd}, not {MONTHS[coptic[0] - 1]} {coptic[1]}")
    dates = {day.date for day in DAYS} | set(EDGES)
    known = {(int(d[5:7]), int(d[8:10])) for d in dates}
    for day in DAYS:
        out += words_problems(f"{day.date} {day.name}", dt.date.fromisoformat(day.date), day.note, known)
    for s in SEASONS:
        if s.start > s.end:
            out.append(f"season {s.name}: ends before it starts")
        for edge in (s.start, s.end):
            if edge not in dates:
                out.append(f"season {s.name}: {edge} is not a date in DAYS or EDGES")
        start = dt.date.fromisoformat(s.start)
        out += words_problems(f"season {s.name}", start, s.line, known)
        if s.shop and not s.shop[1].startswith(SHOP):
            out.append(f"season {s.name}: shop link must start with {SHOP}")
    starts = [s.start for s in SEASONS]
    if starts != sorted(starts) or any(a.end >= b.start for a, b in zip(SEASONS, SEASONS[1:])):
        out.append("seasons overlap or are out of order")
    return out


def find(name: str) -> dt.date:
    return dt.date.fromisoformat(next(d.date for d in DAYS if d.name == name))


def md(d: dt.date) -> str:
    return f"{d.strftime('%B')} {d.day}"


def coptic_label(day: Day) -> str:
    _, m, d = to_coptic(dt.date.fromisoformat(day.date))
    return f"{MONTHS[m - 1]} {d}"


def css_version() -> str:
    m = re.search(r'href="assets/site\.css\?v=(\d+)"', HUB.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("index.html links no assets/site.css?v=N")
    return m.group(1)


def data_json() -> str:
    """The table for other programs (the app's Calendar tab): what the page shows, and no shop links."""
    data = {
        "version": 1,
        "about": "Coptic Orthodox feasts and fasts, from nayrouzstudio.com/coptic-calendar/ (scripts/church_year.py "
                 "in nayrouz-studio-site). Dates are local calendar days, YYYY-MM-DD.",
        "year": YEAR,
        "checked": f"copticchurch.net's {YEAR} feast list",
        "days": [{"date": d.date, "name": d.name, "kind": d.kind, "coptic": coptic_label(d), "note": d.note}
                 for d in DAYS],
        "seasons": [{"start": s.start, "end": s.end, "name": s.name, "when": s.when, "line": s.line}
                    for s in SEASONS],
    }
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def strip_html() -> str:
    seasons = [{"start": s.start, "end": s.end, "name": s.name, "when": s.when, "line": s.line,
                **({"shop": {"label": s.shop[0], "href": s.shop[1]}} if s.shop else {})} for s in SEASONS]
    data = json.dumps({"lookahead": LOOKAHEAD, "seasons": seasons}, ensure_ascii=False, indent=1)
    data = data.replace("</", "<\\/")
    return f"""  <!-- church-year: written by scripts/church_year.py from its table; edit there and run it. The strip shows the
       Church's season now, or the next one if it's near (the script at the foot of this page picks it). Without
       script, or between seasons, it stays as written here: a link to the year's calendar. -->
  <section id="season" class="season" aria-labelledby="season-title">
    <div class="card">
      <p class="kicker" id="season-kicker">The Church's year</p>
      <h2 id="season-title">Coptic feasts and fasts {YEAR}</h2>
      <p id="season-line">The major feasts and fasts of {YEAR}, with their Coptic dates.</p>
      <div class="actions">
        <a class="btn btn-gold" id="season-shop" href="{FEASTS_AND_FASTS}" hidden>Shop the season</a>
        <a class="btn btn-line" href="coptic-calendar/">See the whole year</a>
      </div>
    </div>
    <script type="application/json" id="seasons">
{data}
    </script>
  </section>
  <!-- /church-year -->"""


def page() -> str:
    e = html.escape
    rows: list[str] = []
    month = None
    for day in DAYS:
        d = dt.date.fromisoformat(day.date)
        if d.month != month:
            if month is not None:
                rows.append("      </tbody>\n    </table>")
            month = d.month
            # Explicit roles: the phone layout turns rows into grids, and Safari drops a table's semantics then.
            rows.append(f'    <h2 id="{d.strftime("%B").lower()}">{d.strftime("%B")}</h2>\n'
                        f'    <table class="days" role="table" aria-labelledby="{d.strftime("%B").lower()}">\n'
                        '      <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Date</th>'
                        '<th scope="col" role="columnheader">Feast or fast</th>'
                        '<th scope="col" role="columnheader">Coptic date</th></tr></thead>\n'
                        '      <tbody role="rowgroup">')
        note = f'<span class="day-note">{e(day.note)}</span>' if day.note else ""
        rows.append(f'        <tr role="row" class="kind-{day.kind.split()[0].lower()}">'
                    f'<td role="cell" class="when"><time datetime="{day.date}">{d.strftime("%a, %b")} {d.day}</time></td>'
                    f'<th scope="row" role="rowheader"><span class="day-name">{e(day.name)}</span>'
                    f'<span class="tag">{e(day.kind)}</span>{note}</th>'
                    f'<td role="cell" class="coptic">{e(coptic_label(day))}</td></tr>')
    rows.append("      </tbody>\n    </table>")
    body = "\n".join(rows)
    p = pascha(YEAR)
    cy = YEAR - 284
    new_year = nayrouz(cy + 1)
    fast_began = nayrouz(cy) + dt.timedelta(days=2 * 30 + 15)   # Hatour 16 of the year before
    nativity, theophany, lent = find("The Nativity of Christ"), find("Theophany"), find("Great Lent begins")
    description = (f"The major Coptic Orthodox feasts and fasts of {YEAR}, with their Coptic dates: the Nativity on "
                   f"{md(nativity)}, Theophany on {md(theophany)}, Great Lent from {md(lent)}, Pascha on {md(p)} and "
                   f"Nayrouz on {md(new_year)}.")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Written by scripts/church_year.py: edit the table there and run it, never this file. -->
<title>Coptic Feasts and Fasts {YEAR} · Nayrouz Studio</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="https://nayrouzstudio.com/coptic-calendar/">
<meta name="theme-color" content="#151a2c">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Nayrouz Studio">
<meta property="og:title" content="Coptic Feasts and Fasts {YEAR}">
<meta property="og:description" content="The major Coptic Orthodox feasts and fasts of {YEAR}, with their Coptic dates.">
<meta property="og:url" content="https://nayrouzstudio.com/coptic-calendar/">
<meta property="og:image" content="https://nayrouzstudio.com/assets/img/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Nayrouz Studio gold Coptic cross on navy, with the words Coptic faith and Egyptian heritage.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="../assets/img/favicon.png">
<link rel="apple-touch-icon" href="../assets/img/apple-touch-icon.png">
<link rel="preload" href="../assets/fonts/Cinzel.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../assets/site.css?v={css_version()}">
{BEACON}
</head>
<body>
<a class="skip" href="#days">Skip to the dates</a>
<main class="calendar">
  <header class="masthead">
    <a href="../"><img class="cross" src="../assets/img/cross.svg" alt="Nayrouz Studio home" width="88" height="88"></a>
    <h1 class="wordmark page-title">Coptic Feasts and Fasts {YEAR}</h1>
    <p class="tagline">The Church's year, with its Coptic dates</p>
    <hr class="rule">
    <p class="lede">The Nativity Fast began on {md(fast_began)}, {fast_began.year}, and the year opens with the Nativity on {md(nativity)}. Pascha falls on {md(p)}, {YEAR}. Dates before {md(new_year)} are in the Coptic year {cy} of the Martyrs, and the rest are in {cy + 1}.</p>
  </header>

  <section id="days" aria-label="Dates by month">
{body}
  </section>

  <section id="weekly" aria-labelledby="weekly-title">
    <h2 id="weekly-title">Through the year</h2>
    <p>Wednesdays and Fridays are fast days all year, except in the Holy Fifty Days from Pascha to Pentecost and when the Nativity or Theophany falls on one. Your parish's own schedule comes first, and your father of confession can tell you how to keep each fast.</p>
    <p class="note">Fixed feasts follow the Coptic calendar; Pascha and the days that hang on it follow the Church's reckoning of Pascha. We checked the dates against the <a href="https://www.copticchurch.net/calendar/feasts/{YEAR}">Coptic Orthodox Church Network's {YEAR} list</a>. If you find one that differs from your church's calendar, please <a href="mailto:hello@nayrouzstudio.com?subject=Coptic%20calendar%20{YEAR}">tell us</a>.</p>
    <div class="actions">
      <a class="btn btn-gold" href="{FEASTS_AND_FASTS}">Shop feasts and fasts on Etsy</a>
      <a class="btn btn-line" href="../">Nayrouz Studio home</a>
    </div>
  </section>
</main>

<footer>
  <ul>
    <li><a href="../">Nayrouz Studio</a></li>
    <li><a href="{SHOP}">Etsy shop</a></li>
    <li><a href="https://www.instagram.com/nayrouzstudio/">Instagram</a></li>
    <li><a href="https://coptic.nayrouzstudio.com/">Coptic Transliterator</a></li>
  </ul>
  <p>Why Nayrouz? It's the Coptic New Year, the feast in September that opens the Church's calendar.</p>
  <p>We count visits with Cloudflare Web Analytics, which uses no cookies and nothing that identifies you.</p>
</footer>
</body>
</html>
"""


STRIP = re.compile(r"  <!-- church-year:.*?<!-- /church-year -->", re.DOTALL)


def hub(text: str) -> str:
    if len(STRIP.findall(text)) != 1:
        raise SystemExit("index.html needs exactly one <!-- church-year: … <!-- /church-year --> block")
    return STRIP.sub(lambda _: strip_html(), text, count=1)


def main() -> int:
    found = problems()
    for p in found:
        print("FAIL church year:", p)
    if found:
        return 1
    check = "--check" in sys.argv
    want_page, want_data = page(), data_json()
    want_hub = hub(HUB.read_text(encoding="utf-8"))
    if check:
        stale = [str(p.relative_to(SITE)) for p, want in ((PAGE, want_page), (HUB, want_hub))
                 if not p.exists() or p.read_text(encoding="utf-8") != want] + (
                     [str(DATA.relative_to(SITE))] if not DATA.exists() or DATA.read_text(encoding="utf-8") != want_data else [])
        if stale:
            print(f"church year out of date: {', '.join(stale)} (run python3 scripts/church_year.py)")
            return 1
        left = (dt.date.fromisoformat(SEASONS[-1].end) - dt.date.today()).days
        if left < WARN_DAYS:
            print(f"WARNING church year: the last season ends in {left} days; add next year's dates")
    else:
        PAGE.parent.mkdir(exist_ok=True)
        PAGE.write_text(want_page, encoding="utf-8")
        DATA.write_text(want_data, encoding="utf-8")
        HUB.write_text(want_hub, encoding="utf-8")
    print(f"church year: {len(DAYS)} days, {len(SEASONS)} seasons", "ok" if check else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
