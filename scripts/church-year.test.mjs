// The ring's date logic (assets/church-year.js) against the calendar itself: node --test scripts/church-year.test.mjs
// (node 24, no packages; CI runs it). The data is read from index.html, as the page reads it.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { addDays, countdown, daysBetween, drawn, local, seasonNear, seasonOn, slot, span, stops, toCoptic, turnTo, yearLength } from '../assets/church-year.js';

process.env.TZ = 'America/New_York'; // most visitors', and west of UTC, where a date read in UTC is wrong every evening

const SITE = new URL('..', import.meta.url);
const page = readFileSync(new URL('index.html', SITE), 'utf8');
const data = JSON.parse(page.match(/<script type="application\/json" id="seasons">([\s\S]*?)<\/script>/)[1]);
const calendar = JSON.parse(readFileSync(new URL('coptic-calendar/church-year.json', SITE), 'utf8'));
const label = (day) => { const c = toCoptic(day); return `${data.months[c.month - 1]} ${c.day}`; };
const today = (day) => stops(data, day).find((s) => s.today);

test('Coptic dates agree with church_year.py, day by day, across a leap year', () => {
  const script = 'import sys, json, datetime as dt; sys.path.insert(0, sys.argv[1]); import church_year as c\n'
    + 'd = dt.date(2023, 1, 1)\nout = {}\nwhile d < dt.date(2033, 1, 1):\n    out[d.isoformat()] = c.to_coptic(d); d += dt.timedelta(days=1)\nprint(json.dumps(out))';
  const python = JSON.parse(execFileSync('python3', ['-c', script, new URL('scripts', SITE).pathname], { encoding: 'utf8', maxBuffer: 1 << 24 }));
  assert.equal(Object.keys(python).length, 3653);
  for (const [day, [year, month, d]] of Object.entries(python)) assert.deepEqual(toCoptic(day), { year, month, day: d }, day);
});

test('every day in the published calendar gets the same Coptic date here', () => {
  for (const d of calendar.days) assert.equal(label(d.date), d.coptic, d.name);
});

test('the year turns at Nayrouz, a day late after a leap year', () => {
  assert.deepEqual(toCoptic('2026-09-11'), { year: 1743, month: 1, day: 1 });
  assert.deepEqual(toCoptic('2027-09-11'), { year: 1743, month: 13, day: 6 });
  assert.deepEqual(toCoptic('2027-09-12'), { year: 1744, month: 1, day: 1 });
  assert.equal(yearLength(1743), 366);
  assert.equal(yearLength(1744), 365);
  assert.equal(slot('2027-09-12'), 0);
});

test('Nayrouz falls where the Church has kept it', () => {
  // Known New Years, so the comparison above isn't one copy of a rule against another.
  for (const [day, year] of [['2019-09-12', 1736], ['2020-09-11', 1737], ['2023-09-12', 1740], ['2024-09-11', 1741], ['2025-09-11', 1742], ['2028-09-11', 1745]]) {
    assert.deepEqual(toCoptic(day), { year, month: 1, day: 1 }, day);
  }
  assert.deepEqual(toCoptic('2025-01-07'), { year: 1741, month: 4, day: 29 }); // the Nativity
  assert.deepEqual(toCoptic('2024-01-07'), { year: 1740, month: 4, day: 28 }); // and in a year after a leap year
});

test('a day is the visitor\'s own, late in the evening too', () => {
  assert.equal(local(new Date(2027, 0, 6, 23, 30)), '2027-01-06');
  assert.equal(local(new Date(2027, 0, 7, 0, 5)), '2027-01-07');
});

test('a season holds from its first day through its last', () => {
  for (const s of data.seasons) {
    assert.equal(seasonOn(data.seasons, s.start), s);
    assert.equal(seasonOn(data.seasons, s.end), s);
    assert.notEqual(seasonOn(data.seasons, addDays(s.end, 1)), s);
    assert.notEqual(seasonOn(data.seasons, addDays(s.start, -1)), s);
  }
  assert.equal(seasonNear(data, '2027-01-23').name, "Jonah's Fast"); // exactly `lookahead` days out
});

test('the ring turns the short way, and lands on the day', () => {
  for (const days of [365, 366]) {
    let turn = 0;
    for (const place of [105, 0, days - 1, 1, 200, 10, 180, 364, 105]) {
      const next = turnTo(turn, place, days);
      assert.ok(Math.abs(next - turn) <= 180, `${turn} to ${next}`);
      const under = ((((-next / 360) * days) % days) + days) % days; // the place now under the pointer
      assert.ok(Math.abs(under - (place + 0.5)) < 1e-6, `${place}: ${under}`);
      turn = next;
    }
  }
});

test('today in a season: its name, and a countdown', () => {
  const s = today('2026-12-25');
  assert.equal(s.coptic, 'Kiahk 16');
  assert.equal(s.letters, 'Ⲭⲟⲓⲁⲕ');
  assert.equal(s.when, 'Today, December 25');
  assert.equal(s.name, 'The Nativity Fast');
  assert.equal(s.line, '13 days to the Nativity');
  assert.equal(s.dye, 'indigo');
  assert.equal(s.near.shop.label, 'Shop Kiahk and the Nativity');
});

test('today on a feast is the feast', () => {
  const s = today('2027-01-07');
  assert.deepEqual([s.name, s.line, s.dye, s.when], ['The Nativity of Christ', 'Major feast', 'water', 'Today, January 7']);
  assert.equal(stops(data, '2027-01-07').filter((x) => x.date === '2027-01-07').length, 1);
});

test('today between seasons counts down, keeps the page its own colour, and offers the next season early', () => {
  const s = today('2027-01-25');
  assert.deepEqual([s.name, s.line, s.dye], ["28 days to Jonah's Fast", 'Monday, February 22', null]);
  assert.equal(s.near.name, "Jonah's Fast");
  assert.equal(today('2027-02-21').name, "Tomorrow: Jonah's Fast");
  assert.equal(seasonNear(data, '2027-01-22'), null); // 31 days out
});

test('other stops carry their weekday, and their year only when it is not the visitor\'s', () => {
  const at = (from, day) => stops(data, from).find((s) => s.date === day).when;
  assert.equal(at('2026-12-25', '2027-01-07'), 'Thursday, January 7, 2027');
  assert.equal(at('2027-01-25', '2027-05-02'), 'Sunday, May 2');
});

test('any day a visitor could come: one today, in order, nothing blank', () => {
  for (let day = '2026-11-01'; day < '2028-03-01'; day = addDays(day, 1)) {
    const list = stops(data, day);
    assert.equal(list.filter((s) => s.today).length, 1, day);
    list.forEach((s, i) => {
      assert.ok(s.name && s.coptic && !s.coptic.includes('undefined') && s.when, `${day}: ${JSON.stringify(s)}`);
      if (i) assert.ok(list[i - 1].date < s.date, `${day}: ${s.date} out of order`);
    });
    const next = countdown(data.days, day);
    if (next) assert.ok(daysBetween(day, next.date) > 0, day);
  }
});

test('the ring draws each feast and fast once: the one now or next, else the last', () => {
  for (let day = '2026-11-01'; day < '2028-03-01'; day = addDays(day, 1)) {
    const names = drawn(data.days, day).map((d) => d.name);
    assert.equal(new Set(names).size, names.length, day);
    assert.equal(names.length, new Set(data.days.map((d) => d.name)).size, day);
  }
  const date = (day, name) => drawn(data.days, day).find((d) => d.name === name).date;
  assert.equal(date('2026-12-25', 'The Nativity Fast begins'), '2026-11-25'); // the one we're in
  assert.equal(date('2027-01-06', 'The Nativity Fast begins'), '2026-11-25'); // its last day is still in it
  assert.equal(date('2027-01-07', 'The Nativity Fast begins'), '2027-11-26');
  assert.equal(date('2027-06-01', 'The Nativity of Christ'), '2027-01-07'); // no next one in the table yet
});

test('a fast covers its days', () => {
  const lent = data.days.find((d) => d.name === 'Great Lent begins');
  assert.equal(span(lent.date, lent.to).length, 55);
  const nativity = data.days.find((d) => d.date === '2027-11-26');
  assert.equal(span(nativity.date, nativity.to).length, 42);
  assert.equal(span('2027-09-10', '2027-09-13').join(), '364,365,0,1'); // over the turn of the year
});
