// The home page's small behaviours. Each part of the page reads whole as written; this only adds to it.
import { local } from './church-year.js';

const today = local(new Date());

const loaded = () => document.documentElement.classList.add('loaded'); // smooth scrolling from here on
if (document.readyState === 'complete') loaded();
else window.addEventListener('load', () => setTimeout(loaded, 0));

// Pieces that come and go by the visitor's own date: the sale line shows through its last day, a season's piece bows out
// after data-until, and the one that takes its place comes in on data-from.
const sale = document.getElementById('sale');
if (sale && today <= sale.dataset.last) sale.hidden = false;
document.querySelectorAll('[data-until]').forEach((el) => { el.hidden = today > el.dataset.until; });
document.querySelectorAll('[data-from]').forEach((el) => { el.hidden = today < el.dataset.from; });

// The menu closes behind a choice, on Escape, and on a tap anywhere else.
const menu = document.querySelector('.menu');
menu.addEventListener('click', (e) => { if (e.target.closest('a')) menu.open = false; });
document.addEventListener('click', (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape' || !menu.open) return;
  menu.open = false;
  menu.querySelector('summary').focus();
});

// The transliterator's prayers: each button carries its own three lines.
const leaf = document.querySelector('.leaf');
const prayers = leaf.querySelector('.prayers');
prayers.hidden = false;
leaf.querySelectorAll('.say, .means').forEach((el) => el.setAttribute('aria-live', 'polite')); // not the Coptic: no voice reads it
prayers.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  prayers.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  leaf.querySelector('.in-coptic').textContent = b.dataset.coptic;
  leaf.querySelector('.say').textContent = b.dataset.say;
  leaf.querySelector('.means').textContent = b.dataset.means;
});

// The live translation example, a sentence at a time: the Arabic, then its English. Whole before it plays and after; with
// Reduce Motion on there is nothing to play.
const screen = document.querySelector('.screen');
const play = screen.querySelector('.play');
const arabic = [...screen.querySelectorAll('.arabic span')];
const english = [...screen.querySelectorAll('.english span')];
const lines = arabic.flatMap((line, i) => [line, english[i]]);
const still = window.matchMedia('(prefers-reduced-motion: reduce)');
let timer = 0;

function hear(n) {
  clearTimeout(timer);
  lines.forEach((line, i) => line.classList.toggle('unsaid', i >= n));
  screen.classList.toggle('playing', n < lines.length);
  if (n < lines.length) timer = setTimeout(() => hear(n + 1), n ? 950 : 450);
}
function motion() {
  play.hidden = still.matches;
  if (still.matches) hear(lines.length);
}
play.addEventListener('click', () => hear(0));
still.addEventListener('change', motion);
motion();
