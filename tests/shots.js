const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const pages = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  for (const spec of pages) {
    const [name, url, w, h, full] = spec.split('|');
    const mobile = +w < 800;
    const c = await b.newContext({ viewport: { width: +w, height: +h }, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1, colorScheme: 'light' });
    await c.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    const p = await c.newPage();
    await p.goto('http://localhost:8765/' + url);
    await p.waitForTimeout(250);
    await p.screenshot({ path: `/tmp/s_${name}.png`, fullPage: full === '1' });
    await c.close();
  }
  await b.close();
})();
