// Where the gift finder and the name preview send what visitors pick: the studio's own Worker, whose address is the
// data-api of the footer's privacy note (#privacy), set in the same edit as that note's sentence saying so
// (scripts/check.py holds the two together). With no address, nothing is sent anywhere and nothing is kept.
//
// What is sent is what was picked or typed in these two tools, never who picked it: no cookie, nothing stored on the
// device, no address or account. `view` is a random number made fresh on every page load, so a pick and the tap
// that followed it can be counted together, and two visits can never be.
const note = document.getElementById('privacy');
export const API = ((note && note.dataset.api) || '').replace(/\/$/, '');

const view = Math.random().toString(36).slice(2, 12);

export function log(event) {
  if (!API || !navigator.sendBeacon) return;
  try {
    // text/plain: a "simple" request, so the browser sends it without asking the Worker first (no CORS preflight).
    navigator.sendBeacon(API + '/e', new Blob([JSON.stringify({ ...event, view })], { type: 'text/plain' }));
  } catch (e) {
    // A beacon is never worth an error on the page.
  }
}

export async function ask(path, body) {
  const res = await fetch(API + path, {
    method: 'POST',
    headers: { 'Content-Type': 'text/plain' },
    body: JSON.stringify({ ...body, view }),
  });
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}
