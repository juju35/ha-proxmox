// The page does not go back to its top when the inventory is read again (skipped without Chromium, but not in CI): the panel is drawn
// with empty tabs, filled a moment later.
// Without the browser's scroll anchoring, which hides the jump in Chromium.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { history, inventory, NOW, states } from "../scripts/mock-states.mjs";

let chromium;
try {
  ({ chromium } = await import("playwright"));
} catch (err) {
  if (process.env.CI) throw err;
}
const browser = await chromium?.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}).catch((err) => {
  if (process.env.CI) throw err;
  return null;
});
test.after(() => browser?.close());

const ORIGIN = "http://ha.test";
const frontend = new URL("../custom_components/proxmox_panel/frontend/", import.meta.url);

test("the inventory read again keeps the scroll position", { skip: !browser && "no Chromium" }, async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 300 } });
  await page.clock.setFixedTime(NOW);
  await page.route(`${ORIGIN}/**`, (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/") return route.fulfill({ contentType: "text/html", body: '<!doctype html><body style="margin:0"></body>' });
    if (!path.endsWith(".js")) return route.fulfill({ status: 404, body: "" });
    return route.fulfill({ contentType: "text/javascript", body: readFileSync(new URL(path.slice(1), frontend), "utf8") });
  });
  await page.goto(ORIGIN);
  await page.addScriptTag({ url: "/proxmox-panel.js", type: "module" });
  const out = await page.evaluate(
    async ({ states, inventory, history }) => {
      const later = (ms) => new Promise((done) => setTimeout(done, ms));
      document.scrollingElement.style.overflowAnchor = "none";
      await customElements.whenDefined("proxmox-panel");
      const el = document.createElement("proxmox-panel");
      el.panel = { url_path: "proxmox", config: { version: "test" } };
      el.route = { path: "/vms" };
      el.hass = {
        states,
        language: "en",
        locale: { language: "en" },
        user: { is_admin: true },
        themes: {},
        connection: { subscribeMessage: async () => () => {} },
        callWS: async (msg) => (msg.type === "proxmox_panel/inventory" ? inventory : msg.type.startsWith("history/") ? history : {}),
      };
      document.body.append(el);
      await later(500);
      window.scrollTo(0, 1e6);
      await later(100);
      const drawn = el.shadowRoot.querySelector("main");
      const state = () => [window.scrollY, document.scrollingElement.scrollHeight, el.hasAttribute("pf-folded"), el.style.minHeight];
      const before = state();
      await el._load();
      await later(200);
      return { redrawn: !drawn.isConnected, before, after: state() };
    },
    { states, inventory, history },
  );
  assert.ok(out.redrawn && out.before[0] > 0, "drawn again, on a scrolled page");
  assert.deepEqual(out.after, out.before);
});

test("a drawing in place keeps the nodes and the focus, and binds each listener once", { skip: !browser && "no Chromium" }, async () => {
  const source = readFileSync(new URL("../src/proxmox-cards/in-place-redraw.js", import.meta.url), "utf8");
  const code = source.match(/\/\/ ── In-place redraw ──[\s\S]*?rcMorphChildren\(el, next\.content\);\n\};/)[0].replace(/^export /gm, "");
  const page = await browser.newPage();
  await page.addScriptTag({ content: `${code}\nwindow.rc = { rcMorph, rcOn };` });
  const out = await page.evaluate(() => {
    const { rcMorph, rcOn } = window.rc;
    const card = document.body;
    let taps = 0;
    const draw = (rows) => {
      rcMorph(card, rows.map(([id, text]) => `<button data-id="${id}">${text}</button>`).join(""));
      for (const el of card.querySelectorAll("button:not([data-rc-own])")) rcOn(el, "click", () => (taps += 1));
    };
    draw([["a", 1], ["b", 2]]);
    const b = card.querySelector('[data-id="b"]');
    b.focus();
    const own = document.createElement("button");
    own.setAttribute("data-rc-own", "");
    card.append(own);
    draw([["a", 1], ["b", 3]]);
    draw([["c", 0], ["a", 1], ["b", 4]]);
    const focused = document.activeElement === b;
    b.click();
    return { taps, focused, kept: b.isConnected, own: own.isConnected, text: [...card.children].map((el) => el.textContent).join() };
  });
  assert.deepEqual(out, { taps: 1, focused: true, kept: true, own: true, text: "0,1,4," });
  await page.close();
});
