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

// The panel open on `tab`, its inventory read
const openPanel = async (tab) => {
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
  await page.evaluate(
    async ({ states, inventory, history, tab }) => {
      const later = (ms) => new Promise((done) => setTimeout(done, ms));
      document.scrollingElement.style.overflowAnchor = "none";
      await customElements.whenDefined("proxmox-panel");
      const el = document.createElement("proxmox-panel");
      el.panel = { url_path: "proxmox", config: { version: "test" } };
      el.route = { path: `/${tab}` };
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
    },
    { states, inventory, history, tab },
  );
  return page;
};

test("the inventory read again keeps the scroll position", { skip: !browser && "no Chromium" }, async () => {
  const page = await openPanel("vms");
  const out = await page.evaluate(async () => {
    const later = (ms) => new Promise((done) => setTimeout(done, ms));
    const el = document.querySelector("proxmox-panel");
    window.scrollTo(0, 1e6);
    await later(100);
    const drawn = el.shadowRoot.querySelector("main");
    const state = () => [window.scrollY, document.scrollingElement.scrollHeight, el.hasAttribute("pf-folded"), el.style.minHeight];
    const before = state();
    await el._load();
    await later(200);
    return { redrawn: !drawn.isConnected, before, after: state() };
  });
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

test("a reading that moves writes only what shows it: the other rows, the focus and the listeners stay", { skip: !browser && "no Chromium" }, async () => {
  const code = readFileSync(new URL("../src/proxmox-panel/keep-drawn.js", import.meta.url), "utf8").replace(/^export /gm, "");
  const page = await browser.newPage();
  await page.addScriptTag({ content: `${code}\nwindow.patch = proxmoxPatchHtml;` });
  const out = await page.evaluate(() => {
    const row = ([id, cpu]) => `<div class="row"><button data-item="${id}" data-press="stop">Stop</button><span>${cpu} %</span></div>`;
    const html = (rows) => rows.map(row).join("");
    let was = "";
    const draw = (rows) => {
      window.patch(document.body, was, html(rows));
      was = html(rows);
      return document.body.innerHTML === was;
    };
    const button = (id) => document.querySelector(`[data-item="${id}"]`);
    draw([["a", 1], ["b", 2]]);
    const b = button("b");
    b.focus();
    const moved = [draw([["a", 5], ["b", 7]]), document.activeElement === b, b.nextSibling.textContent];
    const added = [draw([["c", 1], ["a", 5], ["b", 7]]), document.activeElement === b];
    // Sorted otherwise: a button never becomes the one of another machine
    const sorted = [draw([["b", 9], ["a", 5], ["c", 1]]), document.activeElement === document.body || document.activeElement.dataset.item === "b", b.dataset.item];
    // Whatever changes, the page is the one drawn whole
    let seed = 7;
    const rnd = (n) => (seed = (seed * 48271) % 2147483647) % n;
    let rows = [];
    let wrong = 0;
    for (let n = 0; n < 300; n++) {
      if (rnd(3)) rows.splice(rnd(rows.length + 1), 0, [n, rnd(9)]);
      else rows.splice(rnd(rows.length + 1), 1 + rnd(3));
      if (rows.length) rows[rnd(rows.length)] = [rows[rnd(rows.length)][0], rnd(9)];
      if (!rnd(7)) rows = rows.toReversed();
      if (!draw(rows)) wrong++;
    }
    return { moved, added, sorted, wrong };
  });
  assert.deepEqual(out, { moved: [true, true, "7 %"], added: [true, true], sorted: [true, true, "b"], wrong: 0 });
  await page.close();
});

test("a CPU reading keeps the panel's focus, and a press acts once", { skip: !browser && "no Chromium" }, async () => {
  const page = await openPanel("containers");
  const out = await page.evaluate(async () => {
    const el = document.querySelector("proxmox-panel");
    const root = el.shadowRoot;
    const name = root.querySelector('#tab-containers .body [data-action="expand"]');
    name.focus();
    const states = Object.fromEntries(Object.entries(el._hass.states).map(([id, s]) => [id, /cpu/.test(id) && !Number.isNaN(Number(s.state)) ? { ...s, state: String(Number(s.state) + 3) } : s]));
    const text = root.querySelector("#tab-containers .body").textContent;
    el.hass = { ...el._hass, states };
    const kept = root.activeElement === name;
    let calls = 0;
    el._action = () => calls++;
    name.click();
    return { changed: root.querySelector("#tab-containers .body").textContent !== text, kept, calls };
  });
  assert.deepEqual(out, { changed: true, kept: true, calls: 1 });
  await page.close();
});
