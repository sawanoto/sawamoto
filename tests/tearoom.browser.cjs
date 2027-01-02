// Run after python build.py with the default base path.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const root = path.resolve(__dirname, "../dist");
const url = "https://tea.test/sawamoto/";
const slug = "virtual-tearoom";
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
    args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
  });
  try {
    for (const mode of ["desktop", "mobile", "blocked", "missing"]) {
      const mobile = mode === "mobile",
        width = mobile ? 375 : 1280;
      const page = await browser.newPage({
        viewport: { width, height: 820 },
        hasTouch: mobile,
        isMobile: mobile,
        deviceScaleFactor: mobile ? 2 : 1,
      });
      page.setDefaultTimeout(10000);
      let loaded = false;
      await page.route("**/*", (route) => {
        const u = new URL(route.request().url());
        if (!u.href.startsWith(url)) return route.abort();
        if (u.pathname.endsWith("/three.js")) {
          loaded = true;
          if (mode === "missing") return route.abort();
        }
        const file = path.join(
          root,
          u.pathname.slice("/sawamoto/".length),
          u.pathname.endsWith("/") ? "index.html" : "",
        );
        return fs.existsSync(file)
          ? route.fulfill({ path: file })
          : route.fulfill({ status: 404 });
      });
      await page.addInitScript((mode) => {
        if (mode === "blocked")
          HTMLCanvasElement.prototype.getContext = () => null;
        window.draws = 0;
        const proto = WebGL2RenderingContext.prototype,
          original = proto.drawElements;
        proto.drawElements = function (...args) {
          if (!window.draws++)
            requestAnimationFrame(
              () => (window.first = performance.now() - window.startTime),
            );
          return original.apply(this, args);
        };
      }, mode);
      await page.goto(url);
      for (const link of ["writing/", "writing/" + slug + "/"])
        await page
          .locator('a[href="/sawamoto/' + link + '"]:visible')
          .first()
          .click();
      assert.equal(loaded, false);
      const canonical =
        "https://sawanoto.github.io/sawamoto/writing/" + slug + "/";
      assert.equal(
        await page.locator("link[rel=canonical]").getAttribute("href"),
        canonical,
      );
      assert.equal(
        await page.locator('meta[property="og:url"]').getAttribute("content"),
        canonical,
      );
      assert.match(
        await page.locator('meta[property="og:title"]').getAttribute("content"),
        /仮想茶室/,
      );
      assert.ok(
        await page.locator("meta[name=description]").getAttribute("content"),
      );
      assert.ok(
        fs
          .readFileSync(path.join(root, "sitemap.xml"), "utf8")
          .includes(canonical),
      );
      const room = page.locator("#tearoom"),
        canvas = room.locator("canvas");
      await room.locator(".enter").scrollIntoViewIfNeeded();
      await page.evaluate(() => (window.startTime = performance.now()));
      await room.locator(".enter").click();
      if (mode === "blocked" || mode === "missing") {
        await room.getByText(/接続と WebGL/).waitFor();
        console.log(mode, "fallback OK");
        await page.close();
        continue;
      }
      await page.waitForFunction(() => window.first > 0);
      assert(loaded);
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth),
        width,
      );
      assert(await canvas.evaluate((el) => el.width <= el.clientWidth * 1.5));
      const shot = () => canvas.screenshot();
      const initial = await shot();
      const count = await page.evaluate(() => draws);
      await page.waitForTimeout(250);
      assert.equal(await page.evaluate(() => draws), count);
      console.log(
        mode,
        "click to frame ms",
        Math.round(await page.evaluate(() => window.first)),
        "idle draws 0",
      );
      await room.getByText("立つ", { exact: true }).click();
      assert(!(await shot()).equals(initial));
      await room.locator("[data-reset]").click();
      assert((await shot()).equals(initial));
      if (mobile) await room.locator("[data-dir=w]").tap();
      else {
        await canvas.focus();
        await page.keyboard.press("w");
      }
      const moved = await shot();
      assert(!moved.equals(initial));
      const box = await canvas.boundingBox(),
        x = box.x + 120,
        y = box.y + 100;
      if (mobile) {
        const session = await page.context().newCDPSession(page);
        for (const type of ["touchStart", "touchMove", "touchEnd"])
          await session.send("Input.dispatchTouchEvent", {
            type,
            touchPoints:
              type === "touchEnd"
                ? []
                : [{ x: type === "touchStart" ? x : x + 110, y }],
          });
      } else {
        await page.mouse.move(x, y);
        await page.mouse.down();
        await page.mouse.move(x + 120, y);
        await page.mouse.up();
      }
      assert(!(await shot()).equals(moved));
      await room.locator("[data-exit]").click();
      assert(await canvas.isHidden());
      await page.close();
    }
  } finally {
    await browser.close();
  }
})();
