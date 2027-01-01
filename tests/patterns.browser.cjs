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
      for (const slug of ['', 'christmas-bell/', 'plans/', 'star/', 'potato/']) {
        await page.goto(url + slug);
        await fits();
        if (!slug && width <= 375) {
          const columns = await page.locator('.catalog').evaluate(el => getComputedStyle(el).gridTemplateColumns);
          assert.equal(columns.split(' ').length, 2);
        }
      }
    }
    assert(await page.locator('.intro img').evaluate(img => img.naturalWidth > 0));
    await page.locator('.intro .photo').first().click();
    await page.locator(':target a[href$="/patterns/potato/"]').click();
    assert.equal(page.url(), url + 'potato/');
    await page.setViewportSize({width:320, height:600});
    await page.goto(url);
    const folder = path.resolve(__dirname, '../content/patterns');
    const patterns = fs.readdirSync(folder).filter(name => name.endsWith('.json'))
      .map(name => JSON.parse(fs.readFileSync(path.join(folder, name))));
    const plans = patterns.filter(p => p.planned).sort((a,b) => a.planned.localeCompare(b.planned));
    assert.equal(await page.locator('.pattern-index select, .pattern-index button').count(), 0);
    assert.equal(await page.locator('.pattern-index input').count(), 1);
    assert(!/AIと共同|旧試作品|初回作品|細編み|総目数/.test(await page.locator('.pattern-index').innerText()));
    const links = await page.locator('.catalog article a').evaluateAll(as => as.map(a => a.href));
    for (const p of patterns.filter(p => p.groups)) {
      const detail = url + p.slug + '/';
      assert(links.includes(detail));
      const tile = page.locator('.catalog article').nth(links.indexOf(detail));
      assert.equal(await tile.locator('h2').textContent(), p.title);
      const preview = !p.galleryIds?.length && p.previewImage && !p.completed && p.status === '未検証';
      assert.equal(await tile.locator('.placeholder').count(), p.galleryIds?.length || preview ? 0 : 1);
      const checkImage = async container => {
        assert.equal(await container.locator('.preview-label').count(), preview ? 1 : 0);
        if (!preview && !p.galleryIds?.length) return;
        const img = container.locator('img');
        await img.scrollIntoViewIfNeeded();
        await img.evaluate(el => el.decode());
        assert.equal(await img.getAttribute('alt'), p.title + (preview ? 'の完成イメージ（AI生成）' : 'の作品写真'));
        if (preview) assert.equal(await container.locator('.preview-label').innerText(), '完成イメージ');
      };
      await checkImage(tile);
      assert.equal(await tile.locator('small').count(), p.status === '未検証' ? 1 : 0);
      await page.goto(detail);
      await fits();
      await checkImage(page.locator('.intro'));
      assert.equal(await page.locator('.intro a.photo').count(), p.galleryIds?.length ? 1 : 0);
      const badge = page.locator('.intro h1 small');
      assert.equal(await badge.count(), p.status === '未検証' ? 1 : 0);
      if (p.status === '未検証') assert.equal(await badge.textContent(), '未検証');
      const body = await page.locator('.patterns').innerText();
      for (const hidden of ['AIと共同', '改訂履歴', '関連作品', '未集計', p.note, p.thoughts, p.improvements].filter(Boolean))
        assert(!body.includes(hidden), hidden);
      if (p.slug === 'christmas-wreath') {
        const rows = page.locator('table').first().locator('tbody tr');
        assert.equal(await rows.nth(0).locator('th').textContent(), '作り鎖');
        assert.equal(await rows.nth(1).locator('th').textContent(), '1');
        assert.equal(await rows.nth(1).locator('td').nth(1).textContent(), '濃緑・細編み');
        assert.equal(body.split('休めた糸').length, 2);
      }
      if (p.galleryIds?.length) {
        assert(await page.locator('.intro img').evaluate(img => img.naturalWidth > 0));
        if (p.photoLabel) assert(!(await page.locator('.intro').innerHTML()).includes(p.photoLabel));
      }
      const steps = p.groups.flatMap(g => g.steps);
      const inputs = page.locator('#steps input');
      assert.equal(await inputs.count(), steps.length);
      assert.equal(await page.locator('#steps table').count(), p.groups.length);
      const sum = steps.reduce((acc,s) => acc + (s.stitches || 0) * (s.rows || 1), 0);
      const partial = steps.some(s => s.stitches == null);
      const total = page.locator('#steps .total');
      if (partial) assert.equal(await total.count(), 0);
      else assert.equal(await total.textContent(), '総目数　' + sum + '目');
      assert.equal(await page.locator('#steps :checked').count(), 0);
      await inputs.evaluateAll(list => list.forEach(input => input.click()));
      assert.equal(await page.locator('#steps output').textContent(),
        steps.length + ' / ' + steps.length + ' 工程完了' + (partial ? '' : '　' + sum + '目'));
      await page.reload();
      assert.equal(await page.locator('#steps :checked').count(), steps.length);
      await page.goto(url);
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
    for (const term of ['細編み', '未検証', '季節飾り']) {
      await page.fill('[type=search]', term);
      assert.equal(await cards.count(), 0);
    }
    await page.fill('[type=search]', '');
    assert.equal(await cards.count(), links.length);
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
