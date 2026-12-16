// Renders botpic.html (the red Balinese Om, same as the bot picture) to the PNG icons in the repository root: node make_icons.js
// (icon.html is the older design with the text KALENDER BALI and the ornate frame)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const root = path.join(__dirname, '..', '..');
  for (const [file, size] of [['icon-512.png', 512], ['icon-192.png', 192], ['apple-touch-icon.png', 180], ['favicon-32.png', 32]]) {
    const p = await b.newPage({ viewport: { width: 640, height: 640 }, deviceScaleFactor: size / 640 });
    await p.goto('file://' + path.join(__dirname, 'botpic.html'), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(root, file) });
    await p.close();
  }
  await b.close();
})();
