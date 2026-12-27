// The Lovelace cards: what each one shows, the actions kept for administrators, the editors' YAML.
import assert from "node:assert/strict";
import { test } from "node:test";
import { inventory, states } from "../scripts/mock-states.mjs";
import { cards, common } from "./load.mjs";

const inv = { ...JSON.parse(JSON.stringify(inventory)), confirm_actions: true };
const hass = (admin = true, calls = []) => ({
  states,
  language: "en",
  user: { is_admin: admin },
  callWS: async (msg) => (msg.type === "proxmox_panel/cards" ? inv : {}),
  callService: async (...args) => calls.push(args),
});

const make = async (Cls, config, h = hass()) => {
  cards.resetInventory();
  await cards.loadInventory(h);
  const card = new Cls();
  card.setConfig(config);
  card._hass = h;
  card._langLoaded = "en";
  return card;
};

test("node card: rings, machines running first, storage, actions for administrators only", async () => {
  const card = await make(cards.ProxmoxCard, {});
  const html = card._card();
  assert.match(html, /pve1/);
  // Gauges as System Hub's System Monitor card: whole percentages, blue then orange then red
  assert.match(html, /class="gauge ok"[^>]*>[\s\S]*?<b>23%<\/b>/);
  assert.match(html, /class="gauges"/);
  // Sections: icon, name, running / all, chevron; unfolded by default
  assert.match(html, /data-section="vm" aria-expanded="true">[\s\S]*?VMs<\/span><span class="aside">2\/4<\/span>/);
  assert.match(html, /data-section="container" aria-expanded="true">[\s\S]*?Containers<\/span><span class="aside">5\/6 · More: 1<\/span>/);
  // Storage: name, used / total and percentage, the bar under them
  assert.match(html, /class="vol [a-z]*"[\s\S]*?local-lvm<\/span><span class="v">[^<]*GiB[^<]*%<\/span>/);
  assert.ok(html.indexOf("docker-host") < html.indexOf("win11"), "running before stopped");
  assert.match(html, /local-lvm/);
  assert.doesNotMatch(html, /usb-archive/, "inactive storage left out");
  assert.match(html, /data-press="start"/);
  const user = await make(cards.ProxmoxCard, {}, hass(false));
  assert.doesNotMatch(user._card(), /data-action="press"/);
});

test("node card options: max items, stopped machines, sections, title", async () => {
  const card = await make(cards.ProxmoxCard, { max_items: 2, show_stopped: false, show_storage: false, show_vms: false, show_title: false });
  const html = card._card();
  assert.match(html, /More: 3/);
  assert.doesNotMatch(html, /test-debian/);
  assert.doesNotMatch(html, /local-lvm/);
  assert.doesNotMatch(html, /data-section="vm"/);
  assert.doesNotMatch(html, /class="n">pve1/);
  const missing = await make(cards.ProxmoxCard, { node: "pve9" });
  assert.match(missing._card(), /No Proxmox VE node found/);
  const byName = await make(cards.ProxmoxCard, { node: "PVE1" });
  assert.match(byName._card(), /pve1/);
});

test("mini card: one line per node, zoom to the full card", async () => {
  const card = await make(cards.ProxmoxMiniCard, {});
  let html = card._card();
  assert.match(html, /VMs 2\/4 · Containers 5\/6/);
  assert.match(html, /CPU 23%/);
  assert.match(html, /data-action="zoom"/);
  assert.doesNotMatch(html, /class="gauges"/);
  card._zoomed = true;
  html = card._card();
  assert.match(html, /class="gauges"/);
  // The expanded view keeps the button (collapse), in the banner's corner like the compact view's.
  assert.match(html, /class="banner[^"]*">[\s\S]*<button class="zoom" data-action="zoom"[^>]*aria-label="Back to the compact view"/);
  card._config = { ...card._config, illustration: false };
  assert.match(card._card(), /^<button class="zoom plain" data-action="zoom"/);
  const noZoom = await make(cards.ProxmoxMiniCard, { zoom: false });
  assert.doesNotMatch(noZoom._card(), /data-action="zoom"/);
});

test("the banner's status pill follows the header icon: online, machines running when some are stopped, offline, the machine's state", async () => {
  const pills = (html) => [...html.match(/<div class="htext">([\s\S]*?)<\/div><\/div>/)[1].matchAll(/class="pill ([a-z]+)"[^>]*title="([^"]*)"/g)].map((m) => `${m[1]}:${m[2]}`);
  assert.deepEqual(pills((await make(cards.ProxmoxCard, {}))._card()), ["st:Running: 7/10", "warn:Update available"]);
  assert.deepEqual(pills((await make(cards.ProxmoxMiniCard, { node: "pve1" }))._card()), ["st:Running: 7/10", "warn:Update available"]);
  const down = { ...hass(), states: { ...states, "sensor.pve1_status": { state: "offline", attributes: {} } } };
  assert.deepEqual(pills((await make(cards.ProxmoxCard, {}, down))._card()), ["st:Offline", "warn:Update available"]);
  assert.deepEqual(pills((await make(cards.ProxmoxGuestCard, { guest: 102 }))._card()), ["st:Running"]);
  assert.deepEqual(pills((await make(cards.ProxmoxGuestMiniCard, { guest: 205 }))._card()), ["st:Stopped"]);
  assert.deepEqual(pills((await make(cards.ProxmoxGuestMiniCard, { guests: [102, 202, 101] }))._card()), ["st:Running: 2/3"]);
  // The status pill right after the title, then the other ones (the card measures whether they fit there)
  const html = (await make(cards.ProxmoxMiniCard, { node: "pve1" }))._card();
  assert.match(html, /<div class="tl"><span class="n">pve1<\/span><span class="pills"><span class="pill st"[\s\S]*?<\/span><\/span><span class="pills more"><button class="pill warn"[\s\S]*?<\/button><\/span><\/div>/);
  assert.doesNotMatch((await make(cards.ProxmoxGuestCard, { guest: 102 }))._card(), /pills more/);
});

test("the pills sit after the whole title or under the subtitle, decided by measure, never by a fixed width", async () => {
  const style = cards.ProxmoxCard.STYLE;
  // Beside the title by default; the other pills, then all of them, on a line under the subtitle; their dots only.
  assert.match(style, /\.t \{[^}]*grid-template-areas:"n p m \." "s s s s"/);
  assert.match(style, /\.t\.more-below \{ grid-template-areas:"n p \. \." "s s s s" "m m m m"; \}/);
  assert.match(style, /\.t\.below \{ grid-template-areas:"n n n n" "s s s s" "p m \. \."; \}/);
  // The only width rule left for the pills: their dots only on a card of 200 px or less.
  assert.doesNotMatch(style, /px-head \(max-width/);
  assert.match(style, /@container px-card \(max-width: 200px\) \{ \.banner \.pill \{ padding:4px; \}/);
  // The classic header puts its pills in the same title row.
  const classic = (await make(cards.ProxmoxGuestCard, { guest: 102, illustration: false }))._card();
  assert.match(classic, /<div class="t"><div class="tl"><span class="n">[^<]*<\/span><span class="pills"><span title="Running" class="pill good">Running<\/span>/);
  // A node's classic header: the status pill first, then the update apart, each with its label in its title.
  const node = (await make(cards.ProxmoxCard, { illustration: false }))._card();
  assert.match(node, /<span class="pills"><span title="Online" class="pill good">Online<\/span><\/span><span class="pills more"><button class="pill warn"[^>]*title="Update available"/);
  // The classic pills get a dot in their tone, the label hidden when only the dots fit.
  assert.match(style, /\.head \.t \.pill::before \{ content:""; width:6px; height:6px; border-radius:50%; background:var\(--c\);/);
  assert.match(style, /\.head \.t\.dot-only \.pill, \.head \.t\.more-dot \.more \.pill \{ font-size:0;/);
  // Both labels do not fit: the update keeps only its dot, the status pill its label; then every pill as a dot.
  assert.match(style, /\.t\.dot-only \.pill \.txt, \.t\.more-dot \.more \.pill \.txt \{ position:absolute;/);
  assert.match(cards.ProxmoxCard.prototype._measurePill.toString(), /\["", "more-dot", "dot-only"\]/);
  // A card that fits nothing never throws in a page without layout (no getComputedStyle): the measure just stops.
  const el = await make(cards.ProxmoxCard, {});
  assert.doesNotThrow(() => el._fitPill());
});

test("a refresh keeps the same <ha-card>, so the page keeps its scroll position", async () => {
  const card = await make(cards.ProxmoxCard, {});
  const kept = { innerHTML: "" };
  const written = card.shadowRoot.innerHTML;
  card.shadowRoot.querySelector = (selector) => (selector === "ha-card" ? kept : null);
  card._message = { tone: "good", text: "Drawn in place" };
  card._update();
  assert.match(kept.innerHTML, /Drawn in place/);
  assert.equal(card.shadowRoot.innerHTML, written, "the card element is not created again");
});

test("no rewrite under a press: drawn by the click, or once released", async () => {
  const card = await make(cards.ProxmoxCard, {});
  card._update(true);
  const before = card.shadowRoot.innerHTML;
  card._onPressStart();
  card._message = { tone: "ok", text: "Held under the pointer" };
  card._update(true);
  assert.equal(card.shadowRoot.innerHTML, before, "no rewrite under the pointer");
  card._onPressEnd();
  await new Promise((r) => setTimeout(r, 5));
  assert.match(card.shadowRoot.innerHTML, /Held under the pointer/, "drawn once released");
  assert.equal(card._pressing, false);
  card.disconnectedCallback();
});

test("mini card: a tap elsewhere (pointer) folds the zoom, not a drag that ends outside; leaving the page too", async () => {
  const card = await make(cards.ProxmoxMiniCard, {});
  card.connectedCallback();
  card._zoomed = true;
  // Pressed in the card and released outside of it (a slider dragged out): nothing folds.
  card._outside.tap({ composedPath: () => [card] });
  assert.equal(card._zoomed, true);
  // A tap on a spot that sends no click (iOS): the pointer alone folds it.
  card._outside.tap({ composedPath: () => [] });
  assert.equal(card._zoomed, false);
  // Left zoomed and back on the page: compact.
  card._zoomed = true;
  card.disconnectedCallback();
  card.connectedCallback();
  assert.equal(card._zoomed, false);
  assert.doesNotMatch(card._card(), /class="gauges"/);
  card.disconnectedCallback();
});

test("machine card: a running VM, a stopped container, a missing one", async () => {
  const vm = await make(cards.ProxmoxGuestCard, { guest: 102 });
  let html = vm._card();
  assert.match(html, /docker-host/);
  // The uptime is counted from the mock states' fixed time to now: its number of days grows.
  assert.match(html, /VM 102 · pve1 · Up for \d+ days/);
  assert.match(html, /<b>77%<\/b>/);
  assert.match(html, /Download 525 GiB/);
  assert.match(html, /data-press="pause"/);
  assert.doesNotMatch(html, /data-press="start"/);
  const ct = await make(cards.ProxmoxGuestCard, { guests: [205, "nowhere"] });
  html = ct._card();
  assert.match(html, /Container 205/);
  assert.match(html, /data-press="start"/);
  assert.doesNotMatch(html, /class="gauges"/);
  assert.match(html, /Not found in Proxmox VE: nowhere/);
  const empty = await make(cards.ProxmoxGuestCard, {});
  assert.match(empty._card(), /Choose a virtual machine or a container/);
});

test("machine mini card: bars when running, a quick start when stopped (administrators)", async () => {
  const card = await make(cards.ProxmoxGuestMiniCard, { guests: [102, 205] });
  const html = card._card();
  assert.match(html, /RAM 77%/);
  assert.match(html, /data-item="dev_205" data-press="start"/);
  const user = await make(cards.ProxmoxGuestMiniCard, { guests: [205] }, hass(false));
  assert.doesNotMatch(user._card(), /data-press/);
});

test("an action that stops is confirmed, then pressed; a non-administrator presses nothing", async () => {
  const calls = [];
  const card = await make(cards.ProxmoxGuestCard, { guest: 202 }, hass(true, calls));
  card._action("press", { item: "dev_202", press: "restart" });
  assert.equal(calls.length, 0);
  assert.match(card._card(), /Restart: jellyfin\?/);
  await card._action("confirmed", {});
  assert.deepEqual(calls.map((c) => c[3].entity_id), ["button.ct_jellyfin_restart"]);
  card._action("press", { item: "dev_202", press: "snapshot_create" });
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(calls.length, 2);
  clearTimeout(card._messageTimer);
  const userCalls = [];
  const user = await make(cards.ProxmoxGuestCard, { guest: 202 }, hass(false, userCalls));
  await user._action("press", { item: "dev_202", press: "snapshot_create" });
  assert.equal(userCalls.length, 0);
});

test("no integration: the card says so", async () => {
  cards.resetInventory();
  const h = { ...hass(), callWS: async () => Promise.reject({ code: "unknown_command" }) };
  await cards.loadInventory(h);
  const card = new cards.ProxmoxCard();
  card.setConfig({});
  card._hass = h;
  assert.match(card._card(), /Add the Proxmox Panel integration/);
});

test("the guest editor writes guest for one machine and guests for several", () => {
  const Editor = customElements.get("proxmox-guest-card-editor");
  const e = new Editor();
  assert.deepEqual({ ...e._toForm({ guest: 102 }) }, { guests: ["102"] });
  assert.deepEqual(e._clean(e._fromForm({ guests: ["102"] })), { guest: 102 });
  assert.deepEqual(e._clean(e._fromForm({ guests: ["100", "202"] })), { guests: [100, 202] });
  assert.deepEqual(e._clean({ show_network: true, show_title: false }), { show_title: false });
});

// Two Proxmox VE servers that are not a cluster, each numbering its machines from 100 (juju35/ha-proxmox#40)
const twoServers = () => {
  const data = JSON.parse(JSON.stringify(inv));
  const vm = data.vm.find((g) => g.key === "100");
  data.entries.push({ entry_id: "e9", title: "proxmox2", state: "loaded", loaded: true });
  data.node.push({ ...data.node[0], id: "dev_pve2", name: "pve2", entry_id: "e9", key: "node/pve2" });
  data.vm.push({ ...vm, id: "dev_pve2_100", name: "vm2", entry_id: "e9", node: "dev_pve2" }, { ...vm, id: "dev_pve2_100s", name: "vm2", entry_id: "e9", node: "dev_pve2", source: "sensors" });
  return { data, vm };
};
const hassWith = (data) => ({ ...hass(), callWS: async (msg) => (msg.type === "proxmox_panel/cards" ? data : {}) });

test("guest cards pick the server of a VMID used on two servers: node, server/VMID, a warning otherwise", async () => {
  const { data, vm } = twoServers();
  const h = hassWith(data);
  // A VMID on two servers shows no machine picked at random, but which servers have it
  for (const Card of [cards.ProxmoxGuestCard, cards.ProxmoxGuestMiniCard]) {
    const ambiguous = (await make(Card, { guest: 100 }, h))._card();
    assert.doesNotMatch(ambiguous, new RegExp(`class="n"[^>]*>(${vm.name}|vm2)<`));
    assert.match(ambiguous, /class="note bad">100 exists on pve1, pve2: write pve1\/100 or set node/);
  }
  const mixed = (await make(cards.ProxmoxGuestMiniCard, { guests: [100, 102] }, h))._card();
  assert.match(mixed, /class="note bad">100 exists on/);
  assert.doesNotMatch(mixed, /Not found/);
  for (const config of [{ guest: 100, node: "pve2" }, { guest: "pve2/100" }, { guest: "proxmox2/100" }, { guest: "e9/100" }, { guests: ["PVE2/100"] }]) {
    const html = (await make(cards.ProxmoxGuestCard, config, h))._card();
    assert.match(html, /class="n">vm2</, JSON.stringify(config));
    assert.doesNotMatch(html, /exists on/, JSON.stringify(config));
  }
  assert.match((await make(cards.ProxmoxGuestCard, { guest: "pve1/100" }, h))._card(), new RegExp(`class="n">${vm.name}<`));
  assert.match((await make(cards.ProxmoxGuestCard, { guest: "pve9/100" }, h))._card(), /Not found in Proxmox VE: pve9\/100/);
  // The same machine listed by Proxmox VE and Proxmox Extended Sensors is one server: no warning
  assert.doesNotMatch((await make(cards.ProxmoxGuestCard, { guest: 100, node: "pve2" }, h))._card(), /exists on/);
  assert.doesNotMatch((await make(cards.ProxmoxGuestCard, { guest: 102 }, h))._card(), /exists on/);
});

test("two servers on the default host name are told apart by their entry; one server seen by two integrations is one", async () => {
  const { data, vm } = twoServers();
  data.entries[0].title = "proxmox1";
  for (const n of data.node) n.name = "pve";
  const h = hassWith(data);
  assert.match((await make(cards.ProxmoxGuestCard, { guest: 100 }, h))._card(), /100 exists on proxmox1, proxmox2: write proxmox1\/100/);
  assert.match((await make(cards.ProxmoxGuestCard, { guest: "proxmox2/100" }, h))._card(), /class="n">vm2</);
  assert.deepEqual(
    customElements.get("proxmox-guest-card-editor").options(data).filter((o) => o.value.endsWith("/100")).map((o) => o.value),
    ["proxmox1/100", "proxmox2/100"],
  );
  // One server, its node named "Node pve" by the custom Proxmox VE and "pve" by Proxmox Extended Sensors
  const one = JSON.parse(JSON.stringify(inv));
  one.entries.push({ entry_id: "e2", title: "Proxmox Extended Sensors", state: "loaded", loaded: true, source: "sensors" });
  one.node.push({ ...one.node[0], id: "dev_s_pve", name: "Node pve", entry_id: "e2", key: "pve", source: "sensors" });
  one.vm.push({ ...vm, id: "dev_s_100", entry_id: "e2", node: "dev_s_pve", source: "sensors" });
  assert.doesNotMatch((await make(cards.ProxmoxGuestCard, { guest: 100 }, hassWith(one)))._card(), /exists on/);
  assert.ok(customElements.get("proxmox-guest-card-editor").options(one).some((o) => o.value === "100"));
});

test("the guest editor stores server/VMID for a VMID used on two servers", async () => {
  const { data, vm } = twoServers();
  const options = customElements.get("proxmox-guest-card-editor").options(data);
  assert.deepEqual(
    options.filter((o) => o.value.endsWith("100")),
    [
      { value: "pve1/100", label: `100 · ${vm.name} · pve1` },
      { value: "pve2/100", label: "100 · vm2 · pve2" },
    ],
  );
  assert.ok(options.some((o) => o.value === "102" && o.label.startsWith("102 · ")));
  const e = new (customElements.get("proxmox-guest-card-editor"))();
  assert.deepEqual(e._clean(e._fromForm({ guests: ["pve2/100"] })), { guest: "pve2/100" });
  // With node set, the machines of that server only, by their VMID
  const onPve2 = customElements.get("proxmox-guest-card-editor").options(data, "pve2");
  assert.deepEqual(onPve2.map((o) => o.value), ["100"]);
  // The node field shows up with several servers only, for both guest editors
  for (const [h, expected] of [[hassWith(data), true], [hass(), false]]) {
    cards.resetInventory();
    await cards.loadInventory(h);
    for (const tag of ["proxmox-guest-card-editor", "proxmox-guest-mini-card-editor"]) {
      const ed = new (customElements.get(tag))();
      ed._hass = h;
      ed._config = {};
      const node = ed._fields().find((f) => f.name === "node");
      assert.equal(!!node, expected, tag);
      if (node) assert.deepEqual(node.selector.select.options.map((o) => o.value), ["", "pve1", "pve2"]);
    }
  }
});

test("the mini card editor offers the node card options its zoomed view uses, plus zoom", async () => {
  await make(cards.ProxmoxCard, {});
  const names = (tag) => {
    const e = new (customElements.get(tag))();
    e._hass = hass();
    e._config = {};
    return e._schema().flatMap((s) => (s.schema ? s.schema : [s]).map((x) => x.name));
  };
  const full = names("proxmox-card-editor");
  const mini = names("proxmox-mini-card-editor");
  for (const n of ["node", "title", "show_vms", "show_containers", "show_storage", "show_stopped", "show_actions", "max_items", "collapsed", "show_title", "show_subtitle", "language"]) {
    assert.ok(full.includes(n), `full: ${n}`);
    assert.ok(mini.includes(n), `mini: ${n}`);
  }
  assert.ok(mini.includes("zoom") && !full.includes("zoom"));
  const e = new (customElements.get("proxmox-mini-card-editor"))();
  assert.deepEqual(e._clean({ zoom: true, show_vms: false, max_items: 5, collapsed: false }), { show_vms: false });
  assert.deepEqual(e._clean({ max_items: 8, collapsed: true }), { max_items: 8, collapsed: true });
});

test("every card is offered in the card picker", () => {
  const types = window.customCards.map((c) => c.type);
  for (const t of ["proxmox-card", "proxmox-mini-card", "proxmox-guest-card", "proxmox-guest-mini-card"]) assert.ok(types.includes(t), t);
});

test("title: replaces the name of a single node or machine, and the mini card's header over several nodes (#7)", async () => {
  const one = await make(cards.ProxmoxCard, { title: "Proxmox" });
  assert.match(one._card(), /class="n">Proxmox</);
  assert.doesNotMatch(one._card(), /class="n">pve1</);
  const mini = await make(cards.ProxmoxMiniCard, { title: "Homelab" });
  assert.match(mini._card(), /class="n">Homelab</);
  const guest = await make(cards.ProxmoxGuestCard, { guest: 102, title: "Docker" });
  assert.match(guest._card(), /class="n">Docker</);
  // Several machines: each keeps its name, the title goes on the banner summing them up (none without it)
  const two = await make(cards.ProxmoxGuestCard, { guests: [100, 102], title: "Docker" });
  assert.match(two._card(), /class="banner[^"]*">[\s\S]*?class="n">Docker</);
  const classic = await make(cards.ProxmoxGuestCard, { guests: [100, 102], title: "Docker", illustration: false });
  assert.doesNotMatch(classic._card(), /class="n">Docker</);
});

test("illustrated header: rack in the state's colour, night, classic header with illustration: false", async () => {
  // pve1 online with some machines stopped: a warning, the server icon with the Proxmox logo on it
  const node = await make(cards.ProxmoxCard, {});
  let html = node._card();
  assert.match(html, /class="banner warn"/);
  assert.match(html, /class="brand"/);
  assert.match(html, /class="px-scene"/);
  assert.equal((html.match(/class="head"/g) || []).length, 0, "the banner replaces the node's header");
  // Unique gradient ids per card
  const other = await make(cards.ProxmoxCard, {});
  assert.notEqual(html.match(/px-sheen-\d+/)[0], other._card().match(/px-sheen-\d+/)[0]);
  // Night: forced, else the dark mode alone (a light theme keeps the day picture after sunset)
  assert.match((await make(cards.ProxmoxCard, { illustration_theme: "night" }))._card(), /class="banner warn night"/);
  const sunDown = hass();
  sunDown.states = { ...states, "sun.sun": { state: "below_horizon", attributes: {} } };
  assert.doesNotMatch((await make(cards.ProxmoxCard, {}, sunDown))._card(), /banner[^"]*night/);
  sunDown.themes = { darkMode: true };
  assert.match((await make(cards.ProxmoxCard, {}, sunDown))._card(), /class="banner warn night"/);
  assert.doesNotMatch((await make(cards.ProxmoxCard, { illustration_theme: "day" }, sunDown))._card(), /banner[^"]*night/);
  // Home Assistant's dark mode: night while the sun is up too, unless forced to day
  const darkDay = hass();
  darkDay.states = { ...states, "sun.sun": { state: "above_horizon", attributes: {} } };
  darkDay.themes = { darkMode: true };
  assert.match((await make(cards.ProxmoxCard, {}, darkDay))._card(), /class="banner warn night"/);
  assert.doesNotMatch((await make(cards.ProxmoxCard, { illustration_theme: "day" }, darkDay))._card(), /banner[^"]*night/);
  // A running machine, a stopped one
  assert.match((await make(cards.ProxmoxGuestCard, { guest: 102 }))._card(), /class="banner ok"/);
  assert.match((await make(cards.ProxmoxGuestCard, { guest: 205 }))._card(), /class="banner idle"/);
  // Node down
  const down = hass();
  down.states = { ...states, "sensor.pve1_status": { state: "offline", attributes: {} } };
  assert.match((await make(cards.ProxmoxMiniCard, { node: "pve1" }, down))._card(), /class="banner err"/);
  // Classic header
  html = (await make(cards.ProxmoxCard, { illustration: false }))._card();
  assert.doesNotMatch(html, /class="banner/);
  assert.match(html, /class="head"/);
  assert.doesNotMatch(html, /px-cable/);
});

test("banner uplink: packets flowing (running), slower (warning), red dashes blinking (node down), still (stopped)", async () => {
  assert.deepEqual(
    ["ok", "warn", "err", "idle", "unknown"].map((s) => cards.uplinkMode(s)),
    ["flow", "slow", "cut", "still", "still"],
  );
  const cable = (html) => html.match(/class="px-cable (\w+)"/)?.[1];
  assert.equal(cable((await make(cards.ProxmoxGuestCard, { guest: 102 }))._card()), "flow");
  assert.equal(cable((await make(cards.ProxmoxCard, {}))._card()), "slow");
  assert.equal(cable((await make(cards.ProxmoxGuestCard, { guest: 205 }))._card()), "still");
  const down = hass();
  down.states = { ...states, "sensor.pve1_status": { state: "offline", attributes: {} } };
  assert.equal(cable((await make(cards.ProxmoxMiniCard, { node: "pve1" }, down))._card()), "cut");
  assert.equal(cable((await make(cards.ProxmoxGuestMiniCard, { guest: 102 }))._card()), "flow");
  // The cable sits in the banner, before the rack drawn over its end
  assert.match((await make(cards.ProxmoxCard, {}))._card(), /class="px-ground"><\/div><div class="px-cable slow"[^>]*><\/div><svg class="px-scene"/);
});

test("sections: a click folds and unfolds; collapsed starts folded and a tap elsewhere folds them again (#7)", async () => {
  const card = await make(cards.ProxmoxCard, {});
  const click = (section) => card._action("fold", { section }, { stopPropagation() {} });
  click("vm");
  let html = card._card();
  assert.match(html, /data-section="vm" aria-expanded="false"/);
  assert.doesNotMatch(html, /docker-host/);
  assert.match(html, /nginx-proxy/);
  click("vm");
  assert.match(card._card(), /docker-host/);
  const folded = await make(cards.ProxmoxCard, { collapsed: true });
  folded.connectedCallback();
  html = folded._card();
  assert.match(html, /data-section="vm" aria-expanded="false"/);
  assert.match(html, /data-section="storage" aria-expanded="false"/);
  assert.doesNotMatch(html, /local-lvm/);
  folded._action("fold", { section: "storage" }, { stopPropagation() {} });
  assert.match(folded._card(), /local-lvm/);
  folded._foldWatch.tap({ composedPath: () => [] });
  assert.doesNotMatch(folded._card(), /local-lvm/);
  folded.disconnectedCallback();
});

test("node card shows the health band (temperature, score, state)", async () => {
  const card = await make(cards.ProxmoxCard, {});
  const html = card._card();
  assert.match(html, /class="m health"/);
  assert.match(html, /54 °C/);
  assert.match(html, /class="pill good">Healthy</);
});

test("a card that leaves the page with a confirmation open closes it without pressing", async () => {
  const calls = [];
  const card = await make(cards.ProxmoxGuestCard, { guest: 202 }, hass(true, calls));
  card._action("press", { item: "dev_202", press: "restart" });
  assert.match(card._card(), /Restart: jellyfin\?/);
  card.disconnectedCallback();
  assert.doesNotMatch(card._card(), /Restart: jellyfin\?/);
  assert.equal(calls.length, 0);
});

test("sidebar count: the nodes down plus the machines unavailable on a node that is up", async () => {
  const { inventory, states } = await import("../scripts/mock-states.mjs");
  const { common } = await import("./load.mjs");
  assert.equal(common.proxmoxProblems({ states }, inventory), 0);
  const vm = inventory.vm[0];
  const off = { state: "unavailable", attributes: {} };
  const gone = { ...states, [vm.entities.status]: off, [vm.entities.running]: off };
  assert.equal(common.proxmoxProblems({ states: gone }, inventory), 1);
  // The node down: counted once, its machines with it
  const down = { ...gone, "sensor.pve1_status": { state: "offline", attributes: {} } };
  assert.equal(common.proxmoxProblems({ states: down }, inventory), 1);
  assert.equal(common.proxmoxProblems({ states }, null), 0);
});

test("charter: no filled button — an outline on a see-through face for the main, neutral and dangerous actions", () => {
  const css = common.PROXMOX_SHARED_STYLE;
  // Every rule that styles a button (outside of hover) leaves its face see-through.
  for (const [, sel, body] of css.matchAll(/([^{}]*\.act\b[^{}]*)\{([^}]*)\}/g)) {
    if (/:hover/.test(sel)) continue;
    const bg = body.match(/background(?:-color)?:\s*([^;]+)/);
    if (bg) assert.equal(bg[1].trim(), "transparent", `${sel.trim()} is filled: ${bg[1]}`);
  }
  const rule = (sel) => css.match(new RegExp(`(?:^|[}\\s])${sel.replace(/[.()[\]]/g, "\\$&")} \\{([^}]*)\\}`))?.[1] ?? "";
  assert.match(rule(".act"), /border-radius:18px/);
  assert.match(rule(".act"), /border:1px solid color-mix\(in srgb, var\(--px-accent\) 60%, transparent\)/);
  assert.match(rule(".act.quiet"), /border-color:color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/);
  assert.match(rule(".act.bad"), /border-color:color-mix\(in srgb, var\(--tone-bad\) 60%, transparent\)/);
  assert.match(rule(".act:hover:not([disabled])"), /8%, transparent\)/);
});

test("the header's button opens the panel on the card's tab, only with the panel (administrators)", async () => {
  const withPanel = { ...hass(), panels: { proxmox: {} } };
  const href = (html) => [...html.matchAll(/<a class="open-panel[^"]*" href="([^"]+)" title="Open the panel"/g)].map((m) => m[1]);
  assert.deepEqual(href((await make(cards.ProxmoxCard, {}, withPanel))._card()), ["/proxmox/nodes"]);
  assert.deepEqual(href((await make(cards.ProxmoxCard, {}))._card()), []);
  // Before the mini card's zoom button, on the banner as without the illustration.
  assert.match((await make(cards.ProxmoxMiniCard, {}, withPanel))._card(), /class="open-panel"[^>]*>[\s\S]*?<\/a><button class="zoom"/);
  assert.match((await make(cards.ProxmoxMiniCard, { illustration: false }, withPanel))._card(), /^<a class="open-panel plain"[^>]*>[\s\S]*?<\/a><button class="zoom plain"/);
  // The machines' tab: Containers when the card shows no virtual machine.
  const card = await make(cards.ProxmoxGuestCard, {}, withPanel);
  card._guests = () => [{ item: { kind: "vm" } }, { item: { kind: "container" } }];
  assert.equal(card._panelTab(), "vms");
  card._guests = () => [{ item: { kind: "container" } }];
  assert.equal(card._panelTab(), "containers");
});
