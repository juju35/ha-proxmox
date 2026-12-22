"""Constants for the Proxmox Panel integration."""

DOMAIN = "proxmox_panel"
VERSION = "1.15.0"

# The core Proxmox VE integration, whose devices and entities the panel shows
PROXMOX_DOMAIN = "proxmoxve"
# The custom Proxmox VE integration (dougiteixeira/proxmoxve) moved to its own domain in 6.0 (juju35/ha-proxmox#32); its
# devices and entities are the same as under ``proxmoxve`` before (upper-case kinds in the identifiers).
PROXMOX_CUSTOM_DOMAIN = "proxmoxve_custom"
# Every domain the Proxmox VE devices and entities are read from
PROXMOX_VE_DOMAINS = (PROXMOX_DOMAIN, PROXMOX_CUSTOM_DOMAIN)
# The Proxmox Extended Sensors integration (Javisen/proxmox_sensors, juju35/ha-proxmox#14): read the same way, from
# its own devices and entities, which carry the resource in the device identifier and the metric in the entity's
# translation key. It also brings a few sensors the Proxmox VE integration has no equivalent for: the node's
# temperature and health, the physical disks (SMART) and the Proxmox Backup Server datastores.
PROXMOX_SENSORS_DOMAIN = "proxmox_sensors"

# Files served by the integration, and the sidebar panel (its own path, not /proxmox_panel,
# so the frontend's panel route never shadows the files)
URL_BASE = f"/{DOMAIN}"
PANEL_URL = f"{URL_BASE}/proxmox-panel.js"
# Lovelace cards (a dashboard resource), and the module the panel and the cards share (no long-term caching)
CARDS_URL = f"{URL_BASE}/proxmox-cards.js"
COMMON_URL = f"{URL_BASE}/proxmox-common.js"
I18N_URL = f"{URL_BASE}/i18n"
PANEL_PATH = "proxmox"
PANEL_TITLE = "Proxmox"
# The Proxmox logo, from the icon set of frontend/proxmox-icons.js (loaded on every page)
PANEL_ICON = "proxmox_panel:logo"
ICONS_URL = f"{URL_BASE}/proxmox-icons.js"
# The sidebar count (nodes down + machines unavailable), loaded on every page; it imports proxmox-common.js
BADGE_URL = f"{URL_BASE}/proxmox-badge.js"

# Settings (options of the config entry), edited in the panel's Settings tab. The panel is always for
# administrators only: no setting opens it to other users.
CONF_SHOW_STOPPED = "show_stopped"
CONF_CONFIRM_ACTIONS = "confirm_actions"
CONF_HIDE_INACTIVE_STORAGE = "hide_inactive_storage"
CONF_SHOW_HISTORY = "show_history"
# Nodes left out of the panel and its sidebar count, by node name (juju35/ha-proxmox#50): a backup server powered
# on once a month, say. Their machines, containers, storage, disks and datastores go with them; the entities stay
# untouched.
CONF_EXPECTED = "expected_offline_nodes"
CONF_HIDDEN_NODES = "hidden_nodes"
# Config entries (instances) left out of the panel and everything they bring, by entry id: a second Proxmox VE entry
# read for the same server, say, or the Proxmox Extended Sensors one when only Proxmox VE is wanted. Their nodes,
# machines, containers, storage, disks and datastores go with them; the entities stay untouched in Home Assistant.
CONF_HIDDEN_ENTRIES = "hidden_entries"
# Machines, containers, storages, disks and datastores left out of the panel: the ones whose entities are all
# unavailable (a machine deleted from Proxmox, a second server powered off) and the ones whose entities are all
# disabled in Home Assistant. The entities stay untouched; the nodes themselves are kept, as a node down is what the
# sidebar count warns about (use the Visible nodes setting to hide a whole server).
CONF_HIDE_UNAVAILABLE = "hide_unavailable"
CONF_HIDE_DISABLED = "hide_disabled"
# The header on phones: "normal" (90 px) or "tall" (118 px, the scene under the title)
CONF_PHONE_HEADER = "phone_header"
PHONE_HEADERS = ("normal", "tall")
DEFAULTS = {
    CONF_SHOW_STOPPED: True,
    CONF_CONFIRM_ACTIONS: True,
    CONF_HIDE_INACTIVE_STORAGE: False,
    CONF_SHOW_HISTORY: True,
    CONF_HIDDEN_NODES: [],
    CONF_EXPECTED: [],
    CONF_HIDDEN_ENTRIES: [],
    CONF_HIDE_UNAVAILABLE: False,
    CONF_HIDE_DISABLED: False,
    CONF_PHONE_HEADER: "normal",
}
