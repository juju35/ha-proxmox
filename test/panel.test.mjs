// The sidebar panel: languages, formatting, what each tab shows and the buttons it presses.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { common, panel as panelModule } from "./load.mjs";
import { inventory, states } from "../scripts/mock-states.mjs";

const lib = { ...common, ...panelModule };
const i18n = new URL("../custom_components/proxmox_panel/frontend/i18n/", import.meta.url);
const placeholders = (s) => (String(s).match(/\{\w+\}/g) || []).sort();

test("every language file has one string per English key, with its placeholders", () => {
  const files = readdirSync(i18n).map((f) => f.replace(/\.json$/, ""));
  assert.deepEqual([...files].sort(), lib.PROXMOX_PANEL_LANGS.filter((l) => l !== "en").sort());
  for (const lang of files) {
    const strings = JSON.parse(readFileSync(new URL(`${lang}.json`, i18n), "utf8"));
    assert.deepEqual(Object.keys(strings).sort(), Object.keys(lib.PROXMOX_PANEL_EN).sort(), lang);
    for (const [k, v] of Object.entries(strings)) assert.deepEqual(placeholders(v), placeholders(lib.PROXMOX_PANEL_EN[k]), `${lang}.${k}`);
  }
});

test("counts use the label: {n} form", () => {
  for (const k of ["sum_storage", "hidden_stopped", "cpus"]) assert.match(lib.PROXMOX_PANEL_EN[k], /:\s?\{n\}$/);
});

test("sizes in base 1024 with 2, 1 or 0 decimals; durations in their largest unit", () => {
  assert.equal(lib.proxmoxPanelBytes(6.2 * 1024 ** 3), "6.20 GiB");
  assert.equal(lib.proxmoxPanelBytes(38.2 * 1024 ** 3), "38.2 GiB");
  assert.equal(lib.proxmoxPanelBytes(268 * 1024 ** 3), "268 GiB");
  assert.equal(lib.proxmoxPanelBytes(1.4 * 1024 ** 4), "1.40 TiB");
  assert.equal(lib.proxmoxPanelBytes(512), "512 B");
  assert.equal(lib.proxmoxPanelBytes(null), "—");
  assert.equal(lib.proxmoxPanelBytes(6.2 * 1024 ** 3, "fr"), "6,20 GiB");
  assert.equal(lib.proxmoxPanelDuration(12 * 86400 + 3600), "12 days");
  assert.equal(lib.proxmoxPanelDuration(5 * 3600), "5 hr");
  assert.equal(lib.proxmoxPanelDuration(20), "1 min");
});

const panel = (calls = [], settings = {}) => {
  const p = new lib.ProxmoxPanel();
  p._hass = {
    states,
    language: "en",
    callService: async (...args) => calls.push(args),
    callWS: async () => ({}),
  };
  p._inv = JSON.parse(JSON.stringify(inventory));
  p._settings = { ...inventory.settings, ...settings };
  return p;
};

test("the language resolves to the full code, then its base, then English", () => {
  const p = panel();
  for (const [code, lang] of [["fr-FR", "fr"], ["sr-Latn", "sr-Latn"], ["pt-BR", "pt"], ["ja", "en"]]) {
    p._hass = { language: code };
    assert.equal(p._lang(), lang);
  }
});

test("statuses come from the status sensor, else the running binary sensor", () => {
  const p = panel();
  const [vm100, vm101, , vm103] = p._items("vm");
  assert.equal(p._status(vm100), "running");
  assert.equal(p._status(vm101), "stopped");
  assert.equal(p._status(vm103), "suspended");
  assert.equal(p._status({ kind: "vm", entities: { running: "binary_sensor.vm_homeassistant_status" } }), "running");
  assert.equal(p._status({ kind: "node", entities: {} }), "unavailable");
  assert.equal(p._status(p._items("node")[0]), "online");
});

test("VMs: rows with their quick actions; stopped ones hidden when the setting says so", () => {
  const p = panel();
  const html = p._guestsHtml("vm", "vms");
  assert.match(html, /VMs: 4 · Running: 2/);
  assert.match(html, /docker-host/);
  assert.match(html, /data-item="dev_101" data-press="start"/);
  assert.match(html, /data-item="dev_100" data-press="shutdown"/);
  assert.match(html, /data-item="dev_103" data-press="resume"/);
  const hidden = panel([], { show_stopped: false })._guestsHtml("vm", "vms");
  assert.doesNotMatch(hidden, /win11/);
  assert.match(hidden, /Stopped and hidden: 1/);
});

test("the unfolded row offers only the buttons that fit the status", () => {
  const p = panel();
  const [vm100, vm101] = p._items("vm");
  const running = p._detailHtml(vm100, ["restart", "shutdown"]);
  assert.match(running, /data-press="pause"/);
  assert.doesNotMatch(running, /data-press="start"|data-press="resume"/);
  const stopped = p._detailHtml(vm101, ["start"]);
  assert.match(stopped, /data-press="snapshot_create"/);
  assert.doesNotMatch(stopped, /data-press="stop"|data-press="pause"/);
});

test("search and node filter", () => {
  const p = panel();
  p._query.containers = "jelly";
  assert.deepEqual([...p._guests("container", "containers").map((g) => g.name)], ["jellyfin"]);
  p._query.containers = "20";
  assert.equal(p._guests("container", "containers").length, 6);
  p._node = "elsewhere";
  assert.equal(p._guests("container", "containers").length, 0);
});

test("an action that stops is confirmed first, then pressed", async () => {
  const calls = [];
  const p = panel(calls);
  const ct = p._find("dev_202");
  p._askOrPress("containers", ct, "restart");
  assert.equal(calls.length, 0);
  assert.equal(p._confirm.entity, "button.ct_jellyfin_restart");
  assert.match(p._notesHtml("containers"), /Restart: jellyfin\?/);
  await p._action("containers", { action: "confirmed" });
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [["button", "press", {}, { entity_id: "button.ct_jellyfin_restart" }]]);
  assert.equal(p._confirm, null);
  assert.equal(p._message.text, "Sent: Restart · jellyfin");
});

test("start and snapshot go at once; everything does when confirmation is off", async () => {
  const calls = [];
  const p = panel(calls);
  await p._askOrPress("vms", p._find("dev_101"), "start");
  await p._askOrPress("backups", p._find("dev_100"), "snapshot_create");
  const q = panel(calls, { confirm_actions: false });
  await q._askOrPress("nodes", q._find("dev_pve1"), "shutdown");
  assert.deepEqual(
    calls.map((c) => c[3].entity_id),
    ["button.vm_win11_start", "button.vm_homeassistant_snapshot_create", "button.pve1_shut_down"],
  );
});

test("nodes: rings, guests running and the update", () => {
  const html = panel()._nodesHtml();
  assert.match(html, /23 %/);
  assert.match(html, /62 %/);
  assert.match(html, /RAM<small>19.8 GiB \/ 31.9 GiB<\/small>/);
  assert.match(html, /VMs running: 2\/4/);
  assert.match(html, /Containers running: 5\/6/);
  assert.match(html, /Update available/);
  assert.match(html, /data-press="start_all"/);
});

test("storage: inactive ones hidden when asked", () => {
  assert.match(panel()._storageHtml(), /usb-archive/);
  const html = panel([], { hide_inactive_storage: true })._storageHtml();
  assert.doesNotMatch(html, /usb-archive/);
  assert.match(html, /Storage: 3/);
});

test("backups: disabled sensors lead to the node's device", () => {
  const p = panel();
  const node = p._items("node")[0];
  assert.match(p._backupsHtml(), /Last backup: /);
  node.entities = { ...node.entities, last_backup: undefined };
  node.disabled = ["backup_duration", "last_backup"];
  assert.match(p._backupsHtml(), /The backup sensors of pve1 are disabled/);
  assert.match(p._backupsHtml(), /data-action="device" data-item="dev_pve1"/);
});

test("no Proxmox VE: the panel offers to add it; not allowed: says so", () => {
  const p = panel();
  p._inv = { configured: false, entries: [], node: [], vm: [], container: [], storage: [] };
  assert.match(p._introHtml("nodes"), /add-proxmox/);
  assert.equal(p._introHtml("settings"), null);
  p._inv = { denied: true };
  assert.match(p._introHtml("nodes"), /kept for administrators/);
});

test("names are escaped", () => {
  assert.equal(lib.proxmoxPanelEsc(`<b a="1">&'`), "&lt;b a=&quot;1&quot;&gt;&amp;&#39;");
});

test("no rewrite of the panel under a press: drawn once released", async () => {
  const p = panel();
  let renders = 0;
  p._renderTab = () => renders++;
  p._onPressStart();
  p._refresh();
  assert.equal(renders, 0, "no rewrite under the pointer");
  p._onPressEnd();
  await new Promise((r) => setTimeout(r, 5));
  assert.equal(renders, 1);
  assert.equal(p._pressing, false);
  p.disconnectedCallback();
});

test("settings: still drawn after a press, with or without an update held under it", async () => {
  for (const held of [false, true]) {
    const p = panel();
    p._renderTab = () => {};
    p._onPressStart();
    if (held) p._refresh();
    p._onPressEnd();
    await new Promise((r) => setTimeout(r, 5));
    assert.match(p._settingsHtml(), /data-key="show_stopped"/);
    p.disconnectedCallback();
  }
});

test("nodes tab shows the health band from Proxmox Extended Sensors", () => {
  const html = panel()._nodesHtml();
  assert.match(html, /class="m health"/);
  assert.match(html, /54 °C/);
  assert.match(html, /Score 92/);
  assert.match(html, /class="pill good">Healthy</);
});

test("disks tab lists the physical disks with SMART and temperature", () => {
  const html = panel()._disksHtml();
  assert.match(html, /NVMe Samsung 990 Pro 1 TB/);
  assert.match(html, /class="pill good">PASSED</);
  assert.match(html, /41 °C/);
});

test("datastores tab lists the PBS datastores with usage and task status", () => {
  const html = panel()._datastoresHtml();
  assert.match(html, /Datastore: store01/);
  assert.match(html, /Dedup: 3\.84/);
  assert.match(html, /GC: OK/);
});

test("disks and datastores tabs appear only when Proxmox Extended Sensors offers them", () => {
  const p = panel();
  assert.ok(p._tabs().includes("disks") && p._tabs().includes("datastores"));
  p._inv = { ...p._inv, disk: [], pbs: [] };
  assert.ok(!p._tabs().includes("disks") && !p._tabs().includes("datastores"));
});

test("leaving the panel with a confirmation open closes it without pressing", () => {
  const calls = [];
  const p = panel(calls);
  p._askOrPress("containers", p._find("dev_202"), "restart");
  assert.ok(p._confirm);
  p.disconnectedCallback();
  assert.equal(p._confirm, null);
  assert.equal(calls.length, 0);
});

test("top bar: the worst state over every machine, its pill and the node names", () => {
  const p = panel();
  const h = p._headerState();
  assert.equal(h.state, "warn"); // some machines stopped or suspended in the mock
  assert.match(h.pill, /^Running: \d+\/\d+$/);
  assert.equal(h.sub, "pve1"); // the running count is in the pill, not repeated
  const up = Object.fromEntries(
    [...p._items("vm"), ...p._items("container")].map((g) => [g.entities.status, { state: "running", attributes: {} }]),
  );
  p._hass = { ...p._hass, states: { ...states, ...up } };
  const ok = p._headerState();
  assert.equal(ok.state, "ok");
  assert.equal(ok.pill, "Online");
  assert.match(ok.sub, /^pve1 · Running: (\d+)\/\1$/);
  p._hass = { ...p._hass, states: { ...states, "sensor.pve1_status": { state: "offline", attributes: {} } } };
  assert.deepEqual([p._headerState().state, p._headerState().pill], ["err", "Offline"]);
  p._settings = { ...p._settings, expected_offline_nodes: ["pve1"] };
  assert.equal(p._headerState().state, "idle");
  assert.match(p._nodesHtml(), /Expected offline/);
  p._hass = { ...p._hass, states };
  assert.equal(p._headerState().state, "warn");
  p._inv = null;
  assert.deepEqual(p._headerState(), { state: "idle", dim: 1, pill: "", sub: "" });
});

test("top bar: each part written only when its markup changed, night with the dark theme only", () => {
  const p = panel();
  const writes = { scene: 0, hinfo: 0, hbtns: 0 };
  const part = (cls) => ({
    set innerHTML(_v) {
      writes[cls]++;
    },
  });
  const parts = { scene: part("scene"), hinfo: part("hinfo"), hbtns: part("hbtns") };
  const banner = { className: "", querySelector: (sel) => parts[sel.slice(1)] || null };
  p.shadowRoot.querySelector = (sel) => (sel === ".banner" ? banner : null);
  p._header = {};
  p._inv.configured = true;
  p._renderHeader();
  p._renderHeader();
  assert.deepEqual(writes, { scene: 1, hinfo: 1, hbtns: 1 });
  assert.equal(banner.className, "banner warn");
  assert.match(p._header.hbtns, /data-action="reload"/);
  assert.match(p._header.hbtns, /href="\/config\/integrations\/integration\/proxmoxve"/);
  assert.match(p._header.hinfo, /class="pill st" title="Running: /);
  p._hass = { ...p._hass, themes: { darkMode: true } };
  p._renderHeader();
  assert.equal(banner.className, "banner warn night");
  assert.deepEqual(writes, { scene: 1, hinfo: 1, hbtns: 1 });
});

test("refresh: the inventory read again, the button turning meanwhile", async () => {
  const p = panel();
  const seen = [];
  p._renderHeader = () => seen.push(!!p._reloading);
  p._load = async () => seen.push("load");
  await Promise.all([p._reload(), p._reload()]); // a second press while loading does nothing
  assert.deepEqual(seen, [true, "load", false]);
});

test("an address on Disks or Datastores opens that tab once the inventory has it", () => {
  const p = panel();
  const inv = p._inv;
  p._inv = null;
  p.route = { path: "/disks" };
  p._render();
  assert.equal(p._tab, "nodes"); // not offered before the inventory
  p._inv = inv;
  p._render();
  assert.equal(p._tab, "disks");
  p._goTab("vms");
  p._render();
  assert.equal(p._tab, "vms");
});

test("settings: Visible nodes lists every node, a ticked box per visible node; saving reads the inventory again", async () => {
  const calls = [];
  const p = panel(calls);
  p._inv = { ...p._inv, all_nodes: [{ key: "production", name: "production" }, { key: "pvebakup", name: "pvebakup" }] };
  p._settings = { ...p._settings, hidden_nodes: ["pvebakup"] };
  const html = p._settingsHtml();
  assert.match(html, /Visible nodes/);
  assert.match(html, /data-node-key="production" checked/);
  assert.doesNotMatch(html, /data-node-key="pvebakup" checked/);
  // One node only: nothing to choose
  p._inv = { ...p._inv, all_nodes: [{ key: "production", name: "production" }] };
  assert.doesNotMatch(p._settingsHtml(), /Visible nodes/);
  // The same list in another order is no change
  p._draft = { hidden_nodes: ["pvebakup"] };
  assert.equal(p._hasChanges(), false);
  p._draft = { hidden_nodes: [] };
  assert.equal(p._hasChanges(), true);
});

test("settings: Visible instances lists every config entry, a ticked box per visible instance", async () => {
  const calls = [];
  const p = panel(calls);
  p._inv = {
    ...p._inv,
    all_entries: [{ key: "abc123", name: "pve" }, { key: "def456", name: "proxmoxve" }],
  };
  p._settings = { ...p._settings, hidden_entries: ["def456"] };
  const html = p._settingsHtml();
  assert.match(html, /Visible instances/);
  assert.match(html, /data-entry-key="abc123" checked/);
  assert.doesNotMatch(html, /data-entry-key="def456" checked/);
  // One instance only: nothing to choose
  p._inv = { ...p._inv, all_entries: [{ key: "abc123", name: "pve" }] };
  assert.doesNotMatch(p._settingsHtml(), /Visible instances/);
  // The same list in another order is no change
  p._draft = { hidden_entries: ["def456"] };
  assert.equal(p._hasChanges(), false);
  p._draft = { hidden_entries: [] };
  assert.equal(p._hasChanges(), true);
});

test("settings: Hide unavailable and Hide disabled entities toggles; saving them reads the inventory again", async () => {
  const calls = [];
  const p = panel(calls);
  const html = p._settingsHtml();
  assert.match(html, /data-key="hide_unavailable"/);
  assert.match(html, /data-key="hide_disabled"/);
  assert.doesNotMatch(html, /data-key="hide_unavailable" checked/);
  p._settings = { ...p._settings, hide_unavailable: true, hide_disabled: false };
  assert.match(p._settingsHtml(), /data-key="hide_unavailable" checked/);
  // Flipping one is a change (the same value is not)
  p._draft = { hide_disabled: true };
  assert.equal(p._hasChanges(), true);
  p._draft = { hide_disabled: false };
  assert.equal(p._hasChanges(), false);
  // The integration leaves the items out: the inventory is read again, the node filter reset
  let loaded = 0;
  p._load = async () => {
    loaded += 1;
  };
  p._loadHistory = async () => {};
  p._node = "production";
  p._hass.callWS = async (msg) => ({ ok: true, settings: { ...p._settings, ...msg } });
  p._draft = { hide_disabled: true };
  await p._save();
  assert.equal(loaded, 1);
  assert.equal(p._node, "");
  assert.equal(p._settings.hide_disabled, true);
  // Hide unavailable is applied from the live states: no need to read the inventory again
  p._draft = { hide_unavailable: true };
  await p._save();
  assert.equal(loaded, 1);
  assert.equal(p._settings.hide_unavailable, true);
  // A setting the panel does not filter with leaves the inventory alone
  p._draft = { show_history: true };
  await p._save();
  assert.equal(loaded, 1);
});

const hideInv = () => ({
  settings: { hide_unavailable: true },
  node: [{ kind: "node", id: "n1", entities: { status: "sensor.n1_gone" } }],
  vm: [
    { kind: "vm", id: "v1", node: "n1", entities: { status: "sensor.v1_status", restart: "button.v1_restart" } },
    // Every value gone: hidden, its button pressed once (a timestamp) is no sign of life
    { kind: "vm", id: "v2", node: "n1", entities: { status: "sensor.v2_status", cpu: "sensor.v2_cpu", restart: "button.v2_restart" } },
    // Only its buttons: nothing to tell from, shown
    { kind: "vm", id: "v3", node: "n1", entities: { restart: "button.v3_restart" } },
    // No state at all yet (Home Assistant starting): shown
    { kind: "vm", id: "v4", node: "n1", entities: { status: "sensor.v4_status" } },
  ],
  container: [],
  storage: [{ kind: "storage", id: "s1", node: "n1", entities: { usage: "sensor.s1_usage" } }],
});
const hideStates = () => ({
  "sensor.n1_gone": { state: "unavailable" },
  "sensor.v1_status": { state: "running" },
  "button.v1_restart": { state: "unknown" },
  "sensor.v2_status": { state: "unavailable" },
  "sensor.v2_cpu": { state: "unknown" },
  "button.v2_restart": { state: "2026-12-01T10:00:00+00:00" },
  "button.v3_restart": { state: "unknown" },
  "sensor.s1_usage": { state: "unavailable" },
});

test("Hide unavailable: items whose values are all unavailable are left out, from the live states", () => {
  const hass = { states: hideStates() };
  const inv = hideInv();
  const ids = (kind, settings) => lib.proxmoxShown(hass, inv, kind, settings).map((i) => i.id);
  assert.deepEqual(ids("vm"), ["v1", "v3", "v4"]);
  assert.deepEqual(ids("storage"), []);
  assert.deepEqual(ids("node"), ["n1"]); // a node down is never hidden
  assert.deepEqual(ids("vm", { hide_unavailable: false }), ["v1", "v2", "v3", "v4"]);
  // Its server back on: shown again at once, without reading the inventory again
  hass.states["sensor.v2_cpu"] = { state: "3" };
  hass.states["sensor.s1_usage"] = { state: "42" };
  assert.deepEqual(ids("vm"), ["v1", "v2", "v3", "v4"]);
  assert.deepEqual(ids("storage"), ["s1"]);
});

test("Hide unavailable: the panel's lists follow the setting being edited", () => {
  const p = panel();
  p._hass = { ...p._hass, states: hideStates() };
  p._inv = hideInv();
  p._settings = { hide_unavailable: false };
  assert.equal(p._items("vm").length, 4);
  p._settings = { hide_unavailable: true };
  assert.deepEqual(p._items("vm").map((i) => i.id), ["v1", "v3", "v4"]);
  p._inv = null;
  assert.deepEqual(p._items("vm"), []);
});

test("Hide unavailable: the sidebar count leaves out the hidden machines", () => {
  const states = { ...hideStates(), "sensor.n1_gone": { state: "online" } };
  const hass = { states };
  const inv = hideInv();
  // v2 unavailable on a node that is up: counted, unless the setting hides it
  assert.equal(lib.proxmoxProblems(hass, { ...inv, settings: {} }), 3); // v2, v3 and v4 have no status
  assert.equal(lib.proxmoxProblems(hass, inv), 2);
});

test("phones: the header is drawn up to the screen's edges, taller when chosen", () => {
  const set = {};
  const host = (width) => ({ clientWidth: width, parentElement: {}, style: { setProperty: (k, v) => { set[k] = v; } }, toggleAttribute: (k, v) => { set[k] = v; } });
  const before = globalThis.getComputedStyle;
  globalThis.getComputedStyle = () => ({ paddingTop: "47px", paddingRight: "84px", paddingLeft: "0px" });
  try {
    lib.proxmoxPhone(host(382), "tall");
    assert.deepEqual(set, { "--ph-t": "47px", "--ph-r": "84px", "--ph-l": "0px", "ph-tall": true });
    lib.proxmoxPhone(host(382), "normal");
    assert.equal(set["ph-tall"], false);
    lib.proxmoxPhone(host(1200), "tall");
    assert.equal(set["ph-tall"], false);
  } finally {
    globalThis.getComputedStyle = before;
  }
});
