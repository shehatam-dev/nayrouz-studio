// For Churches: the phone in the pew picks its language, as it does in church, and the copy buttons, which are hidden as
// written and shown only where the clipboard can be written, so a button never does nothing.
const hand = document.querySelector('.hand');
const picks = hand.querySelector('.picks');
picks.hidden = false;
picks.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  hand.dataset.shows = b.dataset.pick;
  picks.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
});

if (navigator.clipboard && window.isSecureContext) {
  document.querySelectorAll('button.copy').forEach((button) => {
    const label = button.textContent;
    button.hidden = false;
    button.addEventListener('click', () => {
      navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent).then(() => {
        button.textContent = button.dataset.done || 'Copied';
        setTimeout(() => { button.textContent = label; }, 2000);
      }, () => {});
    });
  });
}
