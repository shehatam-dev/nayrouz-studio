// The name preview's "Send this to the family" picture: a 1080×1920 card (a phone's Story size) with the name in Coptic,
// drawn on a canvas and handed to the share sheet, or downloaded where a browser can't share files. Ported from the
// Coptic Transliterator app's card (coptic-transliterator-app src/lib/shareCard.ts): the same layout, colours, fonts
// and cross, so a card from either looks like the studio's. This one points to the studio's own site.
const W = 1080;
const H = 1920;
const SAFE = W - 140;
// The cross artwork's own colours, so the card has one gold.
const NIGHT = '#1B2547';
const GOLD = '#D4A24C';
const IVORY = '#F3ECE0';
const SITE = 'https://nayrouzstudio.com/';
const SITE_LABEL = 'NAYROUZSTUDIO.COM';

let ready = null;

// The fonts are the site's own (assets/studio.css declares them under these names); the cross is assets/img/cross.svg.
// Loaded as soon as a name is typed, because Safari lets the share sheet open only shortly after the tap.
export function prepareCard() {
  if (!ready) {
    const fonts = ['100px "NS Coptic"', '700 100px "NS Cinzel"', 'italic 600 64px "NS Cormorant"'].map((f) => document.fonts.load(f, 'ⲀA'));
    const cross = new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error('cross.svg did not load'));
      img.src = new URL('./img/cross.svg', import.meta.url).href; // beside this module, whatever page loads it
    });
    const loading = Promise.all(fonts).then(() => cross);
    loading.catch(() => { if (ready === loading) ready = null; }); // a failed load doesn't stick: the next tap retries
    ready = loading;
  }
  return ready;
}

function trackedWidth(ctx, text, spacing) {
  const chars = [...text];
  return chars.reduce((w, c) => w + ctx.measureText(c).width, 0) + spacing * (chars.length - 1);
}

// Text with space between its letters, centred on cx (canvas letterSpacing isn't everywhere yet).
function tracked(ctx, text, cx, y, spacing) {
  let x = cx - trackedWidth(ctx, text, spacing) / 2;
  ctx.textAlign = 'left';
  for (const c of text) {
    ctx.fillText(c, x, y);
    x += ctx.measureText(c).width + spacing;
  }
  ctx.textAlign = 'center';
}

// The words as one line, or two or three when one would be too small: the largest size (≤ max) at which every line
// fits SAFE across and all fit maxHeight down; among equal sizes, the most even break. `measure` is a line's width at 100.
function fitLines(words, max, measure, maxHeight = Infinity, leading = 1.12) {
  const sizeFor = (lines) => Math.min(max, Math.floor((SAFE * 100) / Math.max(...lines.map(measure))), Math.floor(maxHeight / (lines.length * leading)));
  const widest = (lines) => Math.max(...lines.map(measure));
  let best = { lines: [words.join(' ')], size: sizeFor([words.join(' ')]) };
  for (let n = 2; n <= Math.min(3, words.length) && best.size < max * 0.6; n++) {
    const cuts = (from, left) => (left === 1
      ? [[words.slice(from).join(' ')]]
      : words.slice(from, words.length - left + 1).flatMap((_, i) =>
        cuts(from + i + 1, left - 1).map((rest) => [words.slice(from, from + i + 1).join(' '), ...rest])));
    for (const lines of cuts(0, n)) {
      const size = sizeFor(lines);
      if (size > best.size || (size === best.size && widest(lines) < widest(best.lines))) best = { lines, size };
    }
  }
  return { lines: best.lines, size: Math.max(1, best.size) };
}

// bySound: 'none', 'some' or 'all' of the name spelled by sound; the card says so, as the app's does.
function draw(canvas, cross, coptic, latin, bySound) {
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = NIGHT;
  ctx.fillRect(0, 0, W, H);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'alphabetic';

  ctx.fillStyle = GOLD;
  ctx.font = '700 38px "NS Cinzel"';
  tracked(ctx, 'MY NAME IN COPTIC', W / 2, 300, 16);
  ctx.drawImage(cross, W / 2 - 90, 370, 180, 180);

  const cop = fitLines(coptic.split(' '), 300, (line) => { ctx.font = '100px "NS Coptic"'; return ctx.measureText(line).width; }, 380);
  const lat = fitLines(latin.toUpperCase().split(' '), 64, (line) => { ctx.font = '700 100px "NS Cinzel"'; return trackedWidth(ctx, line, 40); }, 150, 1.5);
  const copLine = cop.size * 1.12;
  const latLine = lat.size * 1.5;
  const markH = bySound === 'none' ? 0 : 64;
  const blockH = copLine * cop.lines.length + 30 + latLine * lat.lines.length + markH;
  let y = 600 + Math.max(0, (560 - blockH) / 2);

  ctx.fillStyle = IVORY;
  ctx.font = `${cop.size}px "NS Coptic"`;
  for (const line of cop.lines) {
    ctx.fillText(line, W / 2, y + cop.size * 0.82);
    y += copLine;
  }
  y += 30;
  ctx.fillStyle = GOLD;
  ctx.font = `700 ${lat.size}px "NS Cinzel"`;
  for (const line of lat.lines) {
    tracked(ctx, line, W / 2, y + lat.size, Math.round(lat.size * 0.4));
    y += latLine;
  }
  if (bySound !== 'none') {
    ctx.font = 'italic 600 40px "NS Cormorant"';
    ctx.fillText(bySound === 'all' ? 'spelled by sound' : 'partly spelled by sound', W / 2, y + 40);
  }

  const ruleY = Math.max(1200, y + markH + 50);
  ctx.fillRect(W / 2 - 200, ruleY - 1.5, 180, 3);
  ctx.fillRect(W / 2 + 20, ruleY - 1.5, 180, 3);
  ctx.beginPath();
  ctx.moveTo(W / 2, ruleY - 11);
  ctx.lineTo(W / 2 + 11, ruleY);
  ctx.lineTo(W / 2, ruleY + 11);
  ctx.lineTo(W / 2 - 11, ruleY);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = IVORY;
  ctx.font = 'italic 600 64px "NS Cormorant"';
  ctx.fillText('the language of the pharaohs,', W / 2, ruleY + 120);
  ctx.fillText('still prayed every Sunday', W / 2, ruleY + 202);

  ctx.fillStyle = GOLD;
  ctx.font = '700 30px "NS Cinzel"';
  tracked(ctx, 'SEE YOURS, FREE', W / 2, 1660, 10);
  ctx.font = '700 27px "NS Cinzel"';
  tracked(ctx, SITE_LABEL, W / 2, 1712, 3);
  ctx.font = '400 24px "NS Cinzel"';
  tracked(ctx, 'NAYROUZ STUDIO', W / 2, 1800, 8);
}

// A download name in plain letters: "José Ramzy" → "Jose-Ramzy-in-coptic.png".
function fileName(latin) {
  const base = latin.normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^A-Za-z]+/g, '-').replace(/^-+|-+$/g, '');
  return `${base || 'name'}-in-coptic.png`;
}

/** Draws the card and opens the share sheet, or downloads it. Resolves 'shared', 'downloaded', 'cancelled' or 'failed'. */
export async function shareCard(coptic, latin, bySound) {
  try {
    const cross = await prepareCard();
    const canvas = document.createElement('canvas');
    draw(canvas, cross, coptic, latin, bySound);
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
    canvas.width = 0; // iOS caps total canvas memory: give this one back now
    if (!blob) return 'failed';
    const file = new File([blob], fileName(latin), { type: 'image/png' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try {
        await navigator.share({ files: [file], text: `My name in Coptic. See yours: ${SITE}` });
        return 'shared';
      } catch (e) {
        // AbortError: they closed the sheet. NotAllowedError: the tap's permission ran out, so download instead.
        if (e && e.name === 'AbortError') return 'cancelled';
      }
    }
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = file.name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    return 'downloaded';
  } catch (e) {
    return 'failed';
  }
}
