import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { after, before, test } from "node:test";

const require = createRequire(import.meta.url);
const { chromium, devices } = require(process.env.BOKEBI_PLAYWRIGHT_MODULE ?? "playwright");
const baseURL = process.env.BOKEBI_BASE_URL ?? "http://127.0.0.1:8000";
const phone = devices["Pixel 7"];
let browser;

before(async () => {
  browser = await chromium.launch({ executablePath: process.env.BOKEBI_CHROMIUM_PATH });
});

after(async () => {
  await browser?.close();
});

test("demande au clavier, confirmation privée et copie du lien commun", async (t) => {
  const context = await browser.newContext({ baseURL, permissions: ["clipboard-read", "clipboard-write"] });
  t.after(() => context.close());
  const page = await context.newPage();
  const errors = [];
  const external = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (req) => {
    if (new URL(req.url()).origin !== new URL(baseURL).origin) external.push(req.url());
  });
  await page.goto("/");
  await page.keyboard.press("Tab");
  assert.equal(await page.locator(":focus").textContent(), "Aller au contenu");
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  const help = page.locator(".hero").getByRole("link", { name: "Recevoir de l’aide", exact: true });
  assert.equal(await help.evaluate((link) => document.activeElement === link), true);
  assert.equal(await help.evaluate((link) => getComputedStyle(link).outlineStyle), "solid");
  await page.keyboard.press("Enter");
  await page.waitForURL("**/aide/");
  await page.getByRole("checkbox", { name: /planning/ }).check();
  await page.getByRole("checkbox", { name: /contrat/ }).check();
  await page.getByLabel("Ton adresse e-mail").fill("reader@example.com");
  await page.getByRole("button", { name: "Envoyer ma demande" }).click();
  await page.waitForURL("**/confirmation/");
  const receipt = page.url();
  assert.doesNotMatch(await page.locator("body").innerText(), /reader@example.com|planning|contrat/);
  const stranger = await browser.newPage();
  t.after(() => stranger.close());
  assert.equal((await stranger.goto(receipt)).status(), 404);

  await page.locator("main").getByRole("link", { name: "Partager avec un collègue" }).click();
  await page.waitForURL(new URL("/partager/", baseURL).href);
  assert.equal(await page.evaluate(() => document.referrer), "");
  const shareUrl = await page.locator("[data-share-url]").getAttribute("data-share-url");
  assert.doesNotMatch(await page.locator("main").innerText(), /https?:\/\//);
  for (const group of await page.locator("[data-copy-group]").all()) {
    await group.getByRole("button").click();
    await group.getByText("Message copié.").waitFor();
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    const message = await group.locator("textarea").inputValue();
    assert.doesNotMatch(message, /https?:\/\//);
    assert.equal(copied, message + "\n\n" + shareUrl);
    assert.doesNotMatch(copied, /reader@example.com|confirmation|planning|contrat/);
  }
  assert.ok(await page.locator(".qr img").evaluate((img) => img.complete && img.naturalWidth > 0));
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
});

test("sur téléphone, l’adresse seule suffit même sans JavaScript", async (t) => {
  const page = await browser.newPage({ ...phone, baseURL, javaScriptEnabled: false });
  t.after(() => page.close());
  await page.goto("/aide/");
  const fields = page.getByRole("checkbox");
  assert.equal(await fields.count(), 10);
  assert.equal(await page.locator("input:checked").count(), 0);
  await page.getByRole("link", { name: /laisse seulement/ }).click();
  await page.getByLabel("Ton adresse e-mail").fill("mobile@example.com");
  await page.getByRole("button", { name: "Envoyer ma demande" }).click();
  await page.waitForURL("**/confirmation/");
  assert.match(await page.locator("main").innerText(), /rien d’autre à faire/);
  await page.goto("/partager/");
  assert.equal(await page.locator("button:visible").count(), 0);
  assert.equal(await page.locator("textarea:visible").count(), 3);
  assert.equal(await page.getByRole("link", { name: "Ouvrir l’accueil à partager" }).getAttribute("href"),
    await page.locator("[data-share-url]").getAttribute("data-share-url"));
  await page.goto("/faire-le-point/");
  assert.equal(await page.locator("main li").count(), 6);
  assert.equal(await page.locator("form").count(), 0);
});

test("le partage natif transmet uniquement l’accueil après un geste volontaire", async (t) => {
  const page = await browser.newPage({ ...phone, baseURL });
  t.after(() => page.close());
  await page.addInitScript(() => {
    window.shared = [];
    Object.defineProperty(navigator, "share", { value: async (data) => window.shared.push(data) });
  });
  await page.goto("/partager/?test=secret");
  assert.deepEqual(await page.evaluate(() => window.shared), []);
  await page.getByRole("button", { name: "Partager avec un collègue" }).click();
  const url = await page.locator("[data-share-url]").getAttribute("data-share-url");
  assert.equal(new URL(url).pathname, "/");
  assert.equal(new URL(url).search, "");
  assert.deepEqual(await page.evaluate(() => window.shared), [{ title: "Bokebi", url }]);
});

test("premier écran lisible, aucun débordement à partir de 320 px", async (t) => {
  const page = await browser.newPage({ baseURL });
  t.after(() => page.close());
  for (const width of [320, 360, 390, 430, 768, 1280]) {
    const height = width < 360 ? 568 : 640;
    await page.setViewportSize({ width, height });
    for (const route of ["/", "/aide/", "/partager/", "/faire-le-point/", "/informations/privacy/",
      "/informations/legal/", "/informations/contact/", "/informations/ethics/", "/s/old/results/"]) {
      const res = await page.goto(route);
      assert.equal(res.status(), route.startsWith("/s/") ? 410 : 200);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        route + " à " + width + " px");
      assert.equal(await page.locator("h1").count(), 1);
      assert.equal(await page.locator("svg").count(), 0);
      if (route === "/") {
        assert.equal(await page.locator(".hero a").count(), 1);
        const box = await page.locator(".hero .assurance").boundingBox();
        assert.ok(box.y + box.height <= height);
        assert.equal(await page.locator(".faq h3:visible").count(), 8);
        assert.equal(await page.locator(".faq p:visible").count(), 8);
      }
    }
  }
});

test("l’accueil s’adapte à la hauteur visible, y compris après rotation", async (t) => {
  const page = await browser.newPage({ baseURL });
  t.after(() => page.close());
  await page.goto("/");
  for (const [width, height] of [
    [320, 480], [320, 568], [568, 320], [360, 640], [640, 360], [375, 667], [667, 375],
    [390, 844], [844, 390], [430, 932], [932, 430], [768, 1024], [1024, 500],
    [1280, 600], [1366, 768], [1440, 900], [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    const dimensions = width + " × " + height;
    const boxes = await page.locator(".site-header, .hero > *, .hero + .section").evaluateAll(
      (nodes) => nodes.map((node) => node.getBoundingClientRect().toJSON())
    );
    const section = boxes.pop();
    let previousBottom = 0;
    for (const box of boxes) {
      assert.ok(box.top >= previousBottom && box.bottom <= height, dimensions);
      assert.ok(box.left >= 0 && box.right <= width, dimensions);
      previousBottom = box.bottom;
    }
    assert.ok(Math.abs(section.top - height) <= 1, dimensions);
    assert.ok((await page.locator(".hero .primary").boundingBox()).height >= 44, dimensions);
  }

  // Text enlargement must allow a taller hero rather than cutting off the action.
  await page.setViewportSize({ width: 320, height: 480 });
  await page.evaluate(() => { document.documentElement.style.fontSize = "150%"; });
  const action = page.locator(".hero .primary");
  await action.scrollIntoViewIfNeeded();
  await action.click();
  await page.waitForURL("**/aide/");
});
