// The Church's year as the home page's ring needs it: dates in, words and positions out, and nothing about the page
// (assets/year.js draws it). scripts/church-year.test.mjs checks this against the calendar's own data, and CI runs it.
//
// `data` is the block scripts/church_year.py writes into index.html (#seasons): `days`, in order, each with its name, kind,
// note, a fast's last day (`to`) and a `short` name if it is worth counting down to; and `seasons`. Dates are the
// visitor's own calendar days, written YYYY-MM-DD, so they compare as text.
const DAY = 86400000;
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

const utc = (day) => Date.UTC(Number(day.slice(0, 4)), Number(day.slice(5, 7)) - 1, Number(day.slice(8, 10)));

/** A Date's calendar day where the visitor is. */
export const local = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
export const addDays = (day, n) => new Date(utc(day) + n * DAY).toISOString().slice(0, 10);
export const daysBetween = (from, to) => Math.round((utc(to) - utc(from)) / DAY);

const leap = (year) => year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
// 1 Tout: September 11, or the 12th when the next Gregorian year is a leap year (church_year.py's nayrouz(), right 1900-2099).
const tout1 = (coptic) => Date.UTC(coptic + 283, 8, leap(coptic + 284) ? 12 : 11);

/** The Coptic date: twelve months of 30 days, then Nasie (church_year.py's to_coptic()). */
export function toCoptic(day) {
  const t = utc(day);
  const gregorian = Number(day.slice(0, 4));
  const year = t >= tout1(gregorian - 283) ? gregorian - 283 : gregorian - 284;
  const n = Math.round((t - tout1(year)) / DAY);
  return { year, month: Math.floor(n / 30) + 1, day: (n % 30) + 1 };
}

/** The days in a Coptic year: 366 when Nasie has six. */
export const yearLength = (year) => Math.round((tout1(year + 1) - tout1(year)) / DAY);

/** A date's place on the ring, 0 for 1 Tout. */
export function slot(day) {
  const c = toCoptic(day);
  return (c.month - 1) * 30 + c.day - 1;
}

/** The ring's new angle, in degrees, to bring a slot to the top of a year of `days`: from where it is, the short way round. */
export function turnTo(from, place, days) {
  const goal = -((place + 0.5) / days) * 360;
  return goal + 360 * Math.round((from - goal) / 360);
}

export const seasonOn = (seasons, day) => seasons.find((s) => s.start <= day && day <= s.end) || null;

/** The season on a day, or the next one if it starts within `lookahead` days. */
export function seasonNear(data, day) {
  const soon = addDays(day, data.lookahead);
  return seasonOn(data.seasons, day) || data.seasons.find((s) => day < s.start && s.start <= soon) || null;
}

/** "January 7", with its weekday, and its year when that isn't the visitor's. */
export function written(day, today) {
  const year = day.slice(0, 4) === today.slice(0, 4) ? '' : `, ${day.slice(0, 4)}`;
  return `${WEEKDAYS[new Date(utc(day)).getUTCDay()]}, ${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8, 10))}${year}`;
}

/** "13 days to the Nativity": the next day worth counting to, or null past the table's end. */
export function countdown(days, day) {
  const next = days.find((d) => d.short && d.date > day);
  if (!next) return null;
  const n = daysBetween(day, next.date);
  return { date: next.date, text: n === 1 ? `Tomorrow: ${next.short}` : `${n} days to ${next.short}` };
}

/** Everywhere the ring stops, in order: each day in the table, and today among them. */
export function stops(data, today) {
  const label = (day) => { const c = toCoptic(day); return `${data.months[c.month - 1]} ${c.day}`; };
  const stop = (day, words) => {
    const on = seasonOn(data.seasons, day);
    return {
      date: day,
      coptic: label(day),
      letters: data.letters[toCoptic(day).month] || '', // only a month whose spelling a Coptic teacher has checked
      season: on,
      near: seasonNear(data, day),
      dye: on ? on.dye : null,
      ...words,
    };
  };
  const named = (d) => ({ name: d.name, line: d.note || d.kind });
  const list = data.days.filter((d) => d.date !== today).map((d) => stop(d.date, { when: written(d.date, today), today: false, ...named(d) }));

  const marked = data.days.find((d) => d.date === today);
  const season = seasonOn(data.seasons, today);
  const next = countdown(data.days, today);
  let words;
  if (marked) words = named(marked);
  else if (season) words = { name: season.name, line: next ? next.text : season.when };
  else if (next) words = { name: next.text, line: written(next.date, today) };
  else words = { name: "The Church's year", line: '' };
  const when = `Today, ${written(today, today).replace(/^\w+, /, '')}`;
  list.push(stop(today, { when, today: true, ...words }));
  return list.sort((a, b) => (a.date < b.date ? -1 : 1));
}

/**
 * What the ring draws: each feast and fast once, in its place now or next, or its last one if the table has no next
 * (movable days change place from year to year, so two years' worth would show two Paschas).
 */
export function drawn(days, today) {
  const by = new Map();
  for (const d of days) {
    const had = by.get(d.name);
    if (!had || (had.to || had.date) < today) by.set(d.name, d);
  }
  return [...by.values()];
}

/** Every slot from one date to another, both included. */
export function span(from, to) {
  const out = [];
  for (let day = from; day <= to; day = addDays(day, 1)) out.push(slot(day));
  return out;
}
