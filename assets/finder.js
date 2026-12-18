// The hub's gift finder (#gifts): a few taps (who it's for, the occasion, what kind of thing, a budget) pick listings
// from assets/finder/catalog.json, which scripts/catalog.py writes from its hand-written table. Everything here runs
// in the visitor's browser; the typed question below the chips shows only when the studio's Worker is set (beacon.js).
//
// The chips' keys are catalog.py's: who (me, godparent, servant, deacon-mom, couple, baby-family, child, friend),
// when (christmas, baptism, wedding, lent-easter, nayrouz, thanks; a listing may also say anytime), kind
// (apparel, mug, keepsake, home, printable) and budget (under-25, 25-40, over-40, by the lowest price offered).
import { API, ask, log } from './beacon.js';

const SHOP = 'https://nayrouzstudio.etsy.com/listing/';
const MAX = 8; // two full rows on a wide screen, four on a phone
// An "anytime" listing also answers these occasions, after the listings made for them. Never a baptism or a wedding:
// a scripture tee is no wedding present.
const ANYTIME_OK = new Set(['christmas', 'lent-easter', 'nayrouz', 'thanks']);
const BUDGET = {
  'under-25': (c) => c < 2500,
  '25-40': (c) => c >= 2500 && c <= 4000,
  'over-40': (c) => c > 4000,
};

const root = document.getElementById('gifts');
const results = root.querySelector('.finder-results');
const status = root.querySelector('.finder-status');
const narrowCount = root.querySelector('.narrow-count');
const sel = { who: null, when: null, kind: null, budget: null };
let items = [];
let shownBy = 'chips';
let logTimer = 0;

function rank(s) {
  const scored = [];
  items.forEach((it, i) => {
    if (s.who && !it.who.includes(s.who)) return;
    if (s.kind && it.kind !== s.kind) return;
    if (s.budget && !BUDGET[s.budget](it.cents)) return;
    let score = 0;
    if (s.when) {
      if (it.when.includes(s.when)) score = 2;
      else if (ANYTIME_OK.has(s.when) && it.when.includes('anytime')) score = 1;
      else return;
    }
    scored.push([score, i, it]);
  });
  scored.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  const groups = new Set();
  const out = [];
  for (const [, , it] of scored) {
    if (it.group) {
      if (groups.has(it.group)) continue;
      groups.add(it.group);
    }
    out.push(it);
    if (out.length === MAX) break;
  }
  return out;
}

// Everything picked, then with the budget let go, then the kind, then the occasion: the closest there is.
function pick() {
  const tries = [sel, { ...sel, budget: null }, { ...sel, budget: null, kind: null }, { ...sel, budget: null, kind: null, when: null }];
  for (let i = 0; i < tries.length; i++) {
    const list = rank(tries[i]);
    if (list.length) return { list, relaxed: i > 0 };
  }
  return { list: [], relaxed: true };
}

function dollars(c) {
  return '$' + (c % 100 ? (c / 100).toFixed(2) : String(c / 100));
}

function card(it) {
  const li = document.createElement('li');
  const a = document.createElement('a');
  a.href = SHOP + it.id;
  a.dataset.id = String(it.id);
  const img = document.createElement('img');
  img.src = 'assets/img/finder/' + it.id + '.jpg';
  img.width = 400;
  img.height = 400;
  img.loading = 'lazy';
  img.alt = ''; // the name and line below say what it is; Etsy's photo descriptions run to 40 words a card
  const name = document.createElement('span');
  name.className = 'name';
  name.textContent = it.name;
  const what = document.createElement('span');
  what.className = 'what';
  what.textContent = it.what;
  const price = document.createElement('span');
  price.className = 'price';
  price.textContent = it.cents === it.cents_max ? dollars(it.cents) : 'From ' + dollars(it.cents);
  a.append(img, name, what, price);
  li.append(a);
  return li;
}

function show(list, line) {
  results.replaceChildren(...list.map(card));
  status.textContent = line;
}

function update() {
  shownBy = 'chips';
  clearTimeout(logTimer);
  const folded = [sel.kind, sel.budget].filter(Boolean).length;
  narrowCount.textContent = folded ? ` (${folded} chosen)` : '';
  if (!Object.values(sel).some(Boolean)) {
    show([], 'Pick who it’s for, or the occasion, to see ideas.');
    return;
  }
  const { list, relaxed } = pick();
  const n = `${list.length} ${list.length === 1 ? 'idea' : 'ideas'}`;
  show(list, relaxed ? `Nothing matches all of that, so here are the closest: ${n}.` : `${n}.`);
  // Logged once the picking settles, not on every tap.
  logTimer = setTimeout(() => log({ t: 'finder', sel: { ...sel }, shown: list.map((it) => it.id), relaxed }), 1500);
}

root.querySelectorAll('.chips').forEach((group) => {
  const key = group.dataset.key;
  group.addEventListener('click', (e) => {
    const chip = e.target.closest('button[data-value]');
    if (!chip) return;
    const on = chip.getAttribute('aria-pressed') !== 'true';
    group.querySelectorAll('button[data-value]').forEach((b) => b.setAttribute('aria-pressed', 'false'));
    chip.setAttribute('aria-pressed', String(on));
    sel[key] = on ? chip.dataset.value : null;
    update();
  });
});

results.addEventListener('click', (e) => {
  const a = e.target.closest('a[data-id]');
  if (a) log({ t: 'click', id: Number(a.dataset.id), from: shownBy === 'ask' ? 'ask' : 'finder' });
});

// The typed question: only with the Worker, which reads it against this same catalog and answers with listing ids.
// Its words are never shown: only listings from the catalog, so a model can't put a claim about the faith on the page.
const form = root.querySelector('.ask');
if (API && form) {
  form.hidden = false;
  const input = form.querySelector('input');
  const button = form.querySelector('button');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (q.length < 3) return;
    button.disabled = true;
    status.textContent = 'Looking…';
    try {
      const { ids } = await ask('/find', { q, sel: { ...sel } }); // the box's maxlength keeps it to 200
      const byId = new Map(items.map((it) => [it.id, it]));
      // One listing per design, as the chips show them (the model may offer a tee and its hoodie both).
      const groups = new Set();
      const list = (Array.isArray(ids) ? ids : []).map((id) => byId.get(id)).filter(Boolean)
        .filter((it) => !it.group || (!groups.has(it.group) && groups.add(it.group)))
        .slice(0, MAX);
      shownBy = 'ask';
      show(list, list.length ? 'Here’s what fits best.' : 'We don’t have that yet. Tell us what you were looking for at hello@nayrouzstudio.com.');
    } catch (err) {
      status.textContent = 'That didn’t go through. The choices above still work.';
    } finally {
      button.disabled = false;
    }
  });
}

fetch('assets/finder/catalog.json')
  .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
  .then((data) => {
    items = data.items;
    root.hidden = false;
    document.getElementById('jump-gifts').hidden = false;
    update();
    // Live only after the first fill, so a screen reader isn't told the prompt unasked at page load.
    status.setAttribute('aria-live', 'polite');
  })
  .catch(() => {
    // Without the catalog the section stays hidden, as it does without script.
  });
