"""What the Proxmox VE integration offers, read from the device and entity registries.

The core ``proxmoxve`` integration makes one device per node, virtual machine, container and storage, with these
identifiers (``<entry>`` is its config entry id):

- ``<entry>_node_<node id>`` (the node id is Proxmox's, e.g. ``node/pve1``);
- ``<entry>_vm_<vmid>``, ``<entry>_container_<vmid>``;
- ``<entry>_storage_<storage>``.

Each entity's unique id ends with the key of its description (``node_cpu``, ``vm_memory``, ``start``…). The panel
gets, per device, the entity id of each "slot" it shows (``cpu``, ``memory``, ``running``, ``start``…) and the slots
whose entity is disabled (the backup sensors are disabled by default), so that it can say how to enable them.
Nothing here talks to Proxmox: the panel reads the states, and acts by pressing the integration's buttons.

The custom "Proxmox VE" integration (dougiteixeira/proxmoxve, juju35/ha-proxmox#12) is read too: under the same
``proxmoxve`` domain up to 5.x, under ``proxmoxve_custom`` from 6.0 (juju35/ha-proxmox#32). Its identifiers carry the
kind in upper case (``<entry>_NODE_<node>``, ``<entry>_QEMU_<vmid>``, ``<entry>_LXC_<vmid>``,
``<entry>_STORAGE_<storage>``) and its unique ids are ``<entry>_<resource>_<key>`` with keys of its own
(``CUSTOM_SLOTS``); the backup entities of a node are ``<entry>_backup_<node>_<key>``.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, replace
from typing import Any
from urllib.parse import urlsplit

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import PROXMOX_SENSORS_DOMAIN, PROXMOX_VE_DOMAINS

# Per kind of device and entity domain: the description keys of the proxmoxve integration and the panel's slot for
# each. A key is matched as the end of the unique id, the longest first (``vm_status`` before ``status``).
SLOTS: dict[str, dict[str, dict[str, str]]] = {
    "node": {
        "sensor": {
            "node_cpu": "cpu",
            "node_max_cpu": "max_cpu",
            "node_memory": "memory",
            "node_max_memory": "max_memory",
            "node_memory_percentage": "memory_pct",
            "node_disk": "disk",
            "node_max_disk": "max_disk",
            "node_uptime": "uptime",
            "node_status": "status",
            "node_backup_last_backup": "last_backup",
            "backup_last_backup": "last_backup",
            "node_backup_duration": "backup_duration",
        },
        "binary_sensor": {"status": "running", "node_backup_status": "backup_problem"},
        "button": {
            "reboot": "reboot",
            "shutdown": "shutdown",
            "start_all": "start_all",
            "stop_all": "stop_all",
            "suspend_all": "suspend_all",
        },
        "update": {"node_update": "update"},
    },
    "vm": {
        "sensor": {
            "vm_cpu": "cpu",
            "vm_max_cpu": "max_cpu",
            "vm_memory": "memory",
            "vm_max_memory": "max_memory",
            "vm_memory_percentage": "memory_pct",
            "vm_disk": "disk",
            "vm_max_disk": "max_disk",
            "vm_uptime": "uptime",
            "vm_status": "status",
            "vm_netin": "netin",
            "vm_netout": "netout",
        },
        "binary_sensor": {"status": "running"},
        "button": {
            key: key
            for key in (
                "start",
                "stop",
                "restart",
                "pause",
                "hibernate",
                "resume",
                "reset",
                "shutdown",
                "snapshot_create",
            )
        },
    },
    "container": {
        "sensor": {
            "container_cpu": "cpu",
            "container_max_cpu": "max_cpu",
            "container_memory": "memory",
            "container_max_memory": "max_memory",
            "container_memory_percentage": "memory_pct",
            "container_disk": "disk",
            "container_max_disk": "max_disk",
            "container_uptime": "uptime",
            "container_status": "status",
            "container_netin": "netin",
            "container_netout": "netout",
        },
        "binary_sensor": {"status": "running"},
        "button": {key: key for key in ("start", "stop", "restart", "snapshot_create")},
    },
    "storage": {
        "sensor": {
            "storage_used": "used",
            "storage_total": "total",
            "storage_available": "available",
            "storage_used_percentage": "used_pct",
        },
        "binary_sensor": {"storage_active": "active", "storage_enabled": "enabled", "storage_shared": "shared"},
    },
}
KINDS = tuple(SLOTS)
# The description keys of the built-in integration's storage entities, that end their unique ids.
_STORAGE_KEYS = tuple(key for keys in SLOTS["storage"].values() for key in keys)

# The custom integration's kinds (upper case in its identifiers) and description keys, matched exactly once the
# ``<entry>_<resource>_`` prefix of the unique id is removed.
CUSTOM_KINDS = {"NODE": "node", "QEMU": "vm", "LXC": "container", "STORAGE": "storage"}
_CUSTOM_GUEST: dict[str, dict[str, str]] = {
    "sensor": {
        "cpu": "cpu",
        "memory_used": "memory",
        "memory_total": "max_memory",
        "memory_used_perc": "memory_pct",
        "disk_used": "disk",
        "disk_total": "max_disk",
        "uptime": "uptime",
        "status_raw": "status",
        "network_in": "netin",
        "network_out": "netout",
    },
    "binary_sensor": {"status": "running"},
    "button": {
        "start": "start",
        "stop": "stop",
        "reboot": "restart",
        "suspend": "pause",
        "hibernate": "hibernate",
        "resume": "resume",
        "reset": "reset",
        "shutdown": "shutdown",
        "snapshot": "snapshot_create",
    },
}
CUSTOM_SLOTS: dict[str, dict[str, dict[str, str]]] = {
    "node": {
        "sensor": {
            "cpu": "cpu",
            "cpus": "max_cpu",
            "memory_used": "memory",
            "memory_total": "max_memory",
            "memory_used_perc": "memory_pct",
            "disk_used": "disk",
            "disk_total": "max_disk",
            "uptime": "uptime",
            "status_raw": "status",
        },
        "binary_sensor": {"status": "running"},
        "button": {
            "reboot": "reboot",
            "shutdown": "shutdown",
            "startall": "start_all",
            "stopall": "stop_all",
            "suspendall": "suspend_all",
        },
        "update": {"node_update": "update"},
    },
    "vm": _CUSTOM_GUEST,
    "container": _CUSTOM_GUEST,
    "storage": {
        "sensor": {
            "disk_used": "used",
            "disk_total": "total",
            "disk_free": "available",
            "disk_used_perc": "used_pct",
        },
        "binary_sensor": {"active": "active", "enabled": "enabled", "shared": "shared"},
    },
}
# A node's backup entities, ``<entry>_backup_<node>_<key>``.
CUSTOM_BACKUP_SLOTS = {
    "sensor": {"finished": "last_backup", "duration": "backup_duration"},
    "binary_sensor": {"status": "backup_problem"},
}

# ── Proxmox Extended Sensors (proxmox_sensors, juju35/ha-proxmox#14) ──
#
# A separate integration (domain ``proxmox_sensors``), read the same way but from its own devices and entities. The
# resource is in the device identifier; the metric is in the entity's translation key (its unique ids embed a per-entry
# UUID and are not predictable, but the translation keys are stable). It adds the node's temperature and health, the
# physical disks (SMART) and the Proxmox Backup Server datastores, which the Proxmox VE integration has no equivalent
# for. Guests and storages carry ``via_device_id`` to their node, as the Proxmox VE devices do.

# Device identifier → kind. Guests end with the vmid and ``_v1``; the others are known prefixes.
_SENSORS_GUEST = re.compile(r"^proxmox_(vm|ct)_.+_(\d+)_v1$")
_SENSORS_PREFIXES: tuple[tuple[str, str], ...] = (
    ("proxmox_physical_disk_v2_", "disk"),
    ("proxmox_disks_group_", "disk"),
    ("proxmox_storage_", "storage"),
    ("proxmox_node_", "node"),
    ("pbs_datastore:", "pbs"),
    ("pbs_maintenance:", "pbs"),
    ("datastore_", "pbs"),
    ("maintenance_", "pbs"),
)

# Per kind and entity domain: the proxmox_sensors translation key of each entity and the panel's slot for it.
_SENSORS_GUEST_BUTTONS = {
    f"{{kind}}_{command}": "restart" if command == "reboot" else command
    for command in ("start", "shutdown", "stop", "reboot", "reset", "pause", "hibernate", "resume")
}
SENSORS_SLOTS: dict[str, dict[str, dict[str, str]]] = {
    "node": {
        "sensor": {
            "node_cpu": "cpu",
            "node_memory_usage": "memory_pct",
            "node_rootfs_usage": "disk_pct",
            "node_uptime": "uptime",
            "node_load_average": "load",
            "node_network_rx": "netin",
            "node_network_tx": "netout",
            "cpu_temperature": "temperature",
            "node_score": "health_score",
            "node_iowait": "io_wait",
            "node_updates": "updates",
        },
        "binary_sensor": {
            "node_overloaded": "overloaded",
            "node_disk_overloaded": "disk_overloaded",
            "node_stressed": "stressed",
        },
    },
    "vm": {
        "sensor": {
            "vm_status": "status",
            "vm_cpu_usage": "cpu",
            "vm_memory_used": "memory",
            "vm_memory_total": "max_memory",
            "vm_disk_usage": "disk_pct",
            "vm_disk_total": "max_disk",
            "vm_uptime": "uptime",
            "vm_network_rx": "netin",
            "vm_network_tx": "netout",
        },
        "button": {key.format(kind="vm"): slot for key, slot in _SENSORS_GUEST_BUTTONS.items()},
    },
    "container": {
        "sensor": {
            "ct_status": "status",
            "ct_cpu_usage": "cpu",
            "ct_memory_used": "memory",
            "ct_memory_total": "max_memory",
            "ct_disk_used": "disk",
            "ct_disk_total": "max_disk",
            "ct_uptime": "uptime",
            "ct_network_rx": "netin",
            "ct_network_tx": "netout",
        },
        "button": {
            key.format(kind="ct"): slot
            for key, slot in _SENSORS_GUEST_BUTTONS.items()
            if key.split("_", 1)[1] in ("start", "shutdown", "stop", "reboot")
        },
    },
    "storage": {
        "sensor": {
            "storage_usage": "used_pct",
            "storage_used": "used",
            "storage_total": "total",
            "storage_free": "available",
        },
    },
    "disk": {
        "sensor": {
            "disk_size": "size",
            "disk_smart_status": "health",
            "disk_temperature_c": "temperature",
            "hw_nvme_temperature": "temperature",
            "disk_percentage_used": "wearout",
            "disk_available_spare": "spare",
            "disk_power_on_hours": "power_on",
            "zfs_health": "zfs_health",
        },
    },
    "pbs": {
        "sensor": {
            "pbs_datastore_usage": "used_pct",
            "pbs_dedup": "dedup",
            "pbs_gc_status": "gc_status",
            "pbs_prune_status": "prune_status",
            "pbs_verify_status": "verify_status",
            "pbs_last_backup_time": "last_backup",
            "pbs_last_backup_status": "backup_status",
            "pbs_last_backup_size": "backup_size",
        },
    },
}

# The sorting prefixes the integration adds to device names ("1. Node: pve1", "2. SSD Samsung 1 TB", "Datastore: x").
_SENSORS_NAME_PREFIX = re.compile(r"^(?:\d+\.\s*)?(?:Node:\s*)?")


def parse_sensors_identifier(identifier: str) -> tuple[str, str] | None:
    """(kind, key) of a proxmox_sensors device identifier, or None. The key is the vmid for a guest, else the
    identifier itself (only the kind and the device's own name are shown for nodes, disks, storages and datastores)."""
    if match := _SENSORS_GUEST.match(identifier):
        return ("vm" if match.group(1) == "vm" else "container", match.group(2))
    for prefix, kind in _SENSORS_PREFIXES:
        if identifier.startswith(prefix):
            return kind, identifier
    return None


def sensors_slot_of(kind: str, domain: str, translation_key: str | None) -> str | None:
    """The panel's slot for a proxmox_sensors entity, from its translation key."""
    if not translation_key:
        return None
    return SENSORS_SLOTS.get(kind, {}).get(domain, {}).get(translation_key)


def _clean_sensors_name(name: str) -> str:
    """A device name without the number the integration prefixes for sorting ("1. Node: pve1" → "pve1")."""
    return _SENSORS_NAME_PREFIX.sub("", name).strip() or name


@dataclass
class Item:
    """A node, virtual machine, container or storage of Proxmox VE, as the panel shows it."""

    id: str  # device id in Home Assistant
    kind: str
    name: str
    entry_id: str
    key: str  # node id, vmid or storage name, as in the device identifier
    node: str | None = None  # device id of the node it belongs to
    url: str | None = None
    source: str = "proxmoxve"  # "proxmoxve" or "sensors" (Proxmox Extended Sensors)
    entities: dict[str, str] = field(default_factory=dict)
    disabled: list[str] = field(default_factory=list)
    # Every config entry that reports this object: its own, plus those whose copy was merged into it
    entry_ids: list[str] = field(default_factory=list)


@dataclass
class Inventory:
    """Everything the panel lists, with the state of the Proxmox VE entries."""

    configured: bool = False
    entries: list[dict[str, Any]] = field(default_factory=list)
    node: list[Item] = field(default_factory=list)
    vm: list[Item] = field(default_factory=list)
    container: list[Item] = field(default_factory=list)
    storage: list[Item] = field(default_factory=list)
    disk: list[Item] = field(default_factory=list)  # physical disks (Proxmox Extended Sensors)
    pbs: list[Item] = field(default_factory=list)  # Proxmox Backup Server datastores

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# Every list the inventory sorts and the frontend reads (guests and storages are grouped under their node).
INVENTORY_KINDS = ("node", "vm", "container", "storage", "disk", "pbs")


def parse_identifier(entry_id: str, identifier: str) -> tuple[str, str, bool] | None:
    """(kind, key, custom) of a proxmoxve device identifier of this entry, or None: custom is True for the custom
    integration's upper-case kinds."""
    prefix = f"{entry_id}_"
    if not identifier.startswith(prefix):
        return None
    kind, sep, key = identifier[len(prefix) :].partition("_")
    if not sep or not key:
        return None
    if kind in CUSTOM_KINDS:
        return CUSTOM_KINDS[kind], key, True
    if kind not in KINDS:
        return None
    return kind, key, False


def slot_of(kind: str, domain: str, unique_id: str) -> str | None:
    """The panel's slot for an entity of a device of this kind, from the end of its unique id."""
    keys = SLOTS.get(kind, {}).get(domain, {})
    for key in sorted(keys, key=len, reverse=True):
        if unique_id == key or unique_id.endswith(f"_{key}"):
            return keys[key]
    return None


def custom_slot_of(entry_id: str, kind: str, key: str, domain: str, unique_id: str) -> str | None:
    """The panel's slot for an entity of the custom integration: ``<entry>_<resource>_<key>``, ``<resource>`` being the
    device's key (node name, vmid, storage) or, for a node's backups, ``backup_<node>``."""
    tail = unique_id.removeprefix(f"{entry_id}_")
    if kind == "node" and tail.startswith(f"backup_{key}_"):
        return CUSTOM_BACKUP_SLOTS.get(domain, {}).get(tail[len(f"backup_{key}_") :])
    keys = CUSTOM_SLOTS.get(kind, {}).get(domain, {})
    if tail.startswith(f"{key}_"):
        return keys.get(tail[len(key) + 1 :])
    # A storage whose resource in the unique id is spelled otherwise (``storage/local``): its key ends the unique id.
    if kind == "storage":
        for name in sorted(keys, key=len, reverse=True):
            if tail.endswith(f"_{name}"):
                return keys[name]
    return None


def storage_node_of(entry_id: str, storage: str, unique_id: str) -> str | None:
    """The node of a storage entity of the built-in integration, from its unique id
    ``<entry>_<node>_<storage>_<key>`` (``<key>`` one of its storage descriptions), or None when the unique id is not
    spelled that way."""
    tail = unique_id.removeprefix(f"{entry_id}_")
    for key in sorted(_STORAGE_KEYS, key=len, reverse=True):
        end = f"_{storage}_{key}"
        if tail.endswith(end) and len(tail) > len(end):
            return tail[: -len(end)]
    return None


def _split_storage(entry_id: str, nodes: list[Item], pending: list[tuple[Item, dict[str, Item]]]) -> list[Item]:
    """One storage item per node: a storage defined at cluster level is one device of the built-in integration
    holding the entities of every node (juju35/ha-proxmox#63). Each copy goes under the node named in its unique ids,
    with the node in its Proxmox link; a node the inventory does not know keeps the device's own node."""
    node_ids = {n.key.rsplit("/", 1)[-1]: n.id for n in nodes if n.entry_id == entry_id}
    out: list[Item] = []
    for item, per_node in pending:
        for name, copy in sorted(per_node.items()):
            copy.node = node_ids.get(name, item.node)
            if copy.url and len(per_node) > 1:
                copy.url = re.sub(
                    rf"(=storage/)[^/]+(/{re.escape(item.key)})(?=$|[/:?&#])",
                    lambda m, name=name: f"{m.group(1)}{name}{m.group(2)}",
                    copy.url,
                )
            # A slot shared by no unique id of this node (unexpected spelling) stays with every copy.
            for slot, entity_id in item.entities.items():
                copy.entities.setdefault(slot, entity_id)
            copy.disabled.extend(s for s in item.disabled if s not in copy.disabled and s not in copy.entities)
            out.append(copy)
    return out


def _sort_key(item: Item) -> tuple:
    if item.kind in ("vm", "container") and item.key.isdigit():
        return (0, int(item.key), item.name.lower())
    return (1, 0, item.name.lower())


def _duplicate_key(item: Item, node_keys: dict[str, str]) -> tuple[str, str, str | None, str] | None:
    """What makes two items the same object of Proxmox, or None when the item cannot be told from another entry's
    (no URL means no host)."""
    if not item.url:
        return None
    return (
        urlsplit(item.url).netloc.lower(),
        item.kind,
        node_keys.get(item.node or ""),
        # The custom integration prefixes a storage key with its node (`pve1/local-lvm`), the built-in one does not.
        item.key.rsplit("/", 1)[-1],
    )


def _drop_duplicates(inventory: Inventory) -> None:
    """Keep one item when two entries report the same object of the same node of the same Proxmox host.

    Running the built-in integration and the custom one against the same Proxmox lists every node, machine, container
    and storage twice, the second time with the entities the user disabled or left out. The
    item with the most available entities wins, so that the panel keeps the sensors that report; a tie keeps the
    first entry, in the order of ``PROXMOX_VE_DOMAINS``.
    """
    node_keys = {item.id: item.key.rsplit("/", 1)[-1] for item in inventory.node}
    node_survivors: dict[str, str] = {}
    for kind in ("node", "vm", "container", "storage"):
        items = getattr(inventory, kind)
        kept: dict[tuple, Item] = {}
        reporters: dict[tuple, list[str]] = {}
        for item in items:
            key = _duplicate_key(item, node_keys)
            if key is None:
                continue
            reporters.setdefault(key, []).append(item.entry_id)
            if key not in kept or len(item.entities) > len(kept[key].entities):
                kept[key] = item
        # The copy that stays answers for every entry that reported it (the Visible instances setting keeps it as
        # long as one of them is ticked).
        for key, item in kept.items():
            item.entry_ids = list(dict.fromkeys(reporters[key]))
        if kind == "node":
            node_survivors = {
                item.id: kept[key].id
                for item in items
                if (key := _duplicate_key(item, node_keys)) is not None and kept[key] is not item
            }
        setattr(
            inventory,
            kind,
            [item for item in items if (key := _duplicate_key(item, node_keys)) is None or kept[key] is item],
        )
    # An item of a dropped entry whose node was dropped too must show under the node that stayed.
    for kind in ("vm", "container", "storage"):
        for item in getattr(inventory, kind):
            if item.node in node_survivors:
                item.node = node_survivors[item.node]


def _add_sensors_inventory(hass: HomeAssistant, inventory: Inventory, devices, entities) -> None:
    """Add the devices and entities of every Proxmox Extended Sensors entry (juju35/ha-proxmox#14)."""
    for entry in hass.config_entries.async_entries(PROXMOX_SENSORS_DOMAIN):
        inventory.configured = True
        inventory.entries.append(
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "state": entry.state.value,
                "loaded": entry.state is ConfigEntryState.LOADED,
                "source": "sensors",
            }
        )
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            parsed = next(
                (
                    p
                    for domain, identifier in device.identifiers
                    if domain == PROXMOX_SENSORS_DOMAIN and (p := parse_sensors_identifier(identifier))
                ),
                None,
            )
            if parsed is None:
                continue
            kind, key = parsed
            name = _clean_sensors_name(device.name_by_user or device.name or key)
            item = Item(
                id=device.id,
                kind=kind,
                name=name,
                entry_id=entry.entry_id,
                key=key if kind in ("vm", "container") else name,
                node=device.via_device_id,
                url=device.configuration_url,
                source="sensors",
            )
            for ent in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
                if ent.platform != PROXMOX_SENSORS_DOMAIN:
                    continue
                slot = sensors_slot_of(kind, ent.domain, ent.translation_key)
                if slot is None:
                    continue
                if ent.disabled_by is not None:
                    item.disabled.append(slot)
                else:
                    item.entities[slot] = ent.entity_id
            getattr(inventory, kind).append(item)


@callback
def async_inventory(hass: HomeAssistant) -> Inventory:
    """The nodes, machines, containers, storages, disks and backups of every Proxmox entry, with their entities.

    Three integrations are read the same way: the built-in Proxmox VE, the custom Proxmox VE (``proxmoxve`` up to
    5.x, ``proxmoxve_custom`` from 6.0, upper-case identifiers) and Proxmox Extended Sensors (``proxmox_sensors``,
    from its translation keys).
    """
    inventory = Inventory()
    entries = [entry for domain in PROXMOX_VE_DOMAINS for entry in hass.config_entries.async_entries(domain)]
    inventory.configured = bool(entries)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    pending_storage: list[tuple[Item, dict[str, Item]]] = []
    for entry in entries:
        inventory.entries.append(
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "state": entry.state.value,
                "loaded": entry.state is ConfigEntryState.LOADED,
                "domain": entry.domain,
            }
        )
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            parsed = next(
                (
                    p
                    for domain, identifier in device.identifiers
                    if domain == entry.domain and (p := parse_identifier(entry.entry_id, identifier))
                ),
                None,
            )
            if parsed is None:
                continue
            kind, key, custom = parsed
            item = Item(
                id=device.id,
                kind=kind,
                name=device.name_by_user or device.name or key,
                entry_id=entry.entry_id,
                key=key,
                node=device.via_device_id,
                url=device.configuration_url,
            )
            # The built-in integration puts the storages of every node that share a name on one device: their
            # entities are told apart by the node in their unique id (juju35/ha-proxmox#63).
            per_node: dict[str, Item] = {}
            for ent in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
                if ent.platform != entry.domain:
                    continue
                slot = (
                    custom_slot_of(entry.entry_id, kind, key, ent.domain, ent.unique_id)
                    if custom
                    else slot_of(kind, ent.domain, ent.unique_id)
                )
                if slot is None:
                    continue
                target = item
                node_name = (
                    storage_node_of(entry.entry_id, key, ent.unique_id) if kind == "storage" and not custom else None
                )
                if node_name:
                    target = per_node.setdefault(node_name, replace(item, entities={}, disabled=[], entry_ids=[]))
                if ent.disabled_by is not None:
                    target.disabled.append(slot)
                else:
                    target.entities[slot] = ent.entity_id
            if per_node:
                pending_storage.append((item, per_node))
            else:
                getattr(inventory, kind).append(item)
        inventory.storage.extend(_split_storage(entry.entry_id, inventory.node, pending_storage))
        pending_storage.clear()
    _drop_duplicates(inventory)
    _add_sensors_inventory(hass, inventory, devices, entities)
    for kind in INVENTORY_KINDS:
        getattr(inventory, kind).sort(key=_sort_key)
        for item in getattr(inventory, kind):
            item.disabled.sort()
    return inventory
