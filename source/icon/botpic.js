// Renders botpic.html (round-safe bot profile picture) to ../../bot-picture.png: node botpic.js
const { chromium } = require('playwright'); const path = require('path');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 640, height: 640 } });
  await p.goto('file://' + path.join(__dirname, 'botpic.html'), { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: path.join(__dirname, '..', '..', 'bot-picture.png') }); await b.close(); })();
