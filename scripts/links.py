"""The short links: nayrouzstudio.com/<name> sends a visitor on to the address in LINKS.

    python3 scripts/links.py           # writes <name>/index.html for each link
    python3 scripts/links.py --check   # fails if a page is missing or differs from what LINKS makes

GitHub Pages has no server-side redirects, so each link is a tiny page that moves on at once (a meta
refresh, location.replace for browsers that honour it first, and a plain link for anything that does
neither). These go in the Instagram bio, video captions, packaging inserts and anything printed: an address
we own, so when an Etsy or app URL changes, one line here changes and nothing printed goes stale.

Never reuse a name for a different place once it has been printed or posted; add a new one.
Shop links start with the shop's own address (nayrouzstudio.etsy.com) so Etsy's Share & Save credits them.
"""

import html
import json
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent

LINKS = {
    "shop": "https://nayrouzstudio.etsy.com/",
    "keepsakes": "https://nayrouzstudio.etsy.com/?section_id=61724018",
    "app": "https://coptic.nayrouzstudio.com/",
    "names": "https://coptic.nayrouzstudio.com/names",
    "instagram": "https://www.instagram.com/nayrouzstudio/",
}


def page(target: str) -> str:
    t = html.escape(target, quote=True)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Nayrouz Studio</title>
<link rel="canonical" href="{t}">
<meta http-equiv="refresh" content="0; url={t}">
<script>location.replace({json.dumps(target).replace("</", "<\\/")});</script>
<style>body{{margin:0;background:#151a2c;color:#f3eee2;font:17px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;text-align:center;padding:64px 16px}}a{{color:#e3b65c}}</style>
</head>
<body>
<p>Taking you to <a href="{t}">{t}</a></p>
</body>
</html>
"""


def main() -> int:
    check = "--check" in sys.argv
    bad = []
    for name, target in LINKS.items():
        path = SITE / name / "index.html"
        want = page(target)
        if check:
            if not path.exists() or path.read_text() != want:
                bad.append(name)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(want)
    if bad:
        print(f"short links out of date: {', '.join(bad)} (run python3 scripts/links.py)")
        return 1
    print("short links:", ", ".join(f"/{n}" for n in LINKS), "ok" if check else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
