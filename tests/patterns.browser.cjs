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
        if (u.search) body = body.replace(/patterns:christmas-bell:\d+:/, u.search === '?other' ? 'patterns:other:1:' : 'patterns:christmas-bell:9999:');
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
    const folder = path.resolve(__dirname, '../content/patterns');
    const patterns = fs.readdirSync(folder).filter(name => name.endsWith('.json'))
      .map(name => JSON.parse(fs.readFileSync(path.join(folder, name))));
    const plans = patterns.filter(p => p.planned).sort((a,b) => a.planned.localeCompare(b.planned));
    const links = await page.locator('.catalog article a').evaluateAll(as => as.map(a => a.href));
    for (const p of patterns.filter(p => p.groups)) {
      const detail = url + p.slug + '/';
      assert(links.includes(detail));
      await page.goto(detail);
      await fits();
      assert((await page.locator('.intro').textContent()).includes(p.status));
      if (p.galleryIds?.length) {
        assert(await page.locator('.intro img').evaluate(img => img.naturalWidth > 0));
        if (p.photoLabel) assert((await page.locator('.intro').textContent()).includes(p.photoLabel));
      }
      const steps = p.groups.flatMap(g => g.steps);
      const inputs = page.locator('#steps input');
      assert.equal(await inputs.count(), steps.length);
      assert.equal(await page.locator('#steps table').count(), p.groups.length);
      const sum = steps.reduce((acc,s) => acc + (s.stitches || 0) * (s.rows || 1), 0);
      const partial = steps.some(s => s.stitches == null);
      const total = (sum ? sum + '目' : '') + (partial ? (sum ? '＋未集計あり' : '未集計') : '');
      assert.equal(await page.locator('#steps p').textContent(), '総目数　' + total);
      assert.equal(await page.locator('#steps :checked').count(), 0);
      await inputs.evaluateAll(list => list.forEach(input => input.click()));
      assert((await page.locator('#steps output').textContent()).endsWith('　' + total));
      await page.reload();
      assert.equal(await page.locator('#steps :checked').count(), steps.length);
    }
    await page.evaluate(() => localStorage.clear());
    await page.goto(url + 'plans/');
    const targets = await page.locator('main li a').evaluateAll(as => as.map(a => a.href));
    assert.deepEqual(targets, plans.filter(p => p.groups).map(p => url + p.slug + '/#steps'));
    await page.locator('main li a').first().click();
    assert(await page.locator('#steps:target').isVisible());
    await page.goto(url);
    await page.fill('[type=search]', 'ベル');
    const cards = page.locator('.catalog article:visible');
    assert.equal(await cards.count(), 1);
    await page.selectOption('[name=status]', '未検証');
    assert.equal(await cards.count(), 0);
    await page.click('.filters button');
    await page.selectOption('[name=techniques]', '細編み');
    await page.fill('[type=search]', 'クリスマスベル');
    await cards.locator('a').click();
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
