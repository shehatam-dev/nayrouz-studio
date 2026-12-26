"""The gift finder's catalog: assets/finder/catalog.json and a square picture per listing in assets/img/finder/.

    python3 scripts/catalog.py           # needs Pillow (as make-images.py does) and the network: Etsy's pictures
    python3 scripts/catalog.py --check                                    # standard library: the table vs the backup

FINDER below is the whole of what the finder knows, written by hand: which live listings it offers, a short name and
line for each (Etsy titles are written for search, not for reading), and who and what occasion it suits. The rest
comes from nayrouz-studio-shop's newest Etsy backup (Run workflow -> backup there): the lowest price a buyer can
pick, and the listing's first photo, the one Etsy itself shows first.

Rules the table keeps:
- **Only live listings**, as on the hub. A row the newest backup calls inactive, sold out, expired or removed fails
  the script: take it off. One it still calls a draft only warns, since a backup can be a day behind a publish (the
  wedding and baptism ornaments went live after the Dec 15 one). An active listing with no row warns too, so a new
  listing isn't forgotten.
- **Apparel is adults only** (the shop's rule), so `child` is offered printables alone, and nothing worn or hung is
  tagged for a child. The baptism ornament is decoration for the family (`baby-family`), never a gift "for" the baby.
- **No saint is named** on a keepsake, so the lines say whose name goes on it, never whom it honours.
- **A listing is offered by its own id**: the page builds https://nayrouzstudio.etsy.com/listing/<id> itself, so
  every link starts with the shop's address (Share & Save) and nothing in the JSON is a URL.
- `group` folds listings that are one design in several garments into one result (the first row of the group,
  which is put first on purpose), so six results aren't three shirts.
- `who` and `when` keys are the page's choices (index.html says what each one reads as; check.py holds the two together). `anytime` items also
  answer Christmas, Lent and Easter, Nayrouz and thank-you gifts (after exact matches), never baptism or a wedding.
"""

import json
import subprocess
import sys
from io import BytesIO
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
SHOP = SITE.parent / "nayrouz-studio-shop"
OUT = SITE / "assets" / "finder" / "catalog.json"
IMG = SITE / "assets" / "img" / "finder"
SIDE = 400

WHO = {"me", "godparent", "servant", "deacon-mom", "couple", "baby-family", "child", "friend"}
WHEN = {"christmas", "baptism", "wedding", "lent-easter", "nayrouz", "thanks", "anytime"}
KIND = {"apparel", "mug", "keepsake", "home", "printable"}
ADULT_ONLY = {"apparel", "mug", "home", "keepsake"}

# listing id: (name, what, kind, who, when, group)
FINDER: dict[int, tuple[str, str, str, list[str], list[str], str | None]] = {
    # Keepsakes: made to order with a name in Coptic letters (the name preview below the finder shows it).
    4628041708: ("Coptic Name Ornament", "Any name in Coptic letters", "keepsake",
                 ["me", "friend", "baby-family", "godparent"], ["christmas", "baptism", "anytime"], None),
    4628030819: ("Coptic Name Print", "An 8×10 print of a name in Coptic", "keepsake",
                 ["me", "friend", "baby-family"], ["baptism", "christmas", "anytime"], None),
    4639103581: ("Baptism Ornament", "The name in Coptic, under a dove, with the date", "keepsake",
                 ["baby-family"], ["baptism"], None),
    4639103235: ("Wedding Ornament", "Both names in Coptic, with the date", "keepsake",
                 ["couple"], ["wedding", "christmas"], None),
    # Godparents and deacon moms.
    4634725935: ("Proud Eshbeen", "For the godfather, in Arabic", "apparel",
                 ["godparent"], ["baptism", "christmas", "anytime"], None),
    4634726199: ("Proud Eshbeena", "For the godmother, in Arabic", "apparel",
                 ["godparent"], ["baptism", "christmas", "anytime"], None),
    4634615891: ("Proud Eshbeen Mug", "For the godfather's coffee", "mug",
                 ["godparent"], ["baptism", "christmas", "anytime"], None),
    4634620372: ("Proud Eshbeena Mug", "For the godmother's coffee", "mug",
                 ["godparent"], ["baptism", "christmas", "anytime"], None),
    4634730220: ("Proud Deacon Mom", "Tee or sweatshirt", "apparel",
                 ["deacon-mom"], ["christmas", "anytime"], "deacon-mom"),
    4637056965: ("Proud Deacon Mom", "Long sleeve", "apparel",
                 ["deacon-mom"], ["christmas", "anytime"], "deacon-mom"),
    4634616135: ("Proud Deacon Mom Mug", "For her morning coffee", "mug",
                 ["deacon-mom"], ["christmas", "anytime"], None),
    # Sunday school servants.
    4623948272: ("Sunday School Servant", "Tee, long sleeve, sweatshirt or hoodie", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], None),
    4623941227: ("Sunday School Servant Seal", "The seal design, any garment", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], None),
    4623921293: ("Servant Shirt with Your Church", "Your church's name on it", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-church"),
    4623921521: ("Servant Shirt with Your Church", "Long sleeve, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-church"),
    4623921411: ("Servant Shirt with Your Church", "Sweatshirt, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-church"),
    4623928418: ("Servant Shirt with Your Church", "Hoodie, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-church"),
    4623909555: ("Servant Seal with Your Church", "Your church's name on the seal", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-seal-church"),
    4623915986: ("Servant Seal with Your Church", "Long sleeve, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-seal-church"),
    4623916170: ("Servant Seal with Your Church", "Sweatshirt, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-seal-church"),
    4623909661: ("Servant Seal with Your Church", "Hoodie, your church's name", "apparel",
                 ["servant"], ["thanks", "christmas", "anytime"], "servant-seal-church"),
    # Kiahk and the Nativity.
    4605783438: ("Kiahk Tasbeha Crew", "Tee", "apparel",
                 ["me", "friend", "servant"], ["christmas"], "kiahk-crew"),
    4605780788: ("Kiahk Tasbeha Crew", "Sweatshirt", "apparel",
                 ["me", "friend", "servant"], ["christmas"], "kiahk-crew"),
    4619708338: ("Kiahk Tasbeha Crew", "Long sleeve or hoodie", "apparel",
                 ["me", "friend", "servant"], ["christmas"], "kiahk-crew"),
    4623914239: ("Midnight Praises Mug", "Fuel for the Kiahk Tasbeha", "mug",
                 ["me", "friend", "servant"], ["christmas"], None),
    4605779506: ("O Come Let Us Adore Him", "Tee", "apparel",
                 ["me", "friend"], ["christmas"], "o-come"),
    4605763471: ("O Come Let Us Adore Him", "Sweatshirt", "apparel",
                 ["me", "friend"], ["christmas"], "o-come"),
    # Pope Shenouda's words.
    4614167443: ("God Is With Us", "Pope Shenouda III's words", "apparel",
                 ["me", "friend"], ["anytime"], None),
    4614128909: ("Rabbena Mawgood", "Pope Shenouda's words, in Arabic", "apparel",
                 ["me", "friend"], ["anytime"], None),
    4634873727: ("Pope Shenouda III", "A memorial seal, with his years", "apparel",
                 ["me", "friend"], ["anytime"], None),
    4635348509: ("God Is With Us Mug", "Pope Shenouda III's words", "mug",
                 ["me", "friend", "godparent", "servant"], ["anytime"], None),
    4635348721: ("Rabbena Mawgood Mug", "Pope Shenouda's words, in Arabic", "mug",
                 ["me", "friend", "godparent", "servant"], ["anytime"], None),
    # The Coptic cross and heritage.
    4605763001: ("Coptic Cross", "Tee, front and back", "apparel",
                 ["me", "friend"], ["anytime"], "coptic-cross"),
    4617643238: ("Coptic Cross", "Long sleeve, sweatshirt or hoodie", "apparel",
                 ["me", "friend"], ["anytime"], "coptic-cross"),
    4605762033: ("Embroidered Coptic Cross", "Hoodie", "apparel",
                 ["me", "friend"], ["anytime", "christmas"], None),
    4640160379: ("Coptic Cross Blanket", "A woven throw", "home",
                 ["me", "friend", "couple"], ["anytime", "christmas", "wedding"], None),
    4623909775: ("Coptic Cross Tote", "For your Agpeya and Psalmody", "home",
                 ["me", "friend", "servant"], ["anytime"], None),
    4609023303: ("Church of the Martyrs", "Anno Martyrum, from A.D. 284", "apparel",
                 ["me", "friend"], ["nayrouz", "anytime"], None),
    4616639341: ("Nayrouz Dates", "The Coptic New Year", "apparel",
                 ["me", "friend"], ["nayrouz"], None),
    4634726431: ("Church of Alexandria", "Tee, long sleeve, sweatshirt or hoodie", "apparel",
                 ["me", "friend"], ["anytime", "nayrouz"], None),
    4616639225: ("Coptic Monogram", "Jesus Christ, in Coptic letters", "apparel",
                 ["me", "friend"], ["anytime", "lent-easter"], None),
    4605760727: ("Coptic Alphabet", "For the Coptic learner", "apparel",
                 ["me", "friend", "servant"], ["anytime"], None),
    4605764427: ("Powered by Ful", "For the fasting days", "apparel",
                 ["me", "friend"], ["lent-easter", "christmas", "anytime"], None),
    # Scripture and prayer.
    4605757463: ("Kyrie Eleison", "Tee", "apparel",
                 ["me", "friend"], ["anytime", "lent-easter"], "kyrie"),
    4636360684: ("Kyrie Eleison", "Long sleeve", "apparel",
                 ["me", "friend"], ["anytime", "lent-easter"], "kyrie"),
    4612865136: ("Take Up the Cross", "Mark 10:21", "apparel",
                 ["me", "friend"], ["lent-easter", "anytime"], None),
    4612865402: ("King of Kings", "Lord of lords, Revelation 19:16", "apparel",
                 ["me", "friend"], ["lent-easter", "anytime"], None),
    4605758407: ("Pray Without Ceasing", "1 Thessalonians 5:17", "apparel",
                 ["me", "friend"], ["lent-easter", "anytime"], None),
    4605759707: ("Be Still and Know", "Psalm 46:10", "apparel",
                 ["me", "friend"], ["anytime"], None),
    4609044264: ("Persecuted, Not Forsaken", "2 Corinthians 4:9", "apparel",
                 ["me", "friend"], ["anytime"], None),
    4612865498: ("Woe Unto Them", "Isaiah 5:20", "apparel",
                 ["me"], ["anytime"], None),
    # Printables for little ones (instant PDFs).
    4604250302: ("Nativity Fast Countdown", "A printable for ages 3–7", "printable",
                 ["child"], ["christmas"], None),
    4605127312: ("My Coptic Alphabet", "32 letter cards, ages 3–8", "printable",
                 ["child", "servant"], ["anytime"], None),
    4604232127: ("Egyptian Arabic First Words", "60 picture cards, ages 2–6", "printable",
                 ["child"], ["anytime"], None),
}


def newest_backup() -> dict:
    files = sorted((SHOP / "backup").rglob("etsy-*.json"), key=lambda p: p.name.split("-")[-1])
    if not files:
        sys.exit(f"no Etsy backup under {SHOP / 'backup'}")
    print(f"backup: {files[-1].relative_to(SHOP)}")
    return {e["listing"]["listing_id"]: e for e in json.loads(files[-1].read_text())["listings"]}


def problems(backup: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    for lid, (name, what, kind, who, when, _group) in FINDER.items():
        if lid not in backup:
            errors.append(f"{lid} {name}: not in the backup")
        elif backup[lid]["listing"]["state"] == "draft":
            warnings.append(f"{lid} {name}: the backup says draft (published since?)")
        elif backup[lid]["listing"]["state"] != "active":
            errors.append(f"{lid} {name}: the backup says {backup[lid]['listing']['state']}: take it off FINDER")
        elif not backup[lid]["images"]:
            errors.append(f"{lid} {name}: no photo in the backup")
        if kind not in KIND or not set(who) <= WHO or not set(when) <= WHEN or not who or not when:
            errors.append(f"{lid} {name}: an unknown or empty kind/who/when")
        if "child" in who and kind in ADULT_ONLY:
            errors.append(f"{lid} {name}: a {kind} offered for a child (apparel and keepsakes are for adults)")
        if len(name) > 32 or len(what) > 48:
            errors.append(f"{lid} {name}: name over 32 or line over 48 characters")
    for lid, e in backup.items():
        if e["listing"]["state"] == "active" and lid not in FINDER:
            warnings.append(f"{lid} {e['listing']['title'][:60]}: active but not in FINDER")
    return errors, warnings


def prices(entry: dict) -> tuple[int, int]:
    """The lowest and highest price a buyer can pick, in cents."""
    offers = [o["price"] for p in entry["inventory"]["products"] if not p.get("is_deleted")
              for o in p["offerings"] if o.get("is_enabled") and not o.get("is_deleted")]
    cents = [round(o["amount"] * 100 / o["divisor"]) for o in offers] or [
        round(entry["listing"]["price"]["amount"] * 100 / entry["listing"]["price"]["divisor"])]
    return min(cents), max(cents)


def picture(entry: dict, lid: int) -> None:
    from PIL import Image  # only when writing

    lead = min(entry["images"], key=lambda i: i["rank"])
    # curl, not urllib: the python.org Python that has Pillow here has no certificate store of its own.
    data = subprocess.run(["curl", "-sSfL", "--max-time", "30", lead["url_570xN"]], check=True, capture_output=True).stdout
    img = Image.open(BytesIO(data)).convert("RGB")
    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2, (img.width + side) // 2, (img.height + side) // 2))
    img.resize((SIDE, SIDE), Image.LANCZOS).save(IMG / f"{lid}.jpg", quality=80, optimize=True, progressive=True)


def main() -> int:
    backup = newest_backup()
    errors, warnings = problems(backup)
    for w in warnings:
        print("WARN", w)
    for e in errors:
        print("FAIL", e)
    if errors or "--check" in sys.argv:
        return 1 if errors else 0
    IMG.mkdir(parents=True, exist_ok=True)
    items = []
    for lid, (name, what, kind, who, when, group) in FINDER.items():
        # The cards' pictures are decorative (alt=""): the name and line under each say what it is.
        picture(backup[lid], lid)
        low, high = prices(backup[lid])
        items.append({"id": lid, "name": name, "what": what, "kind": kind, "who": who, "when": when, "group": group,
                      "cents": low, "cents_max": high})
    for stale in IMG.glob("*.jpg"):
        if stale.stem not in {str(lid) for lid in FINDER}:
            stale.unlink()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"version": 1, "items": items}, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(SITE)} ({len(items)} listings) and {IMG.relative_to(SITE)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
