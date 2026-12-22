// The README screenshots rendered by scripts/screenshots.mjs: one entry per PNG in screenshots/.
// Every screenshot is rendered in both themes from one setup, so a light/dark pair shows exactly the same state.
const pairs = [
  { light: "panel-nodes", dark: "panel-nodes-dark", tab: "nodes" },
  // On a phone, with the normal header and the tall one (Settings › Header on phones)
  { light: "phone", dark: "phone-dark", tab: "nodes", width: 390, height: 520, phone: "normal" },
  { light: "phone-tall", dark: "phone-tall-dark", tab: "nodes", width: 390, height: 520, phone: "tall" },
  { light: "panel-vms", dark: "panel-vms-dark", tab: "vms", expand: "dev_102" },
  { light: "panel-containers", dark: "panel-containers-dark", tab: "containers" },
  { light: "panel-confirm", dark: "panel-confirm-dark", tab: "containers", press: ["dev_202", "restart"] },
  { light: "panel-storage", dark: "panel-storage-dark", tab: "storage" },
  { light: "panel-backups", dark: "panel-backups-dark", tab: "backups" },
  { light: "panel-disks", dark: "panel-disks-dark", tab: "disks" },
  { light: "panel-datastores", dark: "panel-datastores-dark", tab: "datastores" },
  { light: "panel-settings", dark: "panel-settings-dark", tab: "settings" },
  { light: "card", dark: "card-dark", card: "proxmox-card", width: 460 },
  { light: "card-options", dark: "card-options-dark", card: "proxmox-card", width: 460, config: { max_items: 2, show_stopped: false, show_storage: false } },
  { light: "card-confirm", dark: "card-confirm-dark", card: "proxmox-card", width: 460, config: { show_storage: false }, press: ["dev_100", "restart"] },
  { light: "mini-card", dark: "mini-card-dark", card: "proxmox-mini-card", width: 380 },
  { light: "mini-card-zoom", dark: "mini-card-zoom-dark", card: "proxmox-mini-card", width: 460, zoom: true },
  { light: "guest-card", dark: "guest-card-dark", card: "proxmox-guest-card", width: 460, config: { guest: 102 } },
  { light: "guest-card-stopped", dark: "guest-card-stopped-dark", card: "proxmox-guest-card", width: 460, config: { guest: 205 } },
  { light: "guest-mini-card", dark: "guest-mini-card-dark", card: "proxmox-guest-mini-card", width: 380, config: { guests: [102, 202, 101] } },
  { light: "guest-mini-card-zoom", dark: "guest-mini-card-zoom-dark", card: "proxmox-guest-mini-card", width: 460, config: { guest: 102 }, zoom: true },
];

export const shots = pairs.flatMap(({ light, dark, ...setup }) => [
  { file: light, theme: "light", width: 820, ...setup },
  { file: dark, theme: "dark", width: 820, ...setup },
]);

// The banner's animations (GIF), one per animated state: all machines running (every status light blinking, packets
// flowing into the rack along its uplink), some stopped (a warning: those lights off, amber, slower and sparser
// packets), the node down (only its red light blinking, the uplink's red dashes blinking). A stopped machine's banner
// is still (grey uplink), hence no GIF.
const NODE_DOWN = { "sensor.pve1_status": { entity_id: "sensor.pve1_status", state: "offline", attributes: {} } };
const gifPairs = [
  { light: "header-running", dark: "header-running-dark", card: "proxmox-guest-card", width: 460, config: { guest: 102 } },
  { light: "header-warning", dark: "header-warning-dark", card: "proxmox-card", width: 460 },
  { light: "header-down", dark: "header-down-dark", card: "proxmox-mini-card", width: 460, config: { node: "pve1" }, states: NODE_DOWN },
];

export const gifs = gifPairs.flatMap(({ light, dark, ...setup }) => [
  { file: light, theme: "light", ...setup },
  { file: dark, theme: "dark", ...setup },
]);
