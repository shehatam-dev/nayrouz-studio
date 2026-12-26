"""The Church's year on the site: the feasts-and-fasts page and the home page's ring of the year, from one table.

    python3 scripts/church_year.py           # writes coptic-calendar/index.html, its church-year.json, the embed card
                                             # other churches show (coptic-calendar/embed/), and the ring in index.html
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

SEASONS colour the home page: the season a visitor is in gives the page its `dye` (assets/studio.css), its shop button and
the line under the ring; a season that starts within LOOKAHEAD days gives the button and the line early, never the
colour. The dyes are the studio's own choice, not the Church's: Coptic services have no Western scheme of colours, so
never describe them as liturgical. Each season's start and end must be dates the table knows. A shop link uses a section
id from nayrouz-studio-shop's sections.toml, through the shop's own address (Etsy's Share & Save credits only those).

THE RING (assets/church-year.js works it out, assets/year.js draws it) steps through BEFORE and DAYS. A fast is drawn from
its first day to the day its note counts to ("N days, to Month D"), so that sentence is data too. `short` is a day's
name in a countdown ("13 days to the Nativity"); only the days worth counting to have one. COPTIC_LETTERS holds a
month's name in Coptic only once a Coptic teacher has checked it: the ring shows no unchecked spelling.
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
EMBED = SITE / "coptic-calendar" / "embed" / "index.html"
HUB = SITE / "index.html"
CHURCHES = SITE / "churches" / "index.html"
LOOK = SITE / "assets" / "studio.css"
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
# Month number: its name in Coptic letters. Kiahk is as church books spell it and as the shop's shirts print it. The other
# twelve wait for a Coptic teacher (nayrouz-studio-shop printables/family_calendar.py COPTIC_MONTHS has the drafts).
COPTIC_LETTERS = {4: "Ⲭⲟⲓⲁⲕ"}
# The page's colours, each defined in assets/studio.css as [data-dye="…"]; the first is the page's own, between seasons.
DYES = ("indigo", "water", "lent", "weld", "green", "blue", "madder")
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
    short: str = ""                # its name in the ring's countdown, or none


MAJOR, MINOR, FEAST, FAST, HOLY, SEASON = "Major feast", "Minor feast", "Feast", "Fast", "Holy Week", "Season"

DAYS = [
    Day("2027-01-06", "Paramoun of the Nativity", FAST, coptic=(4, 28), note="The last day of the Nativity Fast"),
    Day("2027-01-07", "The Nativity of Christ", MAJOR, coptic=(4, 29), short="the Nativity"),
    Day("2027-01-14", "The Circumcision", MINOR, coptic=(5, 6)),
    Day("2027-01-18", "Paramoun of Theophany", FAST, coptic=(5, 10)),
    Day("2027-01-19", "Theophany", MAJOR, coptic=(5, 11), note="The Baptism of Christ in the Jordan",
        short="Theophany"),
    Day("2027-01-21", "The Wedding at Cana", MINOR, coptic=(5, 13)),
    Day("2027-02-15", "The Entrance of the Lord into the Temple", MINOR, coptic=(6, 8)),
    Day("2027-02-22", "Jonah's Fast begins", FAST, pascha=-69, note="Three days, to February 24", short="Jonah's Fast"),
    Day("2027-02-25", "Jonah's Pascha", FEAST, pascha=-66),
    Day("2027-03-08", "Great Lent begins", FAST, pascha=-55, note="Fifty-five days, to May 1, with Holy Week",
        short="Great Lent"),
    Day("2027-04-07", "The Annunciation", MAJOR, coptic=(7, 29), short="the Annunciation"),
    Day("2027-04-24", "Lazarus Saturday", HOLY, pascha=-8),
    Day("2027-04-25", "Palm Sunday", MAJOR, pascha=-7, short="Palm Sunday"),
    Day("2027-04-29", "Covenant Thursday", MINOR, pascha=-3),
    Day("2027-04-30", "Good Friday", HOLY, pascha=-2),
    Day("2027-05-01", "Joyous Saturday", HOLY, pascha=-1),
    Day("2027-05-02", "Pascha, the Feast of the Resurrection", MAJOR, pascha=0,
        note="The Holy Fifty Days begin: no fasting until Pentecost", short="Pascha"),
    Day("2027-05-09", "Thomas Sunday", MINOR, pascha=7),
    Day("2027-06-01", "The Entry of the Lord into Egypt", MINOR, coptic=(9, 24)),
    Day("2027-06-10", "The Ascension", MAJOR, pascha=39, short="the Ascension"),
    Day("2027-06-20", "Pentecost", MAJOR, pascha=49, short="Pentecost"),
    Day("2027-06-21", "The Apostles' Fast begins", FAST, pascha=50, note="Twenty-one days, to July 11",
        short="the Apostles' Fast"),
    Day("2027-07-12", "The Feast of the Apostles Peter and Paul", FEAST, coptic=(11, 5), short="the Feast of the Apostles"),
    Day("2027-08-07", "The Fast of the Virgin Mary begins", FAST, coptic=(12, 1), note="Fifteen days, to August 21",
        short="the Fast of the Virgin Mary"),
    Day("2027-08-19", "The Transfiguration", MINOR, coptic=(12, 13)),
    Day("2027-08-22", "The Assumption of the Virgin Mary", FEAST, coptic=(12, 16), short="the Feast of the Assumption"),
    Day("2027-09-12", "Nayrouz, the Coptic New Year", FEAST, coptic=(1, 1), note="The year 1744 of the Martyrs begins",
        short="Nayrouz"),
    Day("2027-09-28", "The Feast of the Cross", FEAST, coptic=(1, 17), short="the Feast of the Cross"),
    Day("2027-11-26", "The Nativity Fast begins", FAST, coptic=(3, 16),
        note="Forty-two days, to January 6; the Nativity is on January 7, 2028", short="the Nativity Fast"),
    Day("2027-12-11", "The month of Kiahk begins", SEASON, coptic=(4, 1), note="The month of the midnight praises"),
]

# The last days of the year before that the ring can step back to: that year's Nativity Fast and Kiahk 1. Each is in EDGES.
BEFORE = [
    Day("2026-11-25", "The Nativity Fast begins", FAST, coptic=(3, 16), note="Forty-three days, to January 6"),
    Day("2026-12-10", "The month of Kiahk begins", SEASON, coptic=(4, 1), note="The month of the midnight praises"),
]

# Dates outside the page's year that a season or a line names, each checked against its Coptic date like DAYS.
EDGES = {
    "2026-11-25": (3, 16),   # the 2026 Nativity Fast begins (Hatour 16, 1743)
    "2026-12-10": (4, 1),    # Kiahk 1, 1743
    "2028-01-06": (4, 27),   # the 2027 Nativity Fast's last day (Kiahk 27, 1744)
    "2028-01-07": (4, 28),   # the Nativity, 2028: kept on January 7 (Kiahk 28 in a year after a leap year)
    "2028-01-20": (5, 11),   # Theophany, 2028: Toba 11 falls a day later, in a Gregorian leap year
}

# The days that have a page of their own (scripts/feast_pages.py writes them): the calendar links each name there.
# A slug is an address other sites link to: never change one.
PAGES = {
    "The Nativity of Christ": "coptic-christmas",
    "Theophany": "theophany",
    "Jonah's Fast begins": "jonahs-fast",
    "Great Lent begins": "great-lent",
    "Pascha, the Feast of the Resurrection": "coptic-easter",
    "Nayrouz, the Coptic New Year": "nayrouz",
}


@dataclass(frozen=True)
class Season:
    start: str
    end: str
    name: str
    line: str
    shop: tuple[str, str] | None = None   # (label, address)
    dye: str = DYES[0]                    # the home page's colour through it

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
           "at Cana on January 21.", ("Shop the feasts", FEASTS_AND_FASTS), "water"),
    Season("2027-02-22", "2027-02-25", "Jonah's Fast",
           "Three days, to February 24, for the repentance of Nineveh; Jonah's Pascha follows on February 25. "
           "Great Lent begins on March 8.", dye="lent"),
    Season("2027-03-08", "2027-05-01", "Great Lent and Holy Week",
           "Fifty-five days, to May 1: the Holy Forty Days, then Palm Sunday on April 25 and Holy Week.",
           ("Shop scripture and prayer", SCRIPTURE), "lent"),
    Season("2027-05-02", "2027-06-20", "The Holy Fifty Days",
           "Christ is risen! Pascha on May 2, the Ascension on June 10 and Pentecost on June 20.",
           ("Shop the Coptic cross", COPTIC_CROSS), "weld"),
    Season("2027-06-21", "2027-07-12", "The Apostles' Fast",
           "Twenty-one days, to July 11, from the day after Pentecost; the Feast of the Apostles Peter and Paul "
           "follows on July 12.", dye="green"),
    Season("2027-08-07", "2027-08-22", "The Fast of the Virgin Mary",
           "Fifteen days, to August 21; the Feast of the Assumption follows on August 22. The Transfiguration "
           "falls on August 19.", dye="blue"),
    Season("2027-09-12", "2027-09-28", "Nayrouz",
           "The Coptic New Year: the year 1744 of the Martyrs begins on September 12, and the Feast of the "
           "Cross follows on September 28.", ("Shop Coptic heritage", HERITAGE), "madder"),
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
    for day in [*BEFORE, *DAYS]:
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
    for day in BEFORE:
        if day.date not in EDGES or day.date >= DAYS[0].date:
            out.append(f"BEFORE {day.date} {day.name}: must be in EDGES and earlier than DAYS")
    for day in [*BEFORE, *DAYS]:
        out += words_problems(f"{day.date} {day.name}", dt.date.fromisoformat(day.date), day.note, known)
        if day.kind == FAST and day.name.endswith("begins") and not SPAN.search(day.note):
            out.append(f"{day.date} {day.name}: its note must count its days ('N days, to Month D'), which the ring draws")
    look = LOOK.read_text(encoding="utf-8")
    for dye in DYES:
        if f'[data-dye="{dye}"]' not in look:
            out.append(f"assets/studio.css has no [data-dye=\"{dye}\"]")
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
        if s.dye not in DYES:
            out.append(f"season {s.name}: {s.dye!r} is not one of DYES")
    names = {d.name for d in DAYS}
    for name in PAGES:
        if name not in names:
            out.append(f"PAGES names {name!r}, which is not a day in DAYS")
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
    """The number the calendar and feast pages ask for site.css with: the one written by hand in churches/index.html."""
    m = re.search(r'href="\.\./assets/site\.css\?v=(\d+)"', CHURCHES.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("churches/index.html links no ../assets/site.css?v=N")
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


def fast_to(day: Day) -> str | None:
    """A fast's last day, from its note's own count; the day itself for a one-day fast; None for anything else."""
    if day.kind != FAST:
        return None
    m = SPAN.search(day.note)
    return next_on_or_after(dt.date.fromisoformat(day.date), m[2], int(m[3])).isoformat() if m else day.date


def ring_data() -> dict:
    """What the ring needs, and nothing it can work out: assets/church-year.js reads this shape."""
    def compact(**fields: object) -> dict:
        return {k: v for k, v in fields.items() if v}
    return {
        "lookahead": LOOKAHEAD,
        "months": MONTHS,
        "letters": {str(m): text for m, text in COPTIC_LETTERS.items()},
        "days": [compact(date=d.date, name=d.name, kind=d.kind, note=d.note, short=d.short, to=fast_to(d))
                 for d in [*BEFORE, *DAYS]],
        "seasons": [compact(start=s.start, end=s.end, name=s.name, when=s.when, line=s.line, dye=s.dye,
                            shop={"label": s.shop[0], "href": s.shop[1]} if s.shop else None) for s in SEASONS],
    }


def ring_months() -> str:
    """The month names round the ring, each at the middle of its month (a 366-day year: half a degree at most is off)."""
    out = []
    for i, name in enumerate(MONTHS):
        middle = 30 * i + (15 if i < 12 else 3)
        small = ' class="little"' if i == 12 else ""
        out.append(f'<text x="500" y="50" transform="rotate({middle / 366 * 360:.1f} 500 500)"{small}>{name}</text>')
    return "".join(out)


def ring_json() -> str:
    """One day or season to a line, so a change to the table reads as itself in the page's diff."""
    def line(v: object) -> str:
        return json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    data = ring_data()
    head = ", ".join(f"{line(k)}: {line(data[k])}" for k in ("lookahead", "months", "letters"))
    lists = (f' {line(k)}: [\n  ' + ",\n  ".join(line(v) for v in data[k]) + "\n ]" for k in ("days", "seasons"))
    return "{" + head + ",\n" + ",\n".join(lists) + "}"


def ring_html() -> str:
    return f"""      <!-- church-year: written by scripts/church_year.py from its table; edit there and run it. assets/year.js weaves the
           ring and turns it to today. Without script it stays as written here: the months, and a link to the calendar. -->
      <section id="season" class="year" aria-labelledby="season-title">
        <div class="ring">
          <svg class="ring-cloth" viewBox="0 0 1000 1000" aria-hidden="true"><circle class="ring-ground" cx="500" cy="500" r="375"/><path class="ring-plain"/><path class="ring-fast"/><path class="ring-now"/><path class="ring-feast"/><g class="ring-months">{ring_months()}</g></svg>
          <svg class="ring-pointer" viewBox="0 0 1000 1000" aria-hidden="true"><path d="M500 60V204"/><path d="M500 204l11 22-11 22-11-22z"/></svg>
          <div class="ring-words">
            <p class="ring-letters" lang="cop" hidden></p>
            <p class="ring-date">{YEAR}</p>
            <p class="ring-when" hidden></p>
            <h2 class="ring-name" id="season-title">Coptic feasts and fasts</h2>
            <p class="ring-line">The Church's year</p>
          </div>
        </div>
        <div class="ring-steps" role="group" aria-label="Step through the Church's year">
          <button type="button" class="step" data-step="-1" hidden>Previous</button>
          <button type="button" class="step" data-step="0" hidden>Today</button>
          <button type="button" class="step" data-step="1" aria-label="Next feast or fast" hidden>Next<span class="wide"> feast or fast</span></button>
          <a href="coptic-calendar/">See the whole year</a>
        </div>
        <p class="year-about" id="season-line">The major feasts and fasts of {YEAR}, with their Coptic dates.</p>
        <script type="application/json" id="seasons">
{ring_json()}
        </script>
      </section>
      <!-- /church-year -->"""


def dye_html() -> str:
    """The season's colour, set in the <head> so the page is never painted in the wrong one first (year.js does the rest)."""
    dyes = json.dumps([[s.start, s.end, s.dye] for s in SEASONS])
    return f"""<!-- church-dye: the season's colour, written by scripts/church_year.py -->
<script>
(function () {{
  var d = new Date(), t = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  {dyes}.forEach(function (s) {{ if (s[0] <= t && t <= s[1]) document.documentElement.setAttribute("data-dye", s[2]); }});
}})();
</script>
<!-- /church-dye -->"""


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
        # A space between the cell's spans: the layout separates them, but without one a page's text (search
        # results, copy and paste) runs them together as "Jonah's Fast beginsFast".
        note = f' <span class="day-note">{e(day.note)}</span>' if day.note else ""
        name = (f'<a href="{PAGES[day.name]}/">{e(day.name)}</a>' if day.name in PAGES else e(day.name))
        rows.append(f'        <tr role="row" class="kind-{day.kind.split()[0].lower()}">'
                    f'<td role="cell" class="when"><time datetime="{day.date}">{d.strftime("%a, %b")} {d.day}</time></td>'
                    f'<th scope="row" role="rowheader"><span class="day-name">{name}</span> '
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
    <p class="note">Fixed feasts follow the Coptic calendar; Pascha and the days that hang on it follow the Church's reckoning of Pascha. We checked the major and minor feasts and the fasts against the <a href="https://www.copticchurch.net/calendar/feasts/{YEAR}">Coptic Orthodox Church Network's {YEAR} list</a>; the other days, like the Paramoun and Nayrouz, are worked out from the Coptic calendar. If you find one that differs from your church's calendar, please <a href="mailto:hello@nayrouzstudio.com?subject=Coptic%20calendar%20{YEAR}">tell us</a>.</p>
    <p class="note">For your church's website: a <a href="../churches/#calendar">small calendar card</a> that shows the season and today's Coptic date, and changes by itself every day.</p>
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


def embed() -> str:
    """The card other churches put on their own websites in an iframe (churches/ gives the snippet).

    It shows today's Coptic date, the season now (or the next one within LOOKAHEAD days), or else the next day in
    the table, all picked in the visitor's browser like the home page's ring. Without script it is a plain link to the
    calendar. Self-contained on purpose (its own styles, no site.css, no beacon): it lives inside someone else's
    page. The card is a div, and body and html have no background at all, so the corners outside its radius
    show the host page (a background on body would spread to the whole canvas). It sets no color-scheme: a
    host page that declares `color-scheme: dark` can still make Chromium paint a few light pixels at the
    corners, which is accepted. `?theme=light` gives a white card. noindex and no canonical: it's a fragment.
    The words a visitor sees without a match (past the table's end, or without script) name no year, so they
    never go stale. The snippet on churches/ gives it 290 px: keep the longest season inside that at 300 px wide."""
    data = {"lookahead": LOOKAHEAD, "months": MONTHS,
            "days": [{"date": d.date, "name": d.name} for d in DAYS],
            "seasons": [{"start": s.start, "end": s.end, "name": s.name, "when": s.when, "line": s.line}
                        for s in SEASONS]}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<!-- Written by scripts/church_year.py: edit the table there and run it, never this file. -->
<title>The Coptic Church's year · Nayrouz Studio</title>
<script>if (/[?&]theme=light(&|$)/.test(location.search)) document.documentElement.className = "light";</script>
<style>
@font-face {{ font-family: "NS Cinzel"; src: url("../../assets/fonts/Cinzel.woff2") format("woff2"); font-weight: 400 900; font-display: swap; }}
@font-face {{ font-family: "NS Cormorant"; src: url("../../assets/fonts/Cormorant-Italic.woff2") format("woff2"); font-weight: 300 700; font-style: italic; font-display: swap; }}
:root {{ --bg: #151a2c; --text: #f3eee2; --mid: #c4c6d2; --gold: #e3b65c; --line: rgba(227, 182, 92, 0.45); }}
:root.light {{ --bg: #ffffff; --text: #151a2c; --mid: #3f4459; --gold: #7d5a12; --line: rgba(125, 90, 18, 0.45); }}
html, body {{ margin: 0; height: 100%; background: none; }}
body {{ font: 15px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", sans-serif; -webkit-text-size-adjust: 100%; }}
.card {{ box-sizing: border-box; min-height: 100%; display: flex; flex-direction: column; gap: 4px; padding: 14px 18px;
  background: var(--bg); color: var(--text); border: 1px solid var(--line); border-radius: 14px; }}
p, h1 {{ margin: 0; }}
.kicker {{ font-family: "NS Cormorant", Georgia, serif; font-style: italic; color: var(--gold); font-size: 1.15rem; }}
.today {{ color: var(--mid); font-size: 0.9rem; }}
h1 {{ font-family: "NS Cinzel", Georgia, serif; font-weight: 700; font-size: 1.25rem; letter-spacing: 0.03em; line-height: 1.25; margin-top: 2px; }}
.line {{ color: var(--mid); font-size: 0.92rem; }}
.foot {{ margin-top: auto; padding-top: 8px; font-size: 0.85rem; color: var(--mid); }}
a {{ color: var(--gold); }}
[hidden] {{ display: none; }}
</style>
</head>
<body>
<div class="card">
<p class="kicker" id="kicker">The Coptic Church's year</p>
<p class="today" id="today" hidden></p>
<h1 id="name">Coptic feasts and fasts</h1>
<p class="line" id="line">The Church's feasts and fasts, with their Coptic dates.</p>
<p class="foot"><a href="../" target="_blank" rel="noopener">The whole year</a> · <a href="../../" target="_blank" rel="noopener">Nayrouz Studio</a></p>
</div>
<script type="application/json" id="data">{blob}</script>
<script>
(function () {{
  "use strict";
  var data;
  try {{ data = JSON.parse(document.getElementById("data").textContent); }} catch (e) {{ return; }}
  function iso(y, m, d) {{ return y + "-" + String(m).padStart(2, "0") + "-" + String(d).padStart(2, "0"); }}
  var now = new Date();
  var y = now.getFullYear(), m = now.getMonth() + 1, d = now.getDate();
  var today = iso(y, m, d);
  var later = new Date(y, m - 1, d + data.lookahead);
  var soon = iso(later.getFullYear(), later.getMonth() + 1, later.getDate());
  // The Coptic date, as scripts/church_year.py's to_coptic(): 1 Tout is September 11, or the 12th when the next
  // Gregorian year is a leap year; twelve months of 30 days, then Nasie.
  function leap(g) {{ return g % 4 === 0 && (g % 100 !== 0 || g % 400 === 0); }}
  function tout1(cy) {{ var g = cy + 283; return Date.UTC(g, 8, leap(g + 1) ? 12 : 11); }}
  var t = Date.UTC(y, m - 1, d);
  var cy = t >= tout1(y - 283) ? y - 283 : y - 284;
  var n = Math.round((t - tout1(cy)) / 86400000);
  var todayEl = document.getElementById("today");
  todayEl.textContent = "Today is " + data.months[Math.floor(n / 30)] + " " + (n % 30 + 1) + ", " + cy + " A.M.";
  todayEl.hidden = false;
  // In order: the season we're in; a day in the table that is today; whichever comes first of the next day in the
  // table and a season starting within the lookahead (the season when they're the same day, as a fast's first day is).
  var months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"];
  function md(iso) {{ return months[Number(iso.slice(5, 7)) - 1] + " " + Number(iso.slice(8, 10)); }}
  var kicker = "", name = "", line = "";
  data.seasons.forEach(function (s) {{
    if (!name && s.start <= today && today <= s.end) {{ kicker = "This season · " + s.when; name = s.name; line = s.line; }}
  }});
  data.days.forEach(function (day) {{
    if (!name && day.date === today) {{ kicker = "Today · " + md(day.date); name = day.name; }}
  }});
  var next = null, coming = null;
  data.days.forEach(function (day) {{ if (!next && today < day.date) next = day; }});
  data.seasons.forEach(function (s) {{ if (!coming && today < s.start && s.start <= soon) coming = s; }});
  if (!name && coming && (!next || coming.start <= next.date)) {{
    kicker = "Coming up · " + coming.when; name = coming.name; line = coming.line;
  }} else if (!name && next) {{
    kicker = "Next · " + md(next.date); name = next.name;
  }}
  if (!name) return;
  document.getElementById("kicker").textContent = kicker;
  document.getElementById("name").textContent = name;
  var lineEl = document.getElementById("line");
  lineEl.textContent = line;
  lineEl.hidden = !line;
}})();
</script>
</body>
</html>
"""


RING = re.compile(r"      <!-- church-year:.*?<!-- /church-year -->", re.DOTALL)
DYE = re.compile(r"<!-- church-dye:.*?<!-- /church-dye -->", re.DOTALL)


def hub(text: str) -> str:
    for block, name in ((RING, "church-year"), (DYE, "church-dye")):
        if len(block.findall(text)) != 1:
            raise SystemExit(f"index.html needs exactly one <!-- {name}: … <!-- /{name} --> block")
    return DYE.sub(lambda _: dye_html(), RING.sub(lambda _: ring_html(), text, count=1), count=1)


def main() -> int:
    found = problems()
    for p in found:
        print("FAIL church year:", p)
    if found:
        return 1
    check = "--check" in sys.argv
    want_page, want_data, want_embed = page(), data_json(), embed()
    want_hub = hub(HUB.read_text(encoding="utf-8"))
    if check:
        stale = [str(p.relative_to(SITE)) for p, want in ((PAGE, want_page), (HUB, want_hub), (EMBED, want_embed))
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
        EMBED.parent.mkdir(exist_ok=True)
        EMBED.write_text(want_embed, encoding="utf-8")
        HUB.write_text(want_hub, encoding="utf-8")
    print(f"church year: {len(DAYS)} days, {len(SEASONS)} seasons", "ok" if check else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
