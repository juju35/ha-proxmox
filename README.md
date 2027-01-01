# ha-proxmox

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-proxmox/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-proxmox/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-proxmox/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-proxmox/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-proxmox/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-proxmox/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-proxmox)](https://github.com/juju35/ha-proxmox/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-proxmox/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/custom_components/proxmox_panel/brand/icon.png" alt="Proxmox Panel" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-proxmox">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

Home Assistant integration that adds a **Proxmox** panel to the sidebar and **Proxmox cards** to your dashboards, on top of the built-in [Proxmox VE integration](https://www.home-assistant.io/integrations/proxmoxve/): your nodes, virtual machines, containers, storage and backups on one page, with the actions of the integration's buttons (start, shut down, restart, snapshot…) one click away.

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-nodes.png" alt="Nodes tab" width="600"></p>

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-proxmox&category=integration)

## Features

- **Illustrated top bar**: the cards' server room across the panel (the rack's lights and the network uplink follow the worst state of your nodes and machines, day picture with a light theme, night with a dark one), the round Proxmox icon in that state's colour, a status pill (Online, the machines running when some are stopped, Offline), the node names, and round **Refresh** and **Proxmox VE integration** buttons; text tabs under it
- **Nodes**: each node with its CPU, RAM and disk rings (the last 24 hours of CPU and RAM drawn behind them), uptime, CPUs, Proxmox VE version, pending update, how many virtual machines and containers run, and the node-wide actions (start all, suspend all, stop all, restart, shut down)
- **VMs** and **Containers**: one row per machine with its status, CPU, RAM and uptime, and the action that fits (start a stopped one, restart or shut down a running one, resume a suspended one); its name unfolds the details (RAM, disk, network download / upload, CPUs) and every other action that fits its status, with a link to the machine in the Proxmox web interface. Search by name or ID, filter by node
- **Storage**: one gauge per storage (green, amber from 75 %, red from 90 %), with used, free and total space, and its active and shared state
- **Backups**: the last backup of each node, how long it took and whether it failed, and a manual **Snapshot** of each virtual machine and container
- **Proxmox Extended Sensors** (optional): with the [Proxmox Extended Sensors](https://github.com/Javisen/proxmox_sensors) integration installed, the nodes, machines, containers and storages are read from it too; a band under the node rings shows its temperature and health (score, IO wait, overload state); and two tabs appear — **Disks** (physical disks: SMART health, temperature, wear, power-on time) and **Datastores** (Proxmox Backup Server: usage, deduplication, last backup, GC / prune / verify status)
- **Confirmation** before the actions that stop or restart something (stop, shut down, reset, restart, hibernate, node-wide actions), at the top of the list
- **Settings**: stopped machines shown or not, the confirmation, inactive storage hidden, the nodes shown (a backup server powered on once a month can be left out)
- **Administrators only**: the panel and its commands are kept for administrators
- **Cards** for your dashboards, seen by every user: a node card (`proxmox-card`) and its mini card, a virtual machine or container card (`proxmox-guest-card`) and its mini card, with an illustrated header (a server rack whose lights and network uplink follow the state, day and night) and the visual editor; their actions are offered to administrators only
- The **Proxmox logo** as the sidebar icon, with a red **count** on it when something needs looking at: the nodes down plus the machines unavailable on a node that is up (administrators only, like the panel)
- Light and dark themes, phones and desktops, 22 languages
- No connection to Proxmox of its own: the panel reads the entities of the Proxmox VE integration and presses its buttons, with the permissions you gave it

## Supported integrations

| | Integration | What it is used for |
|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/.github/assets/logo-proxmox.png" alt="Proxmox" height="32"> | [Proxmox VE](https://www.home-assistant.io/integrations/proxmoxve/) (built in) | Everything the panel and the cards show: its devices (nodes, virtual machines, containers, storage), their sensors, binary sensors and update entities, and its buttons for the actions |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/.github/assets/logo-proxmox.png" alt="Proxmox" height="32"> | [Proxmox VE Custom](https://github.com/dougiteixeira/proxmoxve) | The same, from the custom integration: its own `proxmoxve_custom` domain from 6.0, or the `proxmoxve` domain in place of the built-in one up to 5.x |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/.github/assets/logo-proxmox-sensors.png" alt="Proxmox Extended Sensors" height="32"> | [Proxmox Extended Sensors](https://github.com/Javisen/proxmox_sensors) | Its nodes, virtual machines, containers and storages, with the guests' start, stop, reboot, shut down, pause, hibernate, reset and resume buttons — and the node's temperature and health, the physical disks (SMART) and the Proxmox Backup Server datastores, which the Proxmox VE integration has no equivalent for |

## Prerequisites

Home Assistant 2026.11 or later, and the [Proxmox VE integration](https://www.home-assistant.io/integrations/proxmoxve/) added with your Proxmox server (**Settings → Devices & services → Add integration → Proxmox VE**) — or the [Proxmox VE Custom](https://github.com/dougiteixeira/proxmoxve) integration instead. The actions need the matching permissions on the Proxmox user or token (`VM.PowerMgmt`, `VM.Snapshot`, `Sys.PowerMgmt`): the integration only creates the buttons it is allowed to press.

The backup sensors of the nodes (last backup, duration, status) are **disabled by default** in the Proxmox VE integration: enable them on the node's device to see the backups in the panel. The Backups tab links to the device when they are off.

## Installation

<!-- ha-marketplace:exclude-start -->
### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-proxmox&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-proxmox` — Type: **Integration**
3. Open **Proxmox Panel** and click **Install**, then restart Home Assistant
<!-- ha-marketplace:exclude-end -->

Then **Settings → Devices & services → Add integration → Proxmox Panel**: the **Proxmox** entry appears in the sidebar, and the cards are available on every dashboard (the integration adds them to **Settings → Dashboards → Resources**, or loads them on every page with dashboards in YAML mode).

<!-- ha-marketplace:exclude-start -->
### Manual

1. Download `proxmox_panel.zip` from the [latest release](https://github.com/juju35/ha-proxmox/releases/latest)
2. Extract it to `/config/custom_components/proxmox_panel/`
3. Restart Home Assistant and add the **Proxmox Panel** integration
<!-- ha-marketplace:exclude-end -->

## Panel

The **Proxmox** entry of the sidebar, at `/proxmox` (each tab has its own address: `/proxmox/vms`, `/proxmox/containers`, `/proxmox/storage`, `/proxmox/backups`, `/proxmox/settings`). It is for administrators only: other users do not see it in the sidebar, and its commands refuse them.

At its top, a 90 px illustrated bar, as the cards' headers: the server room's wall, the rack and its floor strip edge to edge; the round Proxmox icon in the colour of the worst state (green when every machine runs, amber when some are stopped or suspended, red when a node is down); the title with its status pill; the node names (and how many machines run); and round **Refresh** (reads the list of nodes and machines again) and **Proxmox VE integration** buttons. The night picture follows Home Assistant's dark theme. On a narrow screen the picture, the subtitle and the Refresh button make room, and the pill keeps its dot (its label in its tooltip).

The sidebar entry carries a red count, like Home Assistant's notifications count, when nodes are down or machines are unavailable on a node that is up (a machine of a node down is counted with its node); none when all is well.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-nodes.png" alt="Nodes tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-nodes-dark.png" alt="Nodes tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-vms.png" alt="VMs tab, a machine unfolded" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-vms-dark.png" alt="VMs tab, a machine unfolded dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-containers.png" alt="Containers tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-containers-dark.png" alt="Containers tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-confirm.png" alt="Confirmation of an action" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-confirm-dark.png" alt="Confirmation of an action dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-storage.png" alt="Storage tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-storage-dark.png" alt="Storage tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-backups.png" alt="Backups tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-backups-dark.png" alt="Backups tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-disks.png" alt="Disks tab (Proxmox Extended Sensors)" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-disks-dark.png" alt="Disks tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-datastores.png" alt="Datastores tab (Proxmox Backup Server)" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-datastores-dark.png" alt="Datastores tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-settings.png" alt="Settings tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/panel-settings-dark.png" alt="Settings tab dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/phone.png" alt="On a phone" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/phone-dark.png" alt="On a phone, dark" width="260"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/phone-tall.png" alt="On a phone, tall header" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/phone-tall-dark.png" alt="On a phone, tall header, dark" width="260"> |

### Settings

| Setting | Default | What it does |
|---|---|---|
| Show stopped machines | on | Off: the VMs and Containers tabs list the running and suspended machines only, and say how many are hidden |
| Ask before stopping or restarting | on | Stop, shut down, reset, restart, hibernate and the node-wide actions wait for a confirmation |
| Hide inactive storage | off | Storage that is disabled or not active is left out of the Storage tab |
| Hide unavailable entities | off | Machines, containers, storage, disks and datastores whose entities are all `unavailable` or `unknown` are left out of every tab and the sidebar count — the leftovers of a machine deleted from Proxmox, or of a second server that is off. Read from the live states: an item comes back as soon as one of its values does. The buttons are not counted |
| Hide disabled entities | off | The same, for the items whose entities are all disabled in Home Assistant (buttons not counted) |
| Header on phones | Normal | Tall: a 118 px header on phones, with the scene under the title and the buttons |
| Show 24 h history | on | Off: the nodes' CPU and RAM rings are drawn without their 24-hour curves, and no history is fetched |
| Expected offline | none | Selected nodes stay visible while offline. They and their guests are left out of the panel status and running totals until they return online. |
| Visible nodes | every node | With several nodes, one box per node: an unticked node is hidden from every tab with its machines, containers, storage, disks and datastores, and left out of the top bar's state, the offline warnings and the sidebar count — handy for a backup server powered on now and then. Its entities stay in Home Assistant, and the cards still show it when you pick it |
| Visible instances | every instance | With more than one Proxmox integration (a second Proxmox VE server, Proxmox Extended Sensors), one box per instance: an unticked instance is hidden from every tab with its nodes, machines, containers, storage, disks and datastores, and left out of the sidebar count — switching off a whole server in one go. An entry two instances both report stays as long as one of them is ticked; two entries with the same title are told apart by their integration. The entities stay in Home Assistant |

## Cards

Four Lovelace cards come with the integration: nothing to install separately. Every user sees them; their buttons (start, shut down, restart, snapshot…) are shown to **administrators only**, and the actions that stop or restart something ask for a confirmation at the top of the card, as in the panel. Each card has a visual editor; in YAML:

The round button at the top right of the header opens the panel: on **Nodes**, or on **Virtual machines** or **Containers** for the machine cards (administrators, like the panel).

### Node card

```yaml
type: custom:proxmox-card
node: pve1          # a node, by name; all: every node, one after the other; left out: the first one
title: Proxmox      # instead of the node's name
collapsed: true     # the sections start folded
```

CPU, RAM and disk are drawn as on System Hub's System Monitor card and the NAS card: a ring with the metric's icon and its percentage, blue, then orange and red from the thresholds (70 / 90 % for the CPU and the RAM, 80 / 90 % for the disk), the last 24 hours behind the CPU and RAM gauges, used / total under them; a gauge opens its entity. The virtual machines, the containers and the storage are sections: a click on their heading folds or unfolds them.

| Option | Default | Description |
|---|---|---|
| `node` | first node | The node shown, by its name (`pve1`); `all` stacks every node |
| `show_vms` | `true` | The virtual machines of the node, running first |
| `show_containers` | `true` | The containers of the node, running first |
| `show_storage` | `true` | The active storage of the node, with its gauge |
| `show_stopped` | `true` | `false` leaves the stopped machines out of the lists |
| `max_items` | `5` | Machines shown per list; the others are counted (`More: 3`) |
| `show_history` | `true` | `false`: the CPU and RAM gauges without their 24-hour curves (no history is fetched) |
| `show_actions` | `true` | The buttons of the machines (administrators only) |
| `collapsed` | `false` | `true`: the virtual machines, containers and storage sections start folded, and fold again on a click elsewhere on the page |
| `title` | the node's name | The header's title (with a single node; with `node: all` each node keeps its name) |
| `show_title` | `true` | The node's name in the header |
| `show_subtitle` | `true` | Uptime and Proxmox VE version under it |
| `illustration` | `true` | `false`: the classic header instead of the illustrated banner (server rack, lights and tag in the state's colour) |
| `animations` | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `illustration_theme` | `auto` | `day` or `night` forces the banner's picture; `auto` (follows the Home Assistant theme: night with a dark theme, day with a light theme) |
| `language` | Home Assistant's | One of the 22 languages below |

### Node mini card

```yaml
type: custom:proxmox-mini-card
```

One line per node with its CPU, RAM and disk bars and the machines running (`node:` keeps one, then its counts become the subtitle). The round button at the top right (`zoom: false` removes it) shows the node card in its place, with the same options; a click anywhere outside the card brings the compact view back. Options: `node`, `title` (the header's, over several nodes; else the node's), `zoom`, `show_title`, `show_subtitle`, `illustration`, `illustration_theme`, `language`, and those of the node card for the zoomed view (`show_vms`, `show_containers`, `show_storage`, `show_stopped`, `show_history`, `show_actions`, `max_items`, `collapsed`), which can be set on the mini card too, in YAML or in its visual editor.

### Virtual machine or container card

```yaml
type: custom:proxmox-guest-card
guest: 102          # a VMID; guests: [100, 202] stacks several machines
```

| Option | Default | Description |
|---|---|---|
| `guest` / `guests` | — | The machine (its VMID, or its name), or a list of them; `server/VMID` (e.g. `pve2/100`) picks the machine of one server, the server being a node's name or a Proxmox VE entry's title |
| `node` | — | The server of the machines given by VMID or name: a node's name, or a Proxmox VE entry's title (for several servers that are not a cluster, whose VMIDs both start at 100) |
| `show_network` | `true` | Download and upload of the machine |
| `show_history` | `true` | `false`: the CPU and RAM gauges without their 24-hour curves (no history is fetched) |
| `show_actions` | `true` | The buttons that fit its status (administrators only) |
| `title` | the machine's name | The header's title (with a single machine) |
| `show_title` | `true` | The machine's name in the header |
| `show_subtitle` | `true` | `VM 102 · pve1 · Up for 12 days` under it |
| `illustration` | `true` | The banner with the rack: green while running, grey when stopped, amber when suspended, red when unavailable; `false` for the classic header |
| `animations` | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `illustration_theme` | `auto` | Day or night picture of the banner (`auto` follows the Home Assistant theme: night with a dark theme, day with a light theme) |
| `language` | Home Assistant's | One of the 22 languages below |

With several Proxmox VE servers numbering their machines from 100, a VMID can match a machine on each: the card then shows no machine but which servers have it, until `node` or `server/VMID` picks one. The visual editor offers `node` when there are several servers (the machine list then shows that server's only) and stores `server/VMID` for a VMID found on several servers.

A running machine shows its CPU, RAM and disk gauges (24-hour curves behind CPU and RAM); a stopped one its CPUs, RAM and disk size.

### Virtual machine or container mini card

```yaml
type: custom:proxmox-guest-mini-card
guests: [102, 202, 101]
```

One line per machine: CPU and RAM bars while it runs, else its status and a quick **Start** or **Resume** (administrators). The zoom button shows the full card in its place. Options: those of the machine card, and `zoom`.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card.png" alt="Node card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card-dark.png" alt="Node card dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card-options.png" alt="Node card, two machines per list, no stopped machine" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card-options-dark.png" alt="Node card, two machines per list, no stopped machine dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card-confirm.png" alt="Node card asking to confirm a restart" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/card-confirm-dark.png" alt="Node card asking to confirm a restart dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/mini-card.png" alt="Node mini card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/mini-card-dark.png" alt="Node mini card dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/mini-card-zoom.png" alt="Node mini card zoomed in" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/mini-card-zoom-dark.png" alt="Node mini card zoomed in dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-card.png" alt="Virtual machine card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-card-dark.png" alt="Virtual machine card dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-card-stopped.png" alt="Stopped container" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-card-stopped-dark.png" alt="Stopped container dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-mini-card.png" alt="Machine mini card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-mini-card-dark.png" alt="Machine mini card dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-mini-card-zoom.png" alt="Machine mini card zoomed in" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/guest-mini-card-zoom-dark.png" alt="Machine mini card zoomed in dark" width="400"> |

The banner's animations: the status lights of the rack and its network uplink, a cable along the floor whose packets flow into the rack in the state's colour (a stopped machine's banner is still, its cable grey):

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-running.gif" alt="Banner, all machines running: the status lights blinking, packets flowing in" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-running-dark.gif" alt="Banner, all machines running: the status lights blinking, packets flowing in dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-warning.gif" alt="Banner, some machines stopped: their lights off, slower amber packets" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-warning-dark.gif" alt="Banner, some machines stopped: their lights off, slower amber packets dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-down.gif" alt="Banner, node down: its red light and the uplink red dashes blinking" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-proxmox/main/screenshots/header-down-dark.gif" alt="Banner, node down: its red light and the uplink red dashes blinking dark" width="400"> |

## How it works

The Proxmox VE integration creates one device per node, virtual machine, container and storage. The panel's integration reads the device and entity registries and tells the panel which entity is which: each device is recognized by its identifier (`<entry>_node_<id>`, `<entry>_vm_<vmid>`, `<entry>_container_<vmid>`, `<entry>_storage_<name>`), and each entity by the end of its unique ID (`node_cpu`, `vm_memory`, `start`, `snapshot_create`…), so renamed entities and entity IDs in another language are supported. The custom Proxmox VE integration is read the same way, from its own identifiers (`<entry>_NODE_<node>`, `<entry>_QEMU_<vmid>`, `<entry>_LXC_<vmid>`, `<entry>_STORAGE_<name>`) and description keys (`cpu`, `memory_used_perc`, `status_raw`, `startall`…; `<entry>_backup_<node>_finished` for the last backup). Disabled entities are reported too, which is how the Backups tab knows that the backup sensors are off.

The cards get the same inventory from a command every user may call (`proxmox_panel/cards`), kept 5 minutes for every card of the page: it names the entities, whose values any user can already read in their states.

The inventory is scanned again only when the device or entity registry changes, or a Proxmox entry changes state or title; the panel, the cards and the sidebar count (every 5 minutes) reuse the last scan otherwise.

The panel and the cards then read the states as Home Assistant updates them (every 60 seconds by default in the Proxmox VE integration), and an action is a press of the matching button entity (`button.press`). The 24-hour curves come from the recorder's history of the nodes' CPU and RAM sensors. Several Proxmox VE servers (several entries) are shown together, with a node filter.

Sizes are shown in base 1024 (KiB, MiB, GiB, TiB) with 2, 1 or 0 decimals as the value grows, percentages as whole numbers, and download in green, upload in blue, as in the other ha-* projects.

## Development

```bash
pip install -r requirements_test.txt && pytest   # integration tests (Home Assistant test harness)
npm ci && npm test                               # assembles the panel and the cards (npm run build), then their tests
npm run screenshots                              # renders the panel and the cards with mock data into screenshots/ (GIFs need ffmpeg)
```

The panel (`proxmox-panel.js`) and the cards (`proxmox-cards.js`) are plain JavaScript modules served by the integration from `custom_components/proxmox_panel/frontend/`, sharing `proxmox-common.js` (strings, icons, formatting) and their language files (`frontend/i18n/`). Their source is split into ES modules under `src/proxmox-panel/` and `src/proxmox-cards/` (entry `index.js`); `npm run build` (`scripts/build-frontend.mjs`) assembles each into its file in `frontend/`, which is not committed (the release builds it into the zip). The modules share one scope, so top-level names stay unique across them, and a new module must be listed in its `index.js`.

### Releasing

1. Bump the version in `custom_components/proxmox_panel/manifest.json`, `const.py` (`VERSION`), `src/proxmox-panel/core.js` (`PROXMOX_PANEL_VERSION`), `src/proxmox-cards/constants.js` (`PROXMOX_CARDS_VERSION`) and `package.json` (`npm install` updates `package-lock.json`)
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-proxmox/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it checks that the versions agree, creates the tag and the GitHub release with the changelog section as notes, and attaches `proxmox_panel.zip`

## Translations

The panel and the cards auto-detect the language from your Home Assistant settings (the cards' `language` option overrides it). English is built in; the other languages are loaded on demand. Currently supported:

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Regional variants fall back to the base language (`it-IT` → `it`, `nl-BE` → `nl`); Brazilian Portuguese (`pt-BR`) uses the European Portuguese translation. Counts read "label: {n}" in every language (`VMs: 4`, `Storage: 3`), so that no plural form is ever wrong.

Contributions for additional languages are welcome!

## Trademark

Proxmox® is a registered trademark of Proxmox Server Solutions GmbH. This project is not affiliated with or endorsed by Proxmox Server Solutions GmbH; the logo is used to identify the integration it works with. The Proxmox Extended Sensors logo belongs to its author ([Javisen/proxmox_sensors](https://github.com/Javisen/proxmox_sensors)) and is used only to identify that integration.

## License

[MIT](https://github.com/juju35/ha-proxmox/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
