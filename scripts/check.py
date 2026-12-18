"""The site's checks, standard library only: python3 scripts/check.py (CI runs it on every push and PR).

- every local href/src/url() is RELATIVE (the same files serve the domain root and github.io's /nayrouz-studio/
  subpath, where a root-relative /x breaks) and points at a file that exists; every #fragment, on this page or
  another, at an id that exists there
- every <img> has alt text (empty only for decoration) and a width and height
- every link to Etsy goes to the shop's own address, nayrouzstudio.etsy.com (Etsy's Share & Save credits only
  those): no www.etsy.com shop or listing links, no etsy.me short links. Etsy's own help and legal pages are fine.
- no plain-http links
- the only nayrouzstudio.com hosts named anywhere are the public ones in PUBLIC_HOSTS (the studio has private
  hosts that are never linked or named from this public repo)
- the short-link pages match scripts/links.py
- the feasts-and-fasts page and the hub's season strip match scripts/church_year.py, whose dates all check out,
  and each feast's own page matches scripts/feast_pages.py
- every page that links assets/site.css asks for the same ?v=, so one bump reaches them all
- the gift finder's catalog has each listing once, with its picture, and nothing but printables for a child
- the hub's privacy note, whenever its data-api names somewhere to send visitors' picks, names one of PUBLIC_HOSTS and
  says that names and typed words are kept
"""

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent.parent
DOMAIN = "nayrouzstudio.com"
PUBLIC_HOSTS = {DOMAIN, f"www.{DOMAIN}", f"coptic.{DOMAIN}", f"api.{DOMAIN}"}  # api: the studio's Worker (Dec 18 2026)
ETSY_SHOP_HOST = "nayrouzstudio.etsy.com"
ETSY_OWN_PAGES = ("/legal/", "/help/")  # Etsy's policies, linked from the privacy page
SKIP_DIRS = {".git", "posts", "node_modules"}
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".md", ".py", ".svg", ".toml", ".txt", ".xml", ".yml"}
# The 404 page is served at any missing path, so it alone links absolutely.
ABSOLUTE_OK = {"404.html"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str]] = []  # (attribute, value)
        self.ids: set[str] = set()
        self.imgs: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"] or "")
        if tag == "img":
            self.imgs.append(a)
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append((key, a[key] or ""))
        if tag == "meta" and (a.get("property") or "").startswith("og:") and (a.get("content") or "").startswith("http"):
            self.refs.append(("content", a["content"] or ""))


def skipped(path: Path) -> bool:
    return bool(SKIP_DIRS & set(path.relative_to(SITE).parts))


def html_files() -> list[Path]:
    return sorted(p for p in SITE.rglob("*.html") if not skipped(p))


def parse(page: Path, cache: dict[Path, Page]) -> Page:
    if page not in cache:
        cache[page] = Page()
        cache[page].feed(page.read_text())
    return cache[page]


def local_target(page: Path, path: str) -> Path:
    target = (page.parent / path).resolve()
    return target / "index.html" if target.is_dir() else target


def etsy_problem(host: str, path: str) -> bool:
    if host == ETSY_SHOP_HOST:
        return False
    if host == "etsy.me" or host.endswith(".etsy.me"):
        return True
    if host == "etsy.com" or host.endswith(".etsy.com"):
        return not path.startswith(ETSY_OWN_PAGES)
    return False


def finder_problems() -> list[str]:
    """The gift finder's catalog (scripts/catalog.py writes it; this needs no sibling repo): each listing once, with its
    picture, and nothing but printables offered for a child (the shop's apparel and keepsakes are for adults)."""
    path = SITE / "assets" / "finder" / "catalog.json"
    if not path.exists():
        return []
    errors, seen = [], set()
    for it in json.loads(path.read_text())["items"]:
        lid = it["id"]
        if lid in seen:
            errors.append(f"catalog.json: listing {lid} twice")
        seen.add(lid)
        if not (SITE / "assets" / "img" / "finder" / f"{lid}.jpg").exists():
            errors.append(f"catalog.json: listing {lid} has no assets/img/finder/{lid}.jpg")
        if "child" in it["who"] and it["kind"] != "printable":
            errors.append(f"catalog.json: listing {lid} ({it['kind']}) is offered for a child")
    return errors


def privacy_problems() -> list[str]:
    """The hub's privacy note (#privacy) names where the finder and name preview send what visitors pick (data-api).
    With an address set, it must be one of the studio's public hosts, and the note must say that names and what's typed
    are kept. Nothing is sent while it's empty. CI runs after Pages has published, so this is a check to run before
    pushing that commit, not a gate that stops one."""
    m = re.search(r'<p id="privacy" data-api="([^"]*)">(.*?)</p>', (SITE / "index.html").read_text(), re.DOTALL)
    if not m:
        return ['index.html: no <p id="privacy" data-api="..."> in the footer (assets/beacon.js reads it)']
    api, sentence = m.groups()
    if not api:
        return []
    parts = urlsplit(api)
    if parts.scheme != "https" or (parts.hostname or "") not in PUBLIC_HOSTS:
        return [f"index.html: the privacy note's data-api {api!r} is not https on a host in PUBLIC_HOSTS"]
    if not (re.search(r"\bnames?\b", sentence) and re.search(r"\btyped?\b", sentence)
            and re.search(r"\b(keep|keeps|kept|store|stores|stored)\b", sentence)):
        return ["index.html: data-api is set, but the privacy note doesn't say the names and words typed are kept"]
    return []


def main() -> int:
    errors: list[str] = []
    cache: dict[Path, Page] = {}

    for page in html_files():
        rel = page.relative_to(SITE)
        parser = parse(page, cache)
        for attr, ref in parser.refs:
            parts = urlsplit(ref)
            if parts.scheme in ("mailto", "tel"):
                continue
            if parts.scheme == "http":
                errors.append(f"{rel}: plain http link {ref}")
            if parts.scheme or parts.netloc:  # external, protocol-relative included
                if etsy_problem((parts.hostname or "").lower(), parts.path):
                    errors.append(f"{rel}: Etsy link {ref} must start with https://{ETSY_SHOP_HOST}/")
                continue
            if parts.path.startswith("/") and str(rel) not in ABSOLUTE_OK:
                errors.append(f"{rel}: {attr}={ref} is root-relative; it breaks under github.io's /nayrouz-studio/")
                continue
            target = local_target(page, parts.path) if parts.path else page
            if not target.exists():
                errors.append(f"{rel}: {attr}={ref} not found")
                continue
            if parts.fragment and target.suffix == ".html" and parts.fragment not in parse(target, cache).ids:
                errors.append(f"{rel}: {ref} has no element with id {parts.fragment!r}")
        for img in parser.imgs:
            if img.get("alt") is None:
                errors.append(f"{rel}: <img src={img.get('src')}> has no alt")
            if not (img.get("width") and img.get("height")):
                errors.append(f"{rel}: <img src={img.get('src')}> needs width and height (no layout jump)")

    for css in sorted(SITE.rglob("*.css")):
        if skipped(css):
            continue
        for ref in re.findall(r"url\(\s*[\"']?([^\"')]+)", css.read_text()):
            parts = urlsplit(ref)
            if parts.scheme or parts.netloc or ref.startswith("data:"):
                continue
            if ref.startswith("/"):
                errors.append(f"{css.relative_to(SITE)}: url({ref}) is root-relative")
            elif not (css.parent / parts.path).exists():
                errors.append(f"{css.relative_to(SITE)}: url({ref}) not found")

    host_re = re.compile(r"\b((?:[a-z0-9-]+\.)+)" + re.escape(DOMAIN) + r"\b", re.IGNORECASE)
    for path in sorted(SITE.rglob("*")):
        if path.is_file() and not skipped(path) and path.suffix in TEXT_SUFFIXES:
            for m in host_re.finditer(path.read_text(errors="replace")):
                host = m.group(0).lower()
                if host not in PUBLIC_HOSTS:
                    errors.append(f"{path.relative_to(SITE)}: names {host}, which is not a public host (PUBLIC_HOSTS)")

    if subprocess.run([sys.executable, str(SITE / "scripts" / "links.py"), "--check"]).returncode:
        errors.append("short-link pages differ from scripts/links.py")
    if subprocess.run([sys.executable, str(SITE / "scripts" / "church_year.py"), "--check"]).returncode:
        errors.append("the church year is wrong or differs from scripts/church_year.py")
    if subprocess.run([sys.executable, str(SITE / "scripts" / "feast_pages.py"), "--check"]).returncode:
        errors.append("the feast pages are wrong or differ from scripts/feast_pages.py")

    errors += finder_problems() + privacy_problems()

    versions = {page.relative_to(SITE): set(re.findall(r'site\.css\?v=(\d+)', page.read_text())) for page in html_files()}
    if len(set().union(*versions.values())) > 1:
        errors.append("pages ask for different site.css versions: " + ", ".join(
            f"{rel} v{'/'.join(sorted(v))}" for rel, v in versions.items() if v))

    for e in errors:
        print("FAIL", e)
    print(f"{len(html_files())} pages checked, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
