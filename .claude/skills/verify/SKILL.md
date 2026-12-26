---
name: verify
description: Serve the site locally and look at it at phone and desktop width to verify a page or style change.
---

# Verify the site

1. `python3 scripts/check.py` must pass first, and `node --test scripts/church-year.test.mjs` for the home page's ring.
2. Serve the repo: `python3 -m http.server 8765 --bind 127.0.0.1` from the repo root (run in the background).
3. In the Playwright browser, open http://127.0.0.1:8765/ and take a full-page screenshot at **390×844**
   (phone) and at **1280×900** (desktop). Add a fresh `?v=` to the page URL after a CSS change, because the
   browser caches the stylesheets.
4. On the home page look for: the ring turned to today's Coptic date, its words clear of the weave, and Previous / Next
   changing the date, the page's colour and the shop button together; the five shop tiles with no stretched photo or white
   edge round a cutout; the gift finder's results beside its sentence (under it on a phone); a long name (Philopateer)
   shrinking to fit, large and on the ornament; the prayers switching without the card changing height; "Play the example"
   ending on all six sentences; no sideways scroll at 320, 390, 768 and 1000 px.
   On For Churches, in both languages: the phone's language buttons changing its words, the copy buttons, the Arabic page
   mirrored with its menu button clear of the studio's name. On the calendar: each day's Coptic date in one column, and on a
   phone in line under the day. In headless Chrome, take the Arabic page's picture at its full height with
   `captureBeyondViewport` off: with it on, a right-to-left page comes out shifted sideways though the page is right.
   A visitor's picks are sent to the live Worker only from nayrouzstudio.com (it refuses other origins), so trying the
   finder and the name box locally records nothing.
5. Open one short link (http://127.0.0.1:8765/app/) and confirm it moves on to its target.
6. Read the console for errors, then close the browser and stop the server.

To check the github.io subpath, serve the repo's parent directory instead and open
http://127.0.0.1:8765/nayrouz-studio-site/. Every asset must still load, because the URLs are relative.
