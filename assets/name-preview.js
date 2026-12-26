// The home page's name preview (#your-name): a name typed in English letters, written large in Coptic and on a picture of
// the name ornament, with links to order it. The spelling is the Coptic Transliterator app's own engine at the commit the
// shop's keepsake orders print with (assets/names/coptic-names.js, from scripts/names.py), so the preview and the
// printed ornament agree. Nothing here spells a name itself, and no saint is named: the list's `for` is never shown.
import { hasOtherScript, looseKey, nameInCoptic } from './names/coptic-names.js';
import { log } from './beacon.js';
import { prepareCard, shareCard } from './name-card.js';

// The keepsakes' own rules, so the order buttons show only for a name the shop would print without holding it
// (nayrouz-studio-shop scripts/name_orders.py hold_reason, MAX_CHARS and STOP; printables/keepsakes.py max_words).
// Change them there first, then here.
const MAX_CHARS = 30;
const ORNAMENT_WORDS = 2;
const PRINT_WORDS = 3;
// Latin letters (accented ones included, once composed), spaces, hyphens and apostrophes. The shop also holds any
// letter whose Unicode name isn't LATIN (so ʼ and ʻ too, though its pattern lists them), and full-width or styled
// letters, which NFKC would change: both are held here as well.
const NAME_CHARS = /^[\p{Script=Latin} '’-]+$/u;
const STOP = new Set(['none', 'na', 'n/a', 'no', 'tbd', 'idk', 'unknown', 'blank', 'same', 'see', 'message', 'note',
  'please', 'photo', 'picture', 'pic', 'name', 'names', 'color', 'colour', 'blue', 'pink', 'red', 'gold', 'purple',
  'yellow', 'orange', 'silver', 'navy', 'thanks', 'thank', 'you', 'for', 'my', 'the', 'and', 'with', 'in', 'on', 'of',
  'to', 'from']);
const EXAMPLE = 'Mariam';

const root = document.getElementById('your-name');
const input = root.querySelector('#name-input');
const big = root.querySelector('.name-big');
const coptic = root.querySelector('.ornament .coptic');
const caps = root.querySelector('.ornament .caps');
const ornament = root.querySelector('.ornament');
const how = root.querySelector('.name-how');
const spoken = root.querySelector('.name-spoken');
const ornamentLink = root.querySelector('[data-keepsake="ornament"]');
const printLink = root.querySelector('[data-keepsake="print"]');
const shareButton = root.querySelector('.share-card');
const SHARE_LABEL = shareButton.textContent;
let shareTimer = 0;
const logged = new Set();
let speakTimer = 0;

// As the shop reads the Etsy box: Unicode-composed, spaces collapsed.
// Python's split() doesn't split on U+FEFF, so it stays in, and is held as a mark.
const clean = (text) => text.normalize('NFC').split(/[^\S\uFEFF]+/).filter(Boolean).join(' ');

function source(part) {
  if (!part.entry) return 'spelled by sound';
  return part.entry.basis === 'greek' ? 'from the Greek' : 'the Church’s spelling';
}

// Why the shop would hold this name instead of printing it, or '' if it would print it as typed.
function holdNote(text, words) {
  if (hasOtherScript(text)) return "Type the name in English letters, and we'll write it in Coptic.";
  if (!NAME_CHARS.test(text) || text.normalize('NFKC') !== text || /\p{M}/u.test(text)) return "Letters only, please: we print the name just as it's typed, so leave out numbers and other marks.";
  if (!words) return "Type a name in letters, and we'll write it in Coptic.";
  if (text.length > MAX_CHARS || words > PRINT_WORDS) return "That's longer than our keepsakes take: up to three words and 30 characters.";
  if (text.split(/[\s-]+/).some((w) => STOP.has(w.toLowerCase()))) return 'Just the name, please: the box on Etsy takes the name to print and nothing else.';
  return '';
}

// What one word's spelling rests on, as a sentence of its own; two or three words get "Mary: ..." each.
const ALONE = {
  'the Church’s spelling': "This is the Church's spelling.",
  'from the Greek': 'This one is spelled from the Greek.',
  'spelled by sound': 'This one is spelled by sound.',
};
const sources = (parts) => (parts.length === 1 ? ALONE[source(parts[0])] : parts.map((p) => `${p.input}: ${source(p)}.`).join(' '));

// Shrinks a line from its full size (studio.css) until it fits its box, as the print file's own fit does; on the ornament
// a very long word then wraps.
function fit(el, least = 0) {
  el.style.fontSize = '';
  el.classList.remove('wrap-long');
  const full = parseFloat(getComputedStyle(el).fontSize);
  if (el.scrollWidth <= el.clientWidth) return;
  const size = Math.max(least, Math.floor((full * el.clientWidth) / el.scrollWidth));
  el.style.fontSize = size + 'px';
  if (least && el.scrollWidth > el.clientWidth) el.classList.add('wrap-long');
}

// The large Coptic: as big as its box allows, its words side by side or one above another, whichever is larger.
function fitBig() {
  big.style.fontSize = '';
  big.classList.remove('stacked');
  const full = parseFloat(getComputedStyle(big).fontSize);
  const words = [...big.children].map((word) => word.getBoundingClientRect().width / full); // each one's width, in ems
  if (!words.length) return;
  const across = big.clientWidth / (words.reduce((sum, w) => sum + w, 0) + 0.28 * (words.length - 1));
  const down = Math.min(big.clientWidth / Math.max(...words), big.clientHeight / (1.1 * words.length));
  const stacked = words.length > 1 && down > across;
  big.classList.toggle('stacked', stacked);
  big.style.fontSize = Math.floor(Math.min(full, stacked ? down : across)) + 'px';
}

function fitAll() {
  fitBig();
  coptic.querySelectorAll('span').forEach((line) => fit(line, 12));
  fit(caps, 8);
}

function render() {
  const typed = clean(input.value);
  const parts = nameInCoptic(typed || EXAMPLE);
  const words = typed ? parts.length : 0;
  const note = typed ? holdNote(typed, words) : '';

  big.replaceChildren(...parts.slice(0, PRINT_WORDS).flatMap((p, i) => {
    const word = document.createElement('span');
    word.textContent = p.coptic;
    return i ? [' ', word] : [word]; // the space is for reading aloud and copying; the layout has its own
  }));
  ornament.dataset.lines = String(Math.min(parts.length, PRINT_WORDS));
  coptic.replaceChildren(...parts.slice(0, PRINT_WORDS).map((p) => {
    const line = document.createElement('span');
    line.textContent = p.coptic;
    return line;
  }));
  caps.textContent = parts.slice(0, PRINT_WORDS).map((p) => p.input).join(' ').toUpperCase();
  ornament.setAttribute('aria-label', parts.length
    ? `An ornament with ${parts.map((p) => p.input).join(' ')} written in Coptic letters: ${parts.map((p) => p.coptic).join(' ')}`
    : 'An ornament');
  fitAll();

  let line;
  if (!typed) line = 'For example, Mariam.';
  else if (note) line = note;
  else line = (words > ORNAMENT_WORDS ? 'Three words fit the print, but the ornament takes two. ' : '') + sources(parts);
  how.textContent = line;

  const prints = Boolean(typed) && !note;
  ornamentLink.hidden = Boolean(typed) && !(prints && words <= ORNAMENT_WORDS);
  printLink.hidden = Boolean(typed) && !prints;
  // The family card is for a name the visitor typed and the shop would print: nothing to send for the example.
  shareButton.hidden = !prints;
  if (prints) prepareCard().catch(() => {});
  return prints ? parts : null;
}

// Logged when the visitor leaves the box or taps to order, never mid-typing (a half-typed "Mari" isn't a name), once
// per name per page load, and the first word only: the given name, never a family name.
function logName() {
  const parts = render();
  if (!parts) return;
  const word = { key: looseKey(parts[0].input), how: source(parts[0]) };
  if (!word.key || logged.has(word.key)) return;
  logged.add(word.key);
  log({ t: 'name', words: [word] });
}

input.addEventListener('input', () => {
  render();
  // Read aloud once typing pauses, not on every key, and never at page load (only after the visitor types).
  clearTimeout(speakTimer);
  speakTimer = setTimeout(() => { spoken.textContent = how.textContent; }, 900);
});
input.addEventListener('change', logName);
root.querySelectorAll('[data-keepsake]').forEach((a) => a.addEventListener('click', () => {
  logName();
  log({ t: 'click', id: Number(a.dataset.id), from: 'name' });
}));

// "Send this to the family": the card (assets/name-card.js), and a beacon saying whether it was shared or downloaded.
shareButton.addEventListener('click', async () => {
  const parts = render();
  if (!parts) return;
  logName();
  const sound = parts.filter((p) => !p.entry).length;
  clearTimeout(shareTimer);
  shareButton.textContent = SHARE_LABEL;
  shareButton.disabled = true;
  const outcome = await shareCard(parts.map((p) => p.coptic).join(' '), parts.map((p) => p.input).join(' '),
    sound === 0 ? 'none' : sound === parts.length ? 'all' : 'some');
  shareButton.disabled = false;
  const said = outcome === 'downloaded' ? 'Saved: send it from your photos' : outcome === 'failed' ? "That didn't work this time" : '';
  if (said) {
    shareButton.textContent = said;
    spoken.textContent = said;
    shareTimer = setTimeout(() => { shareButton.textContent = SHARE_LABEL; }, 4000);
  }
  if (outcome === 'shared' || outcome === 'downloaded') log({ t: 'share', how: outcome });
});

root.querySelector('.name-try').hidden = false;
render();
// The faces load on demand: fit again once they have, since their letters are wider than the fallbacks', and whenever the
// page changes width.
Promise.all([document.fonts.load('46px "NS Coptic"', 'Ⲙⲁⲣⲓⲁⲙ'), document.fonts.load('700 20px "NS Cinzel"', 'MARIAM')]).then(fitAll, () => {});
let width = window.innerWidth;
window.addEventListener('resize', () => {
  if (window.innerWidth === width) return; // a phone's address bar coming and going changes only the height
  width = window.innerWidth;
  fitAll();
});
