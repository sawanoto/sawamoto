const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '../dist');
const url = 'https://patterns.test/sawamoto/patterns/';

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined});
  try {
    const page = await browser.newPage();
    await page.route('**/*', route => {
      const u = new URL(route.request().url());
      if (u.origin !== 'https://patterns.test') return route.abort();
      const file = path.join(root, u.pathname.replace(/^\/sawamoto\//, ''), u.pathname.endsWith('/') ? 'index.html' : '');
      if (file.endsWith('.html')) {
        let body = fs.readFileSync(file, 'utf8');
        // Exercise a second pattern and a new revision without publishing fake works.
        if (u.search) body = body.replace('patterns:christmas-bell:1:', u.search === '?other' ? 'patterns:other:1:' : 'patterns:christmas-bell:2:');
        return route.fulfill({body, contentType:'text/html; charset=utf-8'});
      }
      return route.fulfill({path:file});
    });
    const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
    for (const width of [320, 375, 768, 1280]) {
      await page.setViewportSize({width, height:640});
      for (const slug of ['', 'christmas-bell/', 'plans/', 'potato/']) {
        await page.goto(url + slug);
        await fits();
      }
    }
    assert(await page.locator('.intro img').evaluate(img => img.naturalWidth > 0));
    await page.locator('.patterns li a').first().click();
    await page.locator(':target a[href$="/patterns/potato/"]').click();
    assert.equal(page.url(), url + 'potato/');
    await page.setViewportSize({width:320, height:600});
    await page.goto(url);
    await page.fill('[type=search]', 'ベル');
    const cards = page.locator('.catalog article:visible');
    assert.equal(await cards.count(), 1);
    await page.selectOption('[name=status]', '編み図未登録');
    assert.equal(await cards.count(), 0);
    await page.click('.filters button');
    await page.selectOption('[name=techniques]', '細編み');
    await cards.first().locator('a').click();
    const bell = url + 'christmas-bell/';
    assert.equal(page.url(), bell);
    const boxes = page.locator('#steps input');
    const output = page.locator('#steps output');
    await boxes.first().evaluate(el => el.scrollIntoView({block:'center',behavior:'instant'}));
    const before = await page.evaluate(() => scrollY);
    await boxes.first().click();
    assert.equal(await page.evaluate(() => scrollY), before);
    await page.reload();
    assert(await boxes.first().isChecked());
    await boxes.first().press('Space');
    assert(!await boxes.first().isChecked());
    for (const box of await boxes.all()) await box.check();
    assert.match(await output.textContent(), /10 \/ 10 工程完了　180目/);
    for (const query of ['?other', '?revision']) {
      await page.goto(bell + query);
      assert.equal(await page.locator('#steps :checked').count(), 0);
    }
    await page.goto(bell);
    for (const accept of [false, true]) {
      page.once('dialog', dialog => accept ? dialog.accept() : dialog.dismiss());
      await page.click('#steps button');
      await page.reload();
      assert.equal(await page.locator('#steps :checked').count(), accept ? 0 : 10);
    }
    console.log('Patterns passed');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
