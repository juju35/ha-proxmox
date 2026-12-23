"""Sidebar panel and its WebSocket commands.

The panel (``frontend/proxmox-panel.js``) has six tabs: Nodes, Virtual machines, Containers, Storage, Backups and
Settings. It reads the states of the Proxmox VE entities and acts by pressing their buttons, so it only needs:

- ``proxmox_panel/inventory``: the nodes, virtual machines, containers and storages with their entity ids, the hidden
  nodes, what runs on them and the machines and storages the Hide disabled setting leaves out (every node is listed
  in ``all_nodes`` for the settings; the Hide unavailable setting is applied by the panel from the live states);
- ``proxmox_panel/settings`` / ``proxmox_panel/update_settings``: the settings (options of the entry);
- ``proxmox_panel/cards``: what the Lovelace cards need (the inventory and whether actions are confirmed).

The panel and its commands are for administrators only; the cards' command answers every user, as the cards show
values every user can read in the states anyway (their actions are offered to administrators only).
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.auth.permissions import AbstractPermissions
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import panel_custom, websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_CONFIRM_ACTIONS,
    CONF_EXPECTED,
    CONF_HIDDEN_ENTRIES,
    CONF_HIDDEN_NODES,
    CONF_HIDE_DISABLED,
    CONF_PHONE_HEADER,
    DEFAULTS,
    DOMAIN,
    PANEL_ICON,
    PANEL_PATH,
    PANEL_TITLE,
    PANEL_URL,
    PHONE_HEADERS,
    PROXMOX_SENSORS_DOMAIN,
    PROXMOX_VE_DOMAINS,
    VERSION,
)
from .discovery import CUSTOM_SLOTS, SLOTS, async_inventory


def settings(entry: ConfigEntry | None) -> dict[str, Any]:
    """The settings, defaults filled in (an option no longer offered is left out)."""
    options = entry.options if entry else {}
    current = {key: options.get(key, default) for key, default in DEFAULTS.items()}
    current[CONF_EXPECTED] = list(current[CONF_EXPECTED] or [])
    current[CONF_HIDDEN_NODES] = list(current[CONF_HIDDEN_NODES] or [])
    current[CONF_HIDDEN_ENTRIES] = list(current[CONF_HIDDEN_ENTRIES] or [])
    return current


# Every list whose items belong to a node (through their ``node`` device id)
NODE_CHILDREN = ("vm", "container", "storage", "disk", "pbs")


def node_name(node: dict[str, Any]) -> str:
    """A node's Proxmox name: Proxmox VE keys it ``node/<name>``, Proxmox Extended Sensors by its bare name."""
    return str(node["key"]).removeprefix("node/")


def node_choices(inventory: dict[str, Any]) -> list[dict[str, str]]:
    """Every node once by its name, for the Visible nodes setting: a node seen by Proxmox VE and Proxmox Extended
    Sensors is two devices of the same name."""
    seen: dict[str, str] = {}
    for node in inventory.get("node", []):
        seen.setdefault(node_name(node), node["name"])
    return [{"key": key, "name": name} for key, name in seen.items()]


def visible_inventory(inventory: dict[str, Any], hidden: list[str]) -> dict[str, Any]:
    """The inventory without the hidden nodes (by name) and everything on them (juju35/ha-proxmox#50)."""
    if not hidden:
        return inventory
    names = set(hidden)
    ids = {node["id"] for node in inventory.get("node", []) if node_name(node) in names}
    out = {**inventory, "node": [node for node in inventory.get("node", []) if node["id"] not in ids]}
    for kind in NODE_CHILDREN:
        out[kind] = [item for item in inventory.get(kind, []) if item.get("node") not in ids]
    return out


def instance_choices(inventory: dict[str, Any]) -> list[dict[str, str]]:
    """Every config entry (instance) once by its title, for the Visible instances setting: the Proxmox VE entries and
    the Proxmox Extended Sensors ones, told apart by their integration when they share a title."""
    choices: list[dict[str, str]] = []
    seen: set[str] = set()
    entries = inventory.get("entries", [])
    titles = [entry["title"] for entry in entries]
    for entry in entries:
        if entry["entry_id"] in seen:
            continue
        seen.add(entry["entry_id"])
        name = entry["title"]
        if titles.count(name) > 1:
            name = f"{name} ({entry.get('source') or entry.get('domain') or DOMAIN})"
        choices.append({"key": entry["entry_id"], "name": name})
    return choices


def visible_instances(inventory: dict[str, Any], hidden: list[str]) -> dict[str, Any]:
    """The inventory without the hidden config entries (instances) and everything they bring.

    An item goes when every entry that reports it is hidden (an object two entries report is one item since the
    duplicates are dropped, and it stays while one of them is ticked); a node that goes takes its machines, containers,
    storage, disks and datastores with it, whichever entry reports them.
    """
    if not hidden:
        return inventory
    names = set(hidden)

    def hidden_item(item: dict[str, Any]) -> bool:
        return set(item.get("entry_ids") or [item.get("entry_id")]) <= names

    ids = {node["id"] for node in inventory.get("node", []) if hidden_item(node)}
    out = {**inventory, "node": [node for node in inventory.get("node", []) if node["id"] not in ids]}
    for kind in NODE_CHILDREN:
        out[kind] = [item for item in inventory.get(kind, []) if not hidden_item(item) and item.get("node") not in ids]
    return out


def _button_slots(kind: str) -> set[str]:
    """The item's slots that are buttons: the actions (start, stop…), which act on the item and read no value."""
    return set(SLOTS.get(kind, {}).get("button", {}).values()) | set(
        CUSTOM_SLOTS.get(kind, {}).get("button", {}).values()
    )


def _value_entities(item: dict[str, Any]) -> dict[str, str]:
    """The slots of the item that tell something about it, with their entity id.

    The buttons are left out: their state is the time they were last pressed (``unknown`` until then), restored
    across restarts, so it says nothing about the item — a machine deleted from Proxmox would look alive through a
    button pressed once (juju35/ha-proxmox#52).
    """
    buttons = _button_slots(item.get("kind") or "")
    return {
        slot: entity_id
        for slot, entity_id in (item.get("entities") or {}).items()
        if slot not in buttons and not entity_id.startswith("button.")
    }


def _value_disabled(item: dict[str, Any]) -> list[str]:
    """The slots of the item that are disabled in Home Assistant, the buttons left out."""
    buttons = _button_slots(item.get("kind") or "")
    return [slot for slot in item.get("disabled") or [] if slot not in buttons]


def _all_disabled(item: dict[str, Any]) -> bool:
    """Whether every entity of the item is disabled in Home Assistant (none is enabled, some are disabled).

    The buttons are not counted: a machine left with only its actions would otherwise stay in the panel forever.
    """
    return not _value_entities(item) and bool(_value_disabled(item))


def filtered_inventory(inventory: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """The inventory without the items the Hide disabled setting leaves out.

    Disabled entities come from the entity registry, whose changes drop the cached inventory, so the filter can run
    here. The Hide unavailable setting is applied by the panel and the sidebar count from the live states instead: an
    item hidden here would not come back when its server is powered on again until the inventory is read again.
    The nodes are never filtered: a node that is down is what the sidebar count warns about, and the Visible nodes
    setting already hides a whole server. The cached inventory is left untouched.
    """
    if not current.get(CONF_HIDE_DISABLED):
        return inventory
    out = {**inventory}
    for kind in NODE_CHILDREN:
        out[kind] = [item for item in inventory.get(kind, []) if not _all_disabled(item)]
    return out


def _entry(hass: HomeAssistant) -> ConfigEntry | None:
    entries = hass.config_entries.async_entries(DOMAIN)
    return entries[0] if entries else None


async def async_register_panel(hass: HomeAssistant) -> None:
    """Add Proxmox to the sidebar, for administrators only."""
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_PATH,
        webcomponent_name="proxmox-panel",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{PANEL_URL}?v={VERSION}",
        require_admin=True,
        config={"version": VERSION},
    )


# The last inventory, kept until the device or entity registry changes or a Proxmox entry changes state or title
INVENTORY_CACHE = f"{DOMAIN}_inventory"


def _entries_key(hass: HomeAssistant) -> tuple:
    return tuple(
        (entry.entry_id, entry.state.value, entry.title)
        for domain in (*PROXMOX_VE_DOMAINS, PROXMOX_SENSORS_DOMAIN)
        for entry in hass.config_entries.async_entries(domain)
    )


@callback
def cached_inventory(hass: HomeAssistant) -> dict[str, Any]:
    """The inventory, scanned again only when something it reads may have changed (not on every panel or card call)."""
    key = _entries_key(hass)
    cache = hass.data.get(INVENTORY_CACHE)
    if cache is None or cache[0] != key:
        cache = hass.data[INVENTORY_CACHE] = (key, async_inventory(hass).as_dict())
    return cache[1]


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """The panel's WebSocket commands, and the inventory dropped when the registries change."""
    for command in (_ws_inventory, _ws_cards, _ws_settings, _ws_update_settings):
        websocket_api.async_register_command(hass, command)

    @callback
    def _drop(_: Event) -> None:
        hass.data.pop(INVENTORY_CACHE, None)

    hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _drop)
    hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _drop)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/inventory"})
@websocket_api.require_admin
@callback
def _ws_inventory(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    current = settings(_entry(hass))
    inventory = cached_inventory(hass)
    kept = visible_inventory(inventory, current[CONF_HIDDEN_NODES])
    shown = filtered_inventory(visible_instances(kept, current[CONF_HIDDEN_ENTRIES]), current)
    connection.send_result(
        msg["id"],
        {
            **shown,
            "all_nodes": node_choices(inventory),
            "all_entries": instance_choices(inventory),
            "settings": current,
        },
    )


def readable_inventory(inventory: dict[str, Any], permissions: AbstractPermissions) -> dict[str, Any]:
    """The inventory without the entities a user may not read, nor the items that have none left for them."""
    if permissions.access_all_entities(POLICY_READ):
        return inventory
    out = {**inventory}
    for kind in ("node", *NODE_CHILDREN):
        out[kind] = []
        for item in inventory.get(kind, []):
            entities = {
                slot: entity_id
                for slot, entity_id in (item.get("entities") or {}).items()
                if permissions.check_entity(entity_id, POLICY_READ)
            }
            if entities:
                out[kind].append({**item, "entities": entities})
    return out


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/cards"})
@callback
def _ws_cards(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    current = settings(_entry(hass))
    inventory = readable_inventory(cached_inventory(hass), connection.user.permissions)
    connection.send_result(msg["id"], {**inventory, "confirm_actions": current[CONF_CONFIRM_ACTIONS]})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings"})
@websocket_api.require_admin
@callback
def _ws_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(msg["id"], {"settings": settings(_entry(hass))})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/update_settings",
        **{
            vol.Optional(key): bool
            for key in DEFAULTS
            if key not in (CONF_HIDDEN_NODES, CONF_HIDDEN_ENTRIES, CONF_EXPECTED, CONF_PHONE_HEADER)
        },
        vol.Optional(CONF_PHONE_HEADER): vol.In(PHONE_HEADERS),
        vol.Optional(CONF_EXPECTED): [str],
        vol.Optional(CONF_HIDDEN_NODES): [str],
        vol.Optional(CONF_HIDDEN_ENTRIES): [str],
    }
)
@websocket_api.require_admin
@callback
def _ws_update_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if (entry := _entry(hass)) is None:
        connection.send_result(msg["id"], {"ok": False, "error": "not_found"})
        return
    current = settings(entry)
    updated = {**current, **{key: msg[key] for key in DEFAULTS if key in msg}}
    if updated != current:
        hass.config_entries.async_update_entry(entry, options=updated)
    connection.send_result(msg["id"], {"ok": True, "settings": updated})
