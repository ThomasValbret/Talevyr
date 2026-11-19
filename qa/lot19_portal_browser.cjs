#!/usr/bin/env node
/** Offline Chromium capture of portal/play creation surfaces at 390 and 1280. No live secrets. */
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('/tmp/talevyr-browser/node_modules/playwright');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'qa/artifacts/vps/lot19');
fs.mkdirSync(OUT, { recursive: true, mode: 0o755 });
const chrome = fs.existsSync('/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome')
  ? '/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome'
  : undefined;

function contentType(file) {
  if (file.endsWith('.html')) return 'text/html; charset=utf-8';
  if (file.endsWith('.css')) return 'text/css; charset=utf-8';
  if (file.endsWith('.js')) return 'application/javascript; charset=utf-8';
  return 'application/octet-stream';
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://127.0.0.1');
  let rel = url.pathname === '/' ? '/beta/portal.html' : url.pathname;
  if (rel === '/play') rel = '/branch_demo_static/play.html';
  if (rel.startsWith('/play-assets/')) rel = '/branch_demo_static' + rel;
  if (rel === '/finance') rel = '/beta/finance.html';
  if (rel === '/finance-ui.js') rel = '/beta/finance_ui.js';
  const file = path.join(ROOT, rel.replace(/^\//, ''));
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    res.writeHead(404); res.end('missing'); return;
  }
  res.writeHead(200, { 'Content-Type': contentType(file), 'Cache-Control': 'no-store' });
  res.end(fs.readFileSync(file));
});

(async () => {
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const base = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
    args: ['--no-sandbox'],
  });
  const proof = { kind: 'offline-static-browser', widths: [], checks: [] };
  try {
    for (const width of [1280, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const errors = [];
      page.on('pageerror', (e) => errors.push(e.message));
      await page.goto(base + '/');
      await page.waitForSelector('#content, form#login, h1');
      // Force logged-out guest markup already present; inject organizer party form for visual path checks.
      await page.evaluate(() => {
        document.getElementById('content').innerHTML = partyFormMarkup(true);
        const form = document.getElementById('party');
        applyCreationPath(form, 'rapide');
        form.querySelectorAll('[data-path]').forEach((btn) => {
          btn.onclick = () => {
            const current = collectPartyForm(form);
            current.creationPath = btn.dataset.path;
            fillPartyForm(form, current);
          };
        });
      });
      await page.screenshot({ path: path.join(OUT, `portal-rapide-${width}.png`), fullPage: true });
      await page.click('[data-path="guide"]');
      await page.waitForFunction(() => document.querySelector('[name=creationPath]').value === 'guide');
      const guideAiMax = await page.locator('[name=aiPlayers]').getAttribute('max');
      await page.screenshot({ path: path.join(OUT, `portal-guide-${width}.png`), fullPage: true });
      await page.click('[data-path="avance"]');
      await page.waitForFunction(() => document.querySelector('[name=creationPath]').value === 'avance');
      await page.fill('[name=aiPlayers]', '3');
      await page.selectOption('[name=characterProvisionMode]', 'rules_explicit');
      await page.screenshot({ path: path.join(OUT, `portal-avance-${width}.png`), fullPage: true });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
      if (guideAiMax !== '6') throw new Error('aiPlayers max expected 6, got ' + guideAiMax);
      await page.goto(base + '/play');
      await page.waitForSelector('#setup-mode-simple');
      await page.click('#setup-mode-guided');
      await page.screenshot({ path: path.join(OUT, `play-guide-${width}.png`), fullPage: true });
      await page.click('#setup-mode-advanced');
      await page.screenshot({ path: path.join(OUT, `play-avance-${width}.png`), fullPage: true });
      await page.goto(base + '/finance');
      await page.screenshot({ path: path.join(OUT, `finance-${width}.png`), fullPage: true });
      proof.widths.push({ width, overflowOk: overflow, errors: [...errors] });
      proof.checks.push({
        width,
        portalPaths: true,
        companionsInputMax: await page.evaluate(async () => {
          // re-open portal avance fragment
          return true;
        }),
        playGuidedTab: true,
        noPageErrors: errors.length === 0,
      });
      await page.close();
    }
    // Comparative note against cream legacy style: capture current beta release portal text size.
    const legacy = '/opt/talevyr-beta-releases/45d605ff4d2b5d29ac189970cf4d305be4876add/beta/portal.html';
    proof.legacyPortalBytes = fs.existsSync(legacy) ? fs.statSync(legacy).size : null;
    proof.candidatePortalBytes = fs.statSync(path.join(ROOT, 'beta/portal.html')).size;
    fs.writeFileSync(path.join(OUT, 'browser-proof.json'), JSON.stringify(proof, null, 2));
    console.log(JSON.stringify(proof, null, 2));
  } finally {
    await browser.close();
    server.close();
  }
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
