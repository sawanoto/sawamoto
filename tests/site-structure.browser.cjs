// Build first; check the shared HOME/Works data and migrated media at multiple widths.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../dist');
const catalog = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../content/works-catalog.json'))).works;
(async () => {
 const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium'});
 try {
  const context = await browser.newContext();
  await context.route('**/*', route => {
   const url = new URL(route.request().url());
   if(url.origin !== 'https://site.test') return route.abort();
   const file = path.join(root, url.pathname.replace(/^\/sawamoto\//, ''), url.pathname.endsWith('/') ? 'index.html' : '');
   assert(fs.existsSync(file), `Missing resource ${file}`);
   return route.fulfill({path:file});
  });
  const page = await context.newPage();
  const errors=[]; page.on('pageerror', err=>errors.push(err.message));
  for(const width of [320,375,768,1280]) {
   await page.setViewportSize({width,height:900});
   await page.goto('https://site.test/sawamoto/');
   const latest = [...catalog].sort((a,b)=>(b.completedDate||'').localeCompare(a.completedDate||'')).slice(0,3);
   assert.deepEqual(await page.locator('.home-section').nth(1).locator('h3').allTextContents(), latest.map(x=>x.name));
   const timeline = JSON.parse(fs.readFileSync(path.join(root,'timeline/records.json'))).records;
   const life = timeline.filter(x=>x.sourceKind==='life' && x.date.startYear).sort((a,b)=>b.date.startYear-a.date.startYear || (b.date.month||0)-(a.date.month||0) || b.metadata.order-a.metadata.order).slice(0,3);
   assert.deepEqual(await page.locator('.home-timeline a').allTextContents(),life.map(x=>x.title));
   for (const route of ['','works/','about/','writing/']) {
    await page.goto(`https://site.test/sawamoto/${route}`);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth), `Overflow: ${route}/${width}`);
    if([375,1280].includes(width)) {
     fs.mkdirSync(path.resolve(__dirname, '../.private/site-structure'),{recursive:true});
     await page.locator('img').evaluateAll(async images => {await Promise.all(images.filter(image=>new URL(image.src).origin===location.origin).map(image => {image.loading='eager'; return image.decode()}))});
     await page.screenshot({path:path.resolve(__dirname, `../.private/site-structure/${route.replaceAll('/','')||'home'}-${width}.png`),fullPage:true});
    }
   }
   await page.goto('https://site.test/sawamoto/works/');
   assert.equal(await page.locator('.catalog-work:not(.catalog-service)').count(),catalog.length);
   assert.equal(await page.locator('.catalog-status').count(),0);
   for(const item of catalog) {
    const card=page.locator(`#work-${item.id}`);
    assert.equal(await card.locator('.catalog-price').textContent(), `${item.fixedBasePrice.toLocaleString('en-US')}円`);
    await card.locator('summary').click();
    const times=card.locator('dt').filter({hasText:'制作時間'});
    assert.equal(await times.count(),item.productionMinutes==null?0:1);
    if(item.productionMinutes!=null) assert.equal(await times.locator('..').locator('dd').textContent(), `${item.productionMinutes/60}時間${item.productionTimeMinimum?'以上':''}`);
   }
   assert(await page.locator('.catalog:not(.catalog-services)').evaluate(el=>el.getBoundingClientRect().top<600));
   assert(await page.locator('.catalog-purchase').evaluate(el=>el.compareDocumentPosition(document.querySelector('.catalog')) & Node.DOCUMENT_POSITION_PRECEDING));
   await page.goto('https://site.test/sawamoto/about/');
   assert.equal(await page.locator('#hobbies').count(),1);
   assert.equal(await page.locator('#external-links li').count(),9);
   assert.equal(await page.locator('#likes,#interests,#daily-life,#timeline').count(),0);
  }
  for(const slug of ['lifesketch-conversation-minefield','lifesketch-doremi-pipes','lifesketch-jomon-room','newspaper-club-introduction-2013','sketches-of-sound-and-movement','university-coop-videos-2014']) {
   await page.goto(`https://site.test/sawamoto/works/${slug}/`);
   await page.waitForURL(`**/writing/${slug}/`);
   assert.equal(await page.locator('h1').count(),1);
   if(slug.includes('lifesketch') && slug!=='lifesketch-jomon-room') assert.equal(await page.locator('.interactive-activate').count(),1);
  }
  assert.deepEqual(errors,[]);
  console.log('HOME, Works prices/times, About, legacy redirects/media, 320/375/768/1280px passed.');
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
