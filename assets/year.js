// The home page's ring of the Church's year (#season): woven here, one column of threads to a day, then turned to today.
// The visitor steps on from there, and the page follows: its colour (assets/studio.css), the shop button (#season-shop)
// and the line about the season. The dates and words are assets/church-year.js's, from the block church_year.py writes.
import { drawn, local, slot, span, stops, toCoptic, turnTo, yearLength } from './church-year.js';

const page = document.documentElement;
const root = document.getElementById('season');
const cloth = root.querySelector('.ring-cloth');
const words = root.querySelector('.ring-words');
const about = document.getElementById('season-line');
const shop = document.getElementById('season-shop');
const buttons = [...root.querySelectorAll('.step')];
const bar = document.querySelector('meta[name="theme-color"]');
const SHOP = { label: shop.textContent, href: shop.getAttribute('href') };

const data = JSON.parse(document.getElementById('seasons').textContent);
const today = local(new Date());
const days = yearLength(toCoptic(today).year); // 365 or 366 columns
const list = stops(data, today);
const home = list.findIndex((s) => s.today);
let at = home;
let turn = 0; // degrees, never wrapped, so the ring always turns the short way

// The cloth: ROWS threads across, in a diamond that repeats three times a month, with a gap at each month's first day.
const INNER = 318;
const ROWS = 12;
const ROW = 9.5;
const point = (radius, column) => {
  const a = (column / days) * 2 * Math.PI - Math.PI / 2;
  return `${(500 + radius * Math.cos(a)).toFixed(1)} ${(500 + radius * Math.sin(a)).toFixed(1)}`;
};
const block = (from, to, r1, r2) => `M${point(r1, from)}L${point(r2, from)}L${point(r2, to)}L${point(r1, to)}Z`;
function woven(column, row) {
  const day = column % 30;
  if (day === 0) return false;
  const d = Math.abs((day % 10) - 5) / 5 + Math.abs(row - 5.5) / 6;
  return d <= 0.34 || (d > 0.6 && d <= 0.98) || d > 1.55;
}
function threads(columns) {
  let path = '';
  for (const c of columns) {
    for (let r = 0; r < ROWS; r++) if (woven(c, r)) path += block(c + 0.06, c + 0.94, INNER + r * ROW, INNER + (r + 1) * ROW - 0.8);
  }
  return path;
}
const OUTER = INNER + ROWS * ROW;
const diamond = (c) => `M${point(286, c + 0.5)}L${point(300, c - 1.2)}L${point(314, c + 0.5)}L${point(300, c + 2.2)}Z`;
const mark = (d) => (d.kind === 'Major feast' || d.kind === 'Feast' ? block(slot(d.date) - 0.35, slot(d.date) + 1.35, INNER - 2, OUTER + 2) : '') + diamond(slot(d.date));

const draw = (name, path) => cloth.querySelector(name).setAttribute('d', path);

function weave() {
  const now = drawn(data.days, today);
  const fasts = new Set(now.filter((d) => d.to).flatMap((d) => span(d.date, d.to)));
  draw('.ring-fast', threads(fasts));
  draw('.ring-plain', threads([...Array(days).keys()].filter((c) => !fasts.has(c))));
  draw('.ring-feast', now.filter((d) => d.kind.endsWith('feast') || d.kind === 'Feast').map(mark).join(''));
}

function say(selector, text) {
  const el = words.querySelector(selector);
  el.textContent = text;
  el.hidden = !text;
}

function rotate() {
  turn = turnTo(turn, slot(list[at].date), days);
  cloth.style.transform = `rotate(${turn.toFixed(3)}deg)`;
}

function show() {
  const s = list[at];
  draw('.ring-now', s.season ? threads(span(s.season.start, s.season.end)) : '');

  say('.ring-letters', s.letters);
  say('.ring-date', s.coptic);
  say('.ring-when', s.when);
  say('.ring-name', s.name);
  say('.ring-line', s.line);
  words.querySelector('.ring-date').classList.toggle('long', s.coptic.length > 9);

  if (s.dye) page.dataset.dye = s.dye;
  else delete page.dataset.dye;
  if (bar) bar.content = getComputedStyle(page).getPropertyValue('--ground').trim();

  const offer = (s.near && s.near.shop) || SHOP;
  shop.textContent = offer.label;
  shop.href = offer.href;
  about.hidden = !s.near;
  if (s.near) {
    const title = document.createElement('strong');
    title.textContent = `${s.near === s.season ? '' : 'Coming up: '}${s.near.name}, ${s.near.when}.`;
    about.replaceChildren(title, ` ${s.near.line}`);
  }

  buttons.forEach((b) => {
    const step = Number(b.dataset.step);
    b.disabled = step === 0 ? at === home : !list[at + step];
  });
}

root.addEventListener('click', (e) => {
  const b = e.target.closest('.step');
  if (!b) return;
  const step = Number(b.dataset.step);
  at = step === 0 ? home : at + step;
  root.classList.remove('first');
  show();
  rotate();
  // A button that has just switched itself off drops the keyboard's place: hand it to the other way.
  if (b.disabled) (buttons.find((x) => !x.disabled) || b).focus();
});

weave();
show();
buttons.forEach((b) => { b.hidden = false; });
root.classList.add('ready', 'first');
// Drawn from Nayrouz, the year's first day; a frame later the ring turns to today (studio.css says how slowly).
requestAnimationFrame(() => requestAnimationFrame(() => {
  rotate();
  words.setAttribute('aria-atomic', 'true'); // the date and its feast together
  words.setAttribute('aria-live', 'polite'); // read out from now on, not at page load
}));
