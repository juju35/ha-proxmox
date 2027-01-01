# Changelog

## 1.17.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for the full card and the mini card. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster. Nothing else changes.

## 1.16.4 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends the files of the integration compressed, 20 KB instead of 90 KB
- A CPU or memory reading that moves writes only what shows it, no longer the whole tab: the focus of the keyboard is kept, and nothing is written when another entity of the house changes

## 1.16.3 - 2026-12-27

### Fixes
- With the classic header (`illustration: false`), a page scrolled to its end no longer moves up when the card places its status pill again (a new drawing or a new width).

## 1.16.2 - 2026-12-27

### Fixes
- When a value changes, the card is updated in place instead of being written again: hover, focus, scroll and animations are kept.

## 1.16.1 - 2026-12-26

### Fixes
- **Panel**: the page no longer goes back to its top when the machines are read again (**Refresh**, a change of the integration).

## 1.16.0 - 2026-12-25

### Features
- **Cards**: a round button at the top right of the header opens the panel: on Nodes, or on Virtual machines or Containers for the machine cards. Only the administrators see it, like the panel.

## 1.15.2 - 2026-12-24

### Fixes
- The dashboard no longer scrolls back to the top when a card refreshes (#75).

## 1.15.1 - 2026-12-24

### Fixes
- The cards leave out what a user may not read. Nothing changes for the usual users and administrators.

## 1.15.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 1.14.0 - 2026-12-22

### Features
- Add detail to the server rack in the illustrated header.

## 1.13.1 - 2026-12-21

### Fixes
- Settings tab: no longer blank after a tap or a scroll in the panel (`this._dirty is not a function`).

## 1.13.0 - 2026-12-17

### Features
- Keep deliberately offline nodes visible without counting them as faults or including their guests in running totals (#65).

## 1.12.1 - 2026-12-14

### Fixes
- Cluster storages: a storage defined at cluster level (same name on several nodes) now shows on every node. The built-in Proxmox VE integration puts the entities of every node on one device per storage name; the panel and the cards split them by the node in their unique ids, one storage per node × storage, each with its own Proxmox link (#63).

## 1.12.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (logo Proxmox + mdi:desktop-tower-monitor).

## 1.11.4 - 2026-12-10

### Fixes
- Buttons follow the ha-* charter in the cards and the panel: an outline on a see-through face, the main action with an accent outline and its icon in the accent, the neutral ones (Cancel among them) with a grey outline, the dangerous ones in red; hover tints the face lightly. Text buttons get the 18 px radius.
- Folded top bar: the tab pills and the round buttons look as in the other ha-* panels — a thin grey outline at rest, the selected tab and the active button outlined in the accent (1.5 px) with the icon in the accent, without a tinted fill.

## 1.11.3 - 2026-12-10

### Fixes
- Status pill: placed again whenever the card's width changes, even by a fraction of a pixel. The width was rounded, so a card crossing a CSS breakpoint by a quarter of a pixel kept the old placement, the title cut beside the pill.
- Status pill: a title cut by less than a pixel is now seen — the panel's header measures the title's whole width from its text (fractional), not from the whole-pixel scroll and client widths, and the cards no longer allow half a pixel of slack beside the title (0.05 px).

## 1.11.2 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 1.11.1 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 1.11.0 - 2026-12-09

### Features
- Panel: Visible instances setting — untick a whole Proxmox integration entry (Proxmox VE or Proxmox Extended Sensors) to hide it from every tab with its nodes, machines, containers, storage, disks and datastores, and leave it out of the sidebar count, so a second server you keep only for backups can be switched off in one go instead of node by node; an object two entries report stays visible as long as one of them is ticked, two entries that share a title are told apart by their integration, the list only shows up when more than one entry is set up, and the entities stay in Home Assistant

## 1.10.1 - 2026-12-09

### Fixes
- Panel: one entry per object even when two Proxmox entries point at the same server — a node, a machine, a container, a storage or a disk reported by both entries showed up twice, the second copy with no entity at all; the panel now keeps the copy that carries the entities and lists an object of the losing entry under the node that stayed, and it ignores the node prefix a custom storage key carries (`pve1/local-lvm` matching `local-lvm`)

## 1.10.0 - 2026-12-08

### Features
- Panel: Hide unavailable entities and Hide disabled entities settings — machines, containers, storage, disks and datastores whose entities are all unavailable or all disabled in Home Assistant are left out of every tab and of the sidebar count; the leftovers of a machine deleted from Proxmox, or of a second server that is off, no longer show. Unavailable items are read from the live states, so they come back as soon as their server is on again. The buttons (start, stop, restart…) are not counted: their state is the time they were last pressed, which says nothing about the machine. The entities stay in Home Assistant, the nodes are kept (the offline warnings still cover them) and the cards still show an item when you pick it

## 1.9.0 - 2026-12-06

### Features
- Panel: Visible nodes setting — untick a node (a backup server powered on once a month, say) to hide it from every tab with its machines, containers, storage, disks and datastores, and leave it out of the top bar's state, the offline warnings and the sidebar count; its entities stay untouched (#50)

## 1.8.1 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 1.8.0 - 2026-11-29

### Features
- Guest cards: pick the server of a machine when several Proxmox VE servers use the same VMID — a `node` option and the `server/VMID` form (`pve2/100`, the server being a node's name or a Proxmox VE entry's title); servers are told apart by their Proxmox VE entry (node name, else entry title), so two servers both named `pve` work; the visual editor offers `node` with several servers and stores `server/VMID` for a VMID found on several servers; a card given an ambiguous VMID shows which servers have it instead of picking one (#40)

## 1.7.2 - 2026-11-27

### Fixes
- Panel: the links to the Proxmox web interface only open http(s) addresses.

## 1.7.1 - 2026-11-24

### Maintenance
- The panel and the cards are split into ES modules: `src/proxmox-panel/` and `src/proxmox-cards/` (entry `index.js` in each), cut at their sections. `scripts/build-frontend.mjs` assembles them back, in their original order, into the same `proxmox-panel.js` and `proxmox-cards.js` modules the integration serves; they are no longer committed. The release builds them into `proxmox_panel.zip`, which the Marketplace now installs (`zip_release`).

## 1.7.0 - 2026-11-23

### Features
- **Proxmox VE Custom 6.x** (#32): the custom Proxmox VE integration (dougiteixeira/proxmoxve) moved to its own `proxmoxve_custom` domain in 6.0, and the panel and the cards now read its entries too, alongside the built-in `proxmoxve` one (and the custom integration's 5.x entries under that domain). The panel reloads when one of its entries changes, and its integration button opens the Proxmox VE integration that is set up.

## 1.6.2 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 1.6.1 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 1.6.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept.

## 1.5.1 - 2026-11-21

### Fixes
- The Proxmox logo of the sidebar entry is drawn on a page's first load too: Home Assistant drew an icon whose set was not registered yet in its legacy mode for good, so the entry stayed blank until the page was reloaded. The icon module resets that icon and draws it again, at once and then every 250 ms until the sidebar has the entry (up to 15 s).
- The icon set answers with the logo for any name instead of nothing, which made Home Assistant throw on an unknown `proxmox_panel:` icon.

## 1.5.0 - 2026-11-20

### Features
- **Illustrated top bar on the panel**: the cards' 90 px server room replaces Home Assistant's toolbar — the rack and its network uplink in the worst state of every node and machine, the round Proxmox icon in that state's colour, the title with its status pill (Online, the machines running when some are stopped, Offline), the node names, and round frosted **Refresh** and **Proxmox VE integration** buttons; the text tabs sit under it, the active one underlined in the Proxmox orange. Night picture with Home Assistant's dark theme only. On a narrow screen the picture, the subtitle and the Refresh button make room and the pill keeps its dot.
- **Count on the sidebar entry**: a red count, like Home Assistant's notifications, of the nodes down plus the machines unavailable on a node that is up (administrators only).

### Performance
- The inventory (a scan of the device and entity registries) is kept until a registry or a Proxmox entry changes, instead of being rebuilt on every call of the panel and the cards.

### Fixes
- An address on the Disks or Datastores tab (`/proxmox/disks`) opens that tab once the inventory is in, instead of falling back to Nodes (the README's Disks and Datastores screenshots showed the Nodes tab).
- A confirmation left open (*Restart: jellyfin?*) is closed without acting when the panel or the card leaves the page, instead of being shown again on the way back.
- The mini cards' frosted zoom button gets the `-webkit-backdrop-filter` prefix for older Safari and the iOS companion app.

## 1.4.1 - 2026-11-18

### Fixes
- Illustrated header: `auto` now follows the Home Assistant theme alone — a light theme keeps the day picture after sunset, a dark theme still shows the night one.

## 1.4.0 - 2026-11-17

### Features
- **Illustrated header** on the four cards (full and mini): a 90 px banner with a server rack on a concrete floor strip, its status lights blinking, and a "PVE" tag in the state's colour — running (all machines up), a warning when some machines are stopped or suspended, grey for a stopped machine, red when the node is down or unavailable. The round icon (server, VM or container) takes the state's colour and carries the Proxmox logo. A night picture shows when `sun.sun` is below the horizon or the theme is dark (even while the sun is up), forced with `illustration_theme: day | night`; `illustration: false` brings the classic header back. Both options are in the visual editors.
- **Network uplink** in the banner: a cable along the top of the floor strip runs into the rack, its packets flowing in the state's colour — slower and sparser on a warning, red dashes blinking with no flow when the node is down, a grey still cable for a stopped machine. Still with `prefers-reduced-motion`.
- README: the banner's animations as GIFs (running, warning, node down), light and dark.
- **Status pill on every banner**, right after the title with a dot, in the colour of the header icon: Online, the machines running when some are stopped, Offline, or the machine's state (also on the mini cards and the summing-up banners, which had none); it stays there only when the whole title and its whole label fit (the title is never cut for it), else it takes a line of its own under the subtitle (kept to one line); when even that does not fit in the banner, and on cards 200 px wide or less, only its dot stays. A second pill (Update available) follows the same rule after it: beside the status pill when the whole title and both labels fit, else on the line under the subtitle; when both labels still do not fit, the update keeps only its dot (its label in its tooltip) and the status pill its label, and only when even the status label does not fit do both show their dots. Measured on the rendered header, so it holds in every language, never down on the floor strip; the classic header's pills follow the same rule, with a dot in their colour as on the banner. The mini cards' expand / collapse button sits in the banner's top right corner (24 px, frosted), in the compact **and** the expanded view, and in the card's corner without the illustration.

### Fixes
- The 24 h sparklines of the CPU / RAM / disk gauges no longer run under the text: they sit in a 24 px band of their own under the ring and its labels ("RAM 19.8 GiB / 31.9 GiB"); the gauges' used / total line no longer drops to 10 px on narrow cards (11 px).

## 1.3.0 - 2026-11-15

### Features
- **Proxmox Extended Sensors** ([#14](https://github.com/juju35/ha-proxmox/issues/14), requested by @stevaedrum): the panel and the cards also read the [Proxmox Extended Sensors](https://github.com/Javisen/proxmox_sensors) integration (`proxmox_sensors`), whose devices carry the resource in their identifier and the metric in each entity's translation key. Its nodes, virtual machines, containers and storages fill the panel and the cards as the Proxmox VE integration's do, with the guests' start, stop, reboot, shutdown, pause, hibernate, reset and resume buttons. The built-in and custom Proxmox VE integrations are read as before.
- **Node temperature and health**: when Proxmox Extended Sensors provides them, a band under the node rings (node card and Nodes tab) shows the CPU temperature, the health score and the IO wait, and a state from the overload sensors (healthy, disk pressure, stressed or overloaded).
- **Disks and Datastores tabs**: two tabs appear in the panel when Proxmox Extended Sensors offers them — the physical disks with their SMART health, temperature, wear and power-on time, and the Proxmox Backup Server datastores with their usage, deduplication, last backup and GC / prune / verify status.

## 1.2.0 - 2026-11-14

### Features
- **24 h history as an option** ([#11](https://github.com/juju35/ha-proxmox/issues/11), suggested by @mielikki33): `show_history: false` (also in the visual editors) draws the CPU and RAM gauges of the cards without their 24-hour curves, and fetches no history. In the panel, the **Show 24 h history** setting does the same for the nodes' rings.
- **Custom Proxmox VE integration** ([#12](https://github.com/juju35/ha-proxmox/issues/12), reported by @scmsohel): the panel and the cards also read the custom [Proxmox VE](https://github.com/dougiteixeira/proxmoxve) integration (same `proxmoxve` domain), whose identifiers are in upper case (`NODE`, `QEMU`, `LXC`, `STORAGE`) and whose entities have their own keys: CPU, RAM, disk, uptime, status, network, storage usage, the node and machine buttons and the last backup of a node are found. The built-in integration is read as before.

## 1.1.1 - 2026-11-14

### Fixes
- Node mini card visual editor: the node card options shown in its zoomed view (`show_vms`, `show_containers`, `show_storage`, `show_stopped`, `show_actions`, `max_items`, `collapsed`) can now be set there too.

## 1.1.0 - 2026-11-13

### Features
- **Title** ([#7](https://github.com/juju35/ha-proxmox/issues/7), suggested by @mielikki33): `title` (also in the visual editors) replaces the node's name in the header of the node cards (*Proxmox* instead of *pve*), the machine's on the machine cards, and the header of the mini card over several nodes.
- **Sections that fold** (#7): on the node card, the virtual machines, the containers and the storage are sections with their icon, their count and a chevron; a click on their heading folds or unfolds them. `collapsed: true` (also in the visual editor) starts them folded, and a click elsewhere on the page folds them again.

### Improvements
- **CPU, RAM and disk as the other cards** (#7): the gauges are drawn as on System Hub's System Monitor card and the NAS card, a ring with the metric's icon and its whole percentage, blue then orange and red from the thresholds (70 / 90 % for the CPU and the RAM, 80 / 90 % for the disk), the 24-hour curve behind the whole gauge; a gauge opens its entity. The storage reads as System Monitor's: name, used / total and percentage, the bar under them, in the same colours. The mini cards' bars follow.

## 1.0.1 - 2026-11-13

### Fixes
- Folding back on a tap elsewhere now works on iOS (Safari and the companion app): a tap on something that is not clickable sent no click to the page, so what a click elsewhere folds (unfolded sections, the detailed view of the mini card, popups) stayed open. The press and the release are caught instead; a slider dragged out of the card and a scroll do not fold anything.
- Leaving the card (another dashboard view, a conditional card hidden) brings it back in its default state.
- A click could do nothing (cards and panel): Home Assistant updates them several times a second, and a rewrite between the press and the release replaced the element pressed, so that the click was lost. They are no longer rewritten while a press is in progress; the pending update is drawn right after the click.

## 1.0.0 - 2026-11-13

First stable release.

### Features
- **Cards** for the dashboards, added to the resources by the integration, with a visual editor and 22 languages:
  - `proxmox-card`: a node (or every node with `node: all`) with its CPU, RAM and disk rings and 24-hour curves, uptime, version and pending update, its virtual machines and containers (running first, `max_items` per list) and its storage gauges;
  - `proxmox-mini-card`: one line per node with CPU, RAM and disk bars and the machines running, its zoom button showing `proxmox-card`;
  - `proxmox-guest-card`: one or several virtual machines or containers (`guest` / `guests`), with their rings, network and the actions that fit their status;
  - `proxmox-guest-mini-card`: one line per machine, a quick Start or Resume, its zoom button showing `proxmox-guest-card`.
- Every user sees the cards; their actions are offered to administrators only, and those that stop or restart are confirmed at the top of the card (the panel's setting).
- New `proxmox_panel/cards` command, open to every user, giving the cards the inventory.

### Changes
- The panel and the cards share `proxmox-common.js`; the panel's ring labels show the sizes on a line of their own.

## 0.2.0 - 2026-11-12

### Changes
- The panel is for **administrators only**, always: the *Keep the panel for administrators* setting is gone, the panel is registered for administrators and its commands refuse other users. An installation that had opened it to everyone gets it back for administrators only after the update.

## 0.1.0 - 2026-11-12

### Features
- First release: a **Proxmox** sidebar panel over the built-in Proxmox VE integration, with the Proxmox logo as its icon.
- **Nodes** tab: CPU, RAM and disk rings with 24-hour curves, uptime, CPUs, Proxmox VE version, pending update, machines running and node-wide actions.
- **VMs** and **Containers** tabs: status, CPU, RAM, uptime and quick action per machine; unfolded details (RAM, disk, network, CPUs) with every action that fits its status; search and node filter.
- **Storage** tab: usage gauges with used, free and total space, active and shared state.
- **Backups** tab: last backup, duration and status of each node (with a link to enable the backup sensors when they are off), and a manual snapshot of each machine.
- **Settings** tab: stopped machines shown or not, confirmation of the actions that stop or restart, panel kept for administrators, inactive storage hidden.
- 22 languages.
