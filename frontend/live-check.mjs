// Run separately from CI. Only --upload-samples writes to the public demo.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';

function origin(key) {
  const value = process.env[key];
  assert(value && value.startsWith('https://') && value === new URL(value).origin,
    `Set ${key} to the exact public HTTPS origin without a trailing slash.`);
  return value;
}

const site = origin('SMARTDESK_SITE_URL');
const api = origin('VITE_API_BASE_URL');
const sample = 'sample_tickets.csv';
const errors = 'tickets_with_errors.csv';
const data = (name) => resolve(import.meta.dirname, '../sample_data', name);
const normalize = (csv) => csv.replace(/^\uFEFF/, '').replaceAll('\r\n', '\n').trimEnd();
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  page.setDefaultTimeout(90_000); // Free services can take a minute to wake.
  const problems = [];
  page.on('pageerror', (error) => problems.push(error.name));
  page.on('response', (r) => {
    const url = new URL(r.url());
    if (r.status() >= 400 || url.protocol !== 'https:' ||
        (url.pathname.startsWith('/api/') && url.origin !== api)) {
      problems.push(`${r.status()} ${url.origin}${url.pathname}`);
    }
  });
  const getHistory = () => page.waitForResponse(`${api}/api/imports`);
  const button = (name) => page.getByRole('button', { name, exact: true });
  const ticketRows = page.getByRole('table', { name: 'Open tickets in priority order' }).locator('tbody tr');
  const health = await page.request.get(`${api}/api/health`, { headers: { Origin: site } });
  assert.equal(health.status(), 200);
  assert.equal(health.headers()['access-control-allow-origin'], site);
  assert.equal((await health.json()).database, 'ok');
  const forbidden = await page.request.get(`${api}/api/health`, { headers: { Origin: 'https://unrelated.example' } });
  assert.equal(forbidden.headers()['access-control-allow-origin'], undefined);

  const [history] = await Promise.all([getHistory(), page.goto(site)]);
  const previous = (await history.json()).map((item) => item.import_id);
  await page.getByRole('note').filter({ hasText: /made-up ticket data/ }).waitFor();
  const download = async (buttonName) => {
    const [file] = await Promise.all([page.waitForEvent('download'), button(buttonName).click()]);
    assert.equal(await file.failure(), null);
    return normalize(await readFile(await file.path(), 'utf8'));
  };
  assert.equal(await download('Download sample CSV'), normalize(await readFile(data(sample), 'utf8')));
  console.log(`HTTPS, health, CORS, public notice, sample download and history OK (${previous.length} imports).`);

  const upload = async (filename) => {
    const [response] = await Promise.all([
      page.waitForResponse((r) => r.url() === `${api}/api/imports` && r.request().method() === 'POST'),
      page.locator('input[type=file]:enabled').setInputFiles(data(filename)),
    ]);
    assert.equal(response.status(), 201);
    await page.getByRole('heading', { name: filename, exact: true }).waitFor();
    return response.json();
  };
  async function verifySample(id) {
    await ticketRows.nth(4).waitFor();
    assert.deepEqual(await ticketRows.locator('td:first-child').allTextContents(),
      ['T004', 'T002', 'T003', 'T006', 'T001']);
    await button('High').click();
    await page.getByText('2 of 5 tickets', { exact: true }).waitFor();
    await page.getByPlaceholder('Search by Ticket ID').fill('t002');
    await page.getByText('1 of 5 tickets', { exact: true }).waitFor();
    assert.equal(await ticketRows.locator('td:first-child').innerText(), 'T002');
    await button('Clear filters').click();
    assert.equal(await download('Export prioritized CSV'), [
      'Ticket ID,Severity,Pending hours,Status,Assigned priority',
      'T004,Low,52,Open,High', 'T002,High,2,Open,High', 'T003,Medium,30,Open,Medium',
      'T006,Medium,12,Open,Low', 'T001,Low,5,Open,Low',
    ].join('\n'));
    console.log(`Import ${id} order, search, filter and CSV export OK.`);
  }

  let created;
  if (process.argv.includes('--upload-samples')) {
    created = await upload(sample);
    console.log('Created sample import', created.import_id);
    assert.deepEqual(created.summary, {
      total_valid_tickets: 6, open_tickets: 5, closed_tickets: 1, high_priority_tickets: 2,
      medium_priority_tickets: 1, low_priority_tickets: 2, rejected_rows: 0,
    });
    await verifySample(created.import_id);
    const mixed = await upload(errors);
    console.log('Created validation import', mixed.import_id);
    assert.deepEqual(mixed.validation_errors.map((row) => row.row_number), [5, 6, 7, 8, 9, 10, 11, 13]);
    await page.getByRole('table', { name: 'Rejected rows' }).locator('tbody tr').nth(7).waitFor();
    previous.push(created.import_id, mixed.import_id);
  }

  const [after] = await Promise.all([getHistory(), page.reload()]);
  const imports = await after.json();
  assert(previous.every((id) => imports.some((item) => item.import_id === id)));
  if (imports.length) await page.getByRole('heading', { name: 'Import history' }).waitFor();
  if (created) {
    const [reopened] = await Promise.all([
      page.waitForResponse(`${api}/api/imports/${created.import_id}`),
      page.getByRole('button', { name: /^View results of sample_tickets\.csv/ }).first().click(),
    ]);
    assert.deepEqual(await reopened.json(), created);
    await verifySample(created.import_id);
  }
  const [deepLink, html] = await Promise.all([getHistory(), page.goto(`${site}/dashboard`)]);
  assert.equal(html.status(), 200);
  assert.equal(deepLink.status(), 200);
  await page.reload();
  await page.locator('input[type=file]:enabled').waitFor({ state: 'attached' });
  assert.deepEqual(problems, []);
  console.log('History retained, dashboard reload and static site rewrite OK.');
} finally {
  await browser.close();
}
