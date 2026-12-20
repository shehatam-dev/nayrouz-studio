// The shirt order request on churches/ (.parish-form): sent in place to the studio's Worker (the form's own action,
// nayrouz-studio-api /parish), which emails it to the studio's inbox. Without script the form posts as a plain form
// and the Worker answers with churches/sent/. If sending fails, the visitor gets the same request as an email to write.
const form = document.querySelector('.parish-form');
const status = form.querySelector('.parish-status');
const button = form.querySelector('button[type="submit"]');

function fields() {
  const data = new FormData(form);
  return {
    church: data.get('church') || '',
    city: data.get('city') || '',
    name: data.get('name') || '',
    email: data.get('email') || '',
    design: data.get('design') || 'unsure',
    garments: data.getAll('garments'),
    quantity: Number(data.get('quantity')) || 0,
    needed_by: data.get('needed_by') || '',
    notes: data.get('notes') || '',
    hp_note: data.get('hp_note') || '',
  };
}

// A choice's words as the form shows them ("Crewneck sweatshirt", not "crewneck").
const label = (input) => input.parentElement.textContent.trim();

// The same request as an email, for when the form can't be sent.
function mailto(f) {
  const design = form.querySelector('[name="design"]:checked');
  const garments = [...form.querySelectorAll('[name="garments"]:checked')].map(label).join(', ');
  const body = [
    `Church: ${f.church}`, `City: ${f.city}`, `Name: ${f.name}`, `Design: ${design ? label(design) : ''}`,
    `Garments: ${garments}`, `About how many: ${f.quantity}`, `Needed by: ${f.needed_by}`, '', f.notes,
  ].join('\n');
  return `mailto:hello@nayrouzstudio.com?subject=${encodeURIComponent('Servant shirts for ' + f.church)}&body=${encodeURIComponent(body)}`;
}

function say(text, link) {
  status.replaceChildren(text);
  if (link) {
    const a = document.createElement('a');
    a.href = link;
    a.textContent = 'Send it as an email instead';
    status.append(' ', a, '.');
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = fields();
  button.disabled = true;
  say('Sending…');
  try {
    // Given up after 15 s, so the email fallback shows instead of "Sending…" forever.
    const res = await fetch(form.action, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(f), signal: AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined });
    if (res.status === 400) {
      say('Please check the church, your name, your email and how many shirts.');
      return;
    }
    if (!res.ok) throw new Error(String(res.status));
    form.querySelectorAll('input, textarea, fieldset').forEach((el) => { el.disabled = true; });
    button.hidden = true;
    say(`Thank you. We've got your request and will write back to ${f.email}.`);
    status.focus(); // the button that had focus is gone
  } catch (err) {
    say('That didn’t go through.', mailto(f));
  } finally {
    button.disabled = false;
  }
});
