// The hub's name preview (#your-name): a name typed in English letters, written in Coptic on a picture of the name
// ornament, with links to order it. The spelling is the Coptic Transliterator app's own engine at the commit the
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
  if (hasOtherScript(text)) return 'Type the name in English letters, and we’ll write it in Coptic.';
  if (!NAME_CHARS.test(text) || text.normalize('NFKC') !== text || /\p{M}/u.test(text)) return 'Letters only, please: we print the name just as it’s typed, so leave out numbers and other marks.';
  if (!words) return 'Type a name in letters, and we’ll write it in Coptic.';
  if (text.length > MAX_CHARS || words > PRINT_WORDS) return 'That’s longer than our keepsakes take: up to three words and 30 characters.';
  if (text.split(/[\s-]+/).some((w) => STOP.has(w.toLowerCase()))) return 'Just the name, please: the box on Etsy takes the name to print and nothing else.';
  return '';
}

// Shrinks a line until it fits the circle, as the print file's own fit does; a very long word then wraps.
function fit(el, start) {
  el.classList.remove('wrap');
  el.style.fontSize = start + 'px';
  let size = start;
  while (el.scrollWidth > el.clientWidth && size > 12) {
    size -= 2;
    el.style.fontSize = size + 'px';
  }
  if (el.scrollWidth > el.clientWidth) el.classList.add('wrap');
}

function render() {
  const typed = clean(input.value);
  const parts = nameInCoptic(typed || EXAMPLE);
  const words = typed ? parts.length : 0;
  const note = typed ? holdNote(typed, words) : '';

  coptic.replaceChildren(...parts.slice(0, PRINT_WORDS).map((p) => {
    const line = document.createElement('span');
    line.textContent = p.coptic;
    return line;
  }));
  caps.textContent = parts.slice(0, PRINT_WORDS).map((p) => p.input).join(' ').toUpperCase();
  ornament.setAttribute('aria-label', parts.length
    ? `An ornament with ${parts.map((p) => p.input).join(' ')} written in Coptic letters: ${parts.map((p) => p.coptic).join(' ')}`
    : 'An ornament');
  const one = parts.length <= 1;
  coptic.querySelectorAll('span').forEach((line) => fit(line, one ? 46 : 32));
  fit(caps, one ? 15 : 13);

  let line;
  if (!typed) line = 'For example, Mariam. Type a first name to see yours.';
  else if (note) line = note;
  else if (words > ORNAMENT_WORDS) line = 'Three words fit the print, but the ornament takes two. ' + parts.map((p) => `${p.input}: ${source(p)}.`).join(' ');
  else line = parts.map((p) => `${p.input}: ${source(p)}.`).join(' ');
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
  const said = outcome === 'downloaded' ? 'Saved: send it from your photos' : outcome === 'failed' ? 'That didn’t work this time' : '';
  if (said) {
    shareButton.textContent = said;
    spoken.textContent = said;
    shareTimer = setTimeout(() => { shareButton.textContent = SHARE_LABEL; }, 4000);
  }
  if (outcome === 'shared' || outcome === 'downloaded') log({ t: 'share', how: outcome });
});

root.hidden = false;
render();
// The Coptic face loads on demand: fit again once it has, since its letters are wider than the fallback's.
document.fonts.load('46px "NS Coptic"', 'Ⲙⲁⲣⲓⲁⲙ').then(render, () => {});
