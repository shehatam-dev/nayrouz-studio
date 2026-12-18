// The name preview spells with assets/names/coptic-names.js (scripts/names.py). This runs it over the app's parity
// corpus at the same commit (scripts/names-golden.json: the Python twin's answer, which is what the shop prints), and
// fails on the first name the module answers differently. CI runs it with the runner's own node; no packages.
//
//     node scripts/names-parity.mjs
import { readFileSync } from 'node:fs';

import { nameInCoptic, listReviewed } from '../assets/names/coptic-names.js';

const golden = JSON.parse(readFileSync(new URL('./names-golden.json', import.meta.url), 'utf8'));
let failures = 0;
if (golden.length < 400) {
  console.log(`FAIL the corpus has only ${golden.length} names`);
  failures++;
}
if (!listReviewed()) {
  console.log('FAIL the name list has an unchecked spelling (listReviewed() is false)');
  failures++;
}
for (const c of golden) {
  const parts = nameInCoptic(c.input);
  const coptic = parts.map((p) => p.coptic);
  const entry = parts.map((p) => (p.entry ? p.entry.name : null));
  if (JSON.stringify(coptic) !== JSON.stringify(c.coptic) || JSON.stringify(entry) !== JSON.stringify(c.entry)) {
    console.log(`FAIL ${JSON.stringify(c.input)}: ${JSON.stringify(coptic)} ${JSON.stringify(entry)}, ` +
      `expected ${JSON.stringify(c.coptic)} ${JSON.stringify(c.entry)}`);
    if (++failures > 20) break;
  }
}
console.log(`${golden.length} names checked, ${failures} problem(s)`);
process.exit(failures ? 1 : 0);
