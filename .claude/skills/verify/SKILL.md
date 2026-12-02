---
name: verify
description: Serve the site locally and look at it at phone and desktop width to verify a page or style change.
---

# Verify the site

1. `python3 scripts/check.py` must pass first.
2. Serve the repo: `python3 -m http.server 8765 --bind 127.0.0.1` from the repo root (run in the background).
3. In the Playwright browser, open http://127.0.0.1:8765/ and take a full-page screenshot at **390×844**
   (phone) and at **1280×900** (desktop). Add a fresh `?v=` to the page URL after a CSS change, because the
   browser caches `site.css`.
4. Look for: the masthead's cross, wordmark and gold rule; the six product tiles square, with no stretched
   photo; the status pills ("Free app", "In a pilot") hugging their text; no background seam down the page;
   the footer links wrapping cleanly at phone width.
5. Open one short link (http://127.0.0.1:8765/app/) and confirm it moves on to its target.
6. Read the console for errors, then close the browser and stop the server.

To check the github.io subpath, serve the repo's parent directory instead and open
http://127.0.0.1:8765/nayrouz-studio-site/. Every asset must still load, because the URLs are relative.
