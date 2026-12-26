// The home page's gift finder (#gifts): a sentence to finish (who it's for, the occasion) and, folded below it, what kind of
// thing and a budget, pick listings from assets/finder/catalog.json, which scripts/catalog.py writes from its hand-written
// table. Everything here runs in the visitor's browser; the typed question shows only when the studio's Worker is set
// (beacon.js). The sentence opens on an example (the options marked `selected`), so there is something to see at once; the
// first thing a visitor picks or asks clears whatever of it they didn't choose, so what the page shows, what is counted
// and what goes with a typed question are always the same: theirs.
//
// The choices' keys are catalog.py's: who (me, godparent, servant, deacon-mom, couple, baby-family, child, friend),
// when (christmas, baptism, wedding, lent-easter, nayrouz, thanks; a listing may also say anytime), kind
// (apparel, mug, keepsake, home, printable) and budget (under-25, 25-40, over-40, by the lowest price offered).
import { API, ask, log } from './beacon.js';

const SHOP = 'https://nayrouzstudio.etsy.com/listing/';
const small = window.matchMedia('(max-width: 600px)');
const most = () => (small.matches ? 4 : 5); // as many rows as sit beside the sentence, and fewer on a phone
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
const sentence = [...root.querySelectorAll('select[data-key]')];
let example = true;
let items = [];
let shownBy = 'chips';
let logTimer = 0;
let latest = 0; // counts what the visitor asks for, so a slow answer can't replace something they chose since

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
    if (out.length === most()) break;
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
  img.width = 72;
  img.height = 72;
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

// `chosen`: the select just changed, if that is what ended the example.
function endExample(chosen) {
  if (!example) return;
  example = false;
  sentence.filter((other) => other !== chosen).forEach((other) => {
    other.value = '';
    sel[other.dataset.key] = null;
  });
}

function update(byVisitor) {
  latest += 1;
  shownBy = 'chips';
  clearTimeout(logTimer);
  if (!items.length) return; // still loading: the choice is kept, and shown when the catalog arrives
  const folded = [sel.kind, sel.budget].filter(Boolean).length;
  narrowCount.textContent = folded ? ` (${folded} chosen)` : '';
  if (!Object.values(sel).some(Boolean)) {
    show([], "Pick who it's for, or the occasion, to see ideas.");
    return;
  }
  const { list, relaxed } = pick();
  const n = `${list.length} ${list.length === 1 ? 'idea' : 'ideas'}`;
  show(list, relaxed ? `Nothing matches all of that, so here are the closest: ${n}.` : `${n}.`);
  // Logged once the picking settles, not on every tap, and never for the opening example.
  if (byVisitor) logTimer = setTimeout(() => log({ t: 'finder', sel: { ...sel }, shown: list.map((it) => it.id), relaxed }), 1500);
}

sentence.forEach((choice) => {
  const { key } = choice.dataset;
  sel[key] = choice.value || null;
  choice.addEventListener('change', () => {
    endExample(choice);
    sel[key] = choice.value || null;
    update(true);
  });
});

root.querySelectorAll('.chips').forEach((group) => {
  const key = group.dataset.key;
  group.addEventListener('click', (e) => {
    const chip = e.target.closest('button[data-value]');
    if (!chip) return;
    const on = chip.getAttribute('aria-pressed') !== 'true';
    group.querySelectorAll('button[data-value]').forEach((b) => b.setAttribute('aria-pressed', 'false'));
    chip.setAttribute('aria-pressed', String(on));
    endExample();
    sel[key] = on ? chip.dataset.value : null;
    update(true);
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
  button.disabled = true; // until the catalog is in: an answer is only listing numbers, which mean nothing without it
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (q.length < 3 || !items.length) return;
    endExample();
    latest += 1;
    const mine = latest;
    button.disabled = true;
    status.textContent = 'Looking…';
    try {
      const { ids } = await ask('/find', { q, sel: { ...sel } }); // the box's maxlength keeps it to 200
      if (mine !== latest) return; // they've chosen something else since
      const byId = new Map(items.map((it) => [it.id, it]));
      // One listing per design, as the chips show them (the model may offer a tee and its hoodie both).
      const groups = new Set();
      const list = (Array.isArray(ids) ? ids : []).map((id) => byId.get(id)).filter(Boolean)
        .filter((it) => !it.group || (!groups.has(it.group) && groups.add(it.group)))
        .slice(0, most());
      shownBy = 'ask';
      show(list, list.length ? "Here's what fits best." : "We don't have that yet. Tell us what you were looking for at hello@nayrouzstudio.com.");
    } catch (err) {
      if (mine === latest) {
        update(false); // back to what the choices above give, not the last thing listed
        status.textContent = "That didn't go through. The choices above still work.";
      }
    } finally {
      button.disabled = false;
    }
  });
}

// Shown before its catalog has arrived, with room held for what it will list (studio.css), so the page below doesn't move
// when it does: a link to a section further down would miss it. Without the catalog it goes again, as without script.
root.classList.add('waiting');
root.hidden = false;
fetch('assets/finder/catalog.json')
  .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
  .then((data) => {
    items = data.items;
    if (form) form.querySelector('button').disabled = false;
    // Whatever little the room was out by, someone already further down keeps their place. Some browsers see to that
    // themselves, a frame later; Safari doesn't.
    const foot = () => root.getBoundingClientRect().bottom;
    const was = foot();
    root.classList.remove('waiting');
    update(!example); // they may have chosen while it loaded
    if (was < 0) {
      requestAnimationFrame(() => {
        const moved = foot() - was;
        if (Math.abs(moved) > 1) window.scrollBy({ top: moved, behavior: 'instant' });
      });
    }
    // Live only after the first fill, so a screen reader isn't told the prompt unasked at page load.
    status.setAttribute('aria-live', 'polite');
  })
  .catch(() => { root.hidden = true; });
