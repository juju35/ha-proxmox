"""The inventory read from the device and entity registries of the Proxmox VE integration."""

from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.proxmox_panel import discovery, panel
from custom_components.proxmox_panel.discovery import async_inventory, custom_slot_of, parse_identifier, slot_of

PROXMOX = "proxmoxve"
# The custom Proxmox VE integration from 6.0 (#32)
PROXMOX_CUSTOM = "proxmoxve_custom"


def _device(hass, entry, identifier, name, via=None, url: str | None = "https://192.168.1.10:8006/"):
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(entry.domain, f"{entry.entry_id}_{identifier}")},
        name=name,
        configuration_url=url,
    )
    # The node it belongs to (async_get_or_create only takes via_device_id since Home Assistant 2026.10)
    return registry.async_update_device(device.id, via_device_id=via.id) if via else device


def _entity(hass, entry, device, domain, unique, disabled=False):
    return er.async_get(hass).async_get_or_create(
        domain,
        entry.domain,
        f"{entry.entry_id}_{unique}",
        config_entry=entry,
        device_id=device.id,
        disabled_by=er.RegistryEntryDisabler.INTEGRATION if disabled else None,
    )


def test_parse_identifier():
    assert parse_identifier("abc", "abc_node_node/pve1") == ("node", "node/pve1", False)
    assert parse_identifier("abc", "abc_vm_100") == ("vm", "100", False)
    assert parse_identifier("abc", "abc_container_200") == ("container", "200", False)
    assert parse_identifier("abc", "abc_storage_local-lvm") == ("storage", "local-lvm", False)
    assert parse_identifier("abc", "other_vm_100") is None
    assert parse_identifier("abc", "abc_disk_1") is None
    assert parse_identifier("abc", "abc_vm") is None
    # The custom Proxmox VE integration: kinds in upper case (#12)
    assert parse_identifier("abc", "abc_NODE_pve") == ("node", "pve", True)
    assert parse_identifier("abc", "abc_QEMU_100") == ("vm", "100", True)
    assert parse_identifier("abc", "abc_LXC_200") == ("container", "200", True)
    assert parse_identifier("abc", "abc_STORAGE_local-lvm") == ("storage", "local-lvm", True)
    assert parse_identifier("abc", "abc_DISK_pve_sda") is None


def test_custom_slot_of():
    assert custom_slot_of("e", "node", "pve", "sensor", "e_pve_cpu") == "cpu"
    assert custom_slot_of("e", "node", "pve", "sensor", "e_pve_memory_used_perc") == "memory_pct"
    assert custom_slot_of("e", "node", "pve", "binary_sensor", "e_pve_status") == "running"
    # The backup status of a node is not its running state
    assert custom_slot_of("e", "node", "pve", "binary_sensor", "e_backup_pve_status") == "backup_problem"
    assert custom_slot_of("e", "node", "pve", "sensor", "e_backup_pve_finished") == "last_backup"
    assert custom_slot_of("e", "node", "pve", "sensor", "e_replication_pve_status") is None
    assert custom_slot_of("e", "node", "pve", "button", "e_pve_startall") == "start_all"
    assert custom_slot_of("e", "vm", "100", "sensor", "e_100_status_raw") == "status"
    assert custom_slot_of("e", "vm", "100", "button", "e_100_reboot") == "restart"
    assert custom_slot_of("e", "container", "200", "sensor", "e_200_cpu") == "cpu"
    assert custom_slot_of("e", "storage", "local", "sensor", "e_local_disk_used_perc") == "used_pct"
    assert custom_slot_of("e", "storage", "local", "sensor", "e_storage/local_disk_used_perc") == "used_pct"
    assert custom_slot_of("e", "vm", "100", "sensor", "e_100_pressure_cpu_some") is None


def test_slot_of_matches_the_longest_key_per_domain():
    assert slot_of("vm", "sensor", "e_100_vm_status") == "status"
    assert slot_of("vm", "binary_sensor", "e_100_status") == "running"
    assert slot_of("node", "binary_sensor", "e_node/pve1_node_backup_status") == "backup_problem"
    assert slot_of("node", "binary_sensor", "e_node/pve1_status") == "running"
    assert slot_of("node", "sensor", "e_node/pve1_node_memory_percentage") == "memory_pct"
    assert slot_of("node", "sensor", "e_node/pve1_node_max_memory") == "max_memory"
    assert slot_of("container", "button", "e_200_snapshot_create") == "snapshot_create"
    assert slot_of("container", "button", "e_200_hibernate") is None
    assert slot_of("storage", "sensor", "e_pve1_local_storage_used_percentage") == "used_pct"
    assert slot_of("vm", "sensor", "e_100_something_else") is None


async def test_inventory(hass: HomeAssistant):
    assert async_inventory(hass).as_dict()["configured"] is False

    entry = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    node = _device(hass, entry, "node_node/pve1", "pve1")
    for domain, unique in (
        ("sensor", "node/pve1_node_cpu"),
        ("sensor", "node/pve1_node_memory_percentage"),
        ("binary_sensor", "node/pve1_status"),
        ("button", "node/pve1_start_all"),
        ("update", "node/pve1_node_update"),
    ):
        _entity(hass, entry, node, domain, unique)
    _entity(hass, entry, node, "sensor", "node/pve1_node_backup_last_backup", disabled=True)
    vm101 = _device(hass, entry, "vm_101", "win11", via=node)
    vm100 = _device(hass, entry, "vm_100", "homeassistant", via=node)
    for unique in ("100_vm_cpu", "100_vm_status"):
        _entity(hass, entry, vm100, "sensor", unique)
    _entity(hass, entry, vm100, "binary_sensor", "100_status")
    _entity(hass, entry, vm100, "button", "100_shutdown")
    _entity(hass, entry, vm101, "button", "101_start")
    ct = _device(hass, entry, "container_200", "nginx", via=node)
    _entity(hass, entry, ct, "button", "200_restart")
    storage = _device(hass, entry, "storage_local-lvm", "Storage (local-lvm)", via=node)
    _entity(hass, entry, storage, "sensor", "pve1_local-lvm_storage_used_percentage")
    _entity(hass, entry, storage, "binary_sensor", "pve1_local-lvm_storage_active")
    # A device of another integration on the same entry is left out
    dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("other", "x")}, name="x")

    inv = async_inventory(hass).as_dict()
    assert inv["configured"] is True
    assert inv["entries"] == [
        {"entry_id": entry.entry_id, "title": "192.168.1.10", "state": "loaded", "loaded": True, "domain": PROXMOX}
    ]
    [n] = inv["node"]
    assert n["name"] == "pve1" and n["key"] == "node/pve1" and n["node"] is None
    assert set(n["entities"]) == {"cpu", "memory_pct", "running", "start_all", "update"}
    assert n["entities"]["running"].startswith("binary_sensor.")
    assert n["disabled"] == ["last_backup"]
    assert [v["key"] for v in inv["vm"]] == ["100", "101"]  # by vmid
    vm = inv["vm"][0]
    assert vm["node"] == node.id
    assert set(vm["entities"]) == {"cpu", "status", "running", "shutdown"}
    assert vm["entities"]["status"].startswith("sensor.")
    assert list(inv["container"][0]["entities"]) == ["restart"]
    assert inv["storage"][0]["key"] == "local-lvm"
    assert set(inv["storage"][0]["entities"]) == {"used_pct", "active"}


@pytest.mark.parametrize("integration", [PROXMOX, PROXMOX_CUSTOM])
async def test_inventory_custom_integration(hass: HomeAssistant, integration: str):
    """The custom integration, under proxmoxve up to 5.x (#12) and proxmoxve_custom from 6.0 (#32)."""
    entry = MockConfigEntry(domain=integration, title="pve", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    node = _device(hass, entry, "NODE_pve", "Node pve")
    for domain, unique in (
        ("sensor", "pve_cpu"),
        ("sensor", "pve_memory_used_perc"),
        ("sensor", "pve_disk_used"),
        ("binary_sensor", "pve_status"),
        ("binary_sensor", "backup_pve_status"),
        ("sensor", "backup_pve_finished"),
        ("button", "pve_reboot"),
    ):
        _entity(hass, entry, node, domain, unique)
    vm = _device(hass, entry, "QEMU_100", "homeassistant", via=node)
    _entity(hass, entry, vm, "sensor", "100_cpu")
    _entity(hass, entry, vm, "sensor", "100_status_raw")
    ct = _device(hass, entry, "LXC_200", "nginx", via=node)
    _entity(hass, entry, ct, "button", "200_start")
    storage = _device(hass, entry, "STORAGE_local", "Storage local", via=node)
    _entity(hass, entry, storage, "sensor", "local_disk_used_perc")

    # Entities of another platform on the same device are left out
    er.async_get(hass).async_get_or_create(
        "sensor", "other", f"{entry.entry_id}_pve_cpu", config_entry=entry, device_id=node.id
    )

    inv = async_inventory(hass).as_dict()
    assert inv["configured"] is True and inv["entries"][0]["domain"] == integration
    [n] = inv["node"]
    assert n["key"] == "pve"
    assert set(n["entities"]) == {"cpu", "memory_pct", "disk", "running", "backup_problem", "last_backup", "reboot"}
    assert n["entities"]["running"] != n["entities"]["backup_problem"]
    assert set(inv["vm"][0]["entities"]) == {"cpu", "status"} and inv["vm"][0]["node"] == node.id
    assert list(inv["container"][0]["entities"]) == ["start"]
    assert list(inv["storage"][0]["entities"]) == ["used_pct"]


async def test_inventory_drops_what_a_second_entry_duplicates(hass: HomeAssistant):
    """Two entries on the same Proxmox (the built-in one and the custom one) list the same objects once (#32)."""
    builtin = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    builtin.add_to_hass(hass)
    custom = MockConfigEntry(domain=PROXMOX_CUSTOM, title="192.168.1.10 (8006)", state=ConfigEntryState.LOADED)
    custom.add_to_hass(hass)
    node = _device(hass, builtin, "node_node/pve1", "pve1")
    for unique in ("node/pve1_node_cpu", "node/pve1_node_memory_percentage"):
        _entity(hass, builtin, node, "sensor", unique)
    vm = _device(hass, builtin, "vm_100", "homeassistant", via=node)
    _entity(hass, builtin, vm, "sensor", "100_vm_cpu")
    _entity(hass, builtin, vm, "sensor", "100_vm_memory")
    storage = _device(hass, builtin, "storage_local-lvm", "Storage (local-lvm)", via=node)
    _entity(hass, builtin, storage, "sensor", "pve1_local-lvm_storage_used_percentage")
    # The custom integration, on the same URL: same node, vmid and storage, but its entities are disabled
    custom_node = _device(hass, custom, "NODE_pve1", "Node pve1")
    _entity(hass, custom, custom_node, "sensor", "pve1_cpu")
    custom_vm = _device(hass, custom, "QEMU_100", "homeassistant", via=custom_node)
    _entity(hass, custom, custom_vm, "sensor", "100_cpu", disabled=True)
    custom_storage = _device(hass, custom, "STORAGE_pve1/local-lvm", "Storage pve1/local-lvm", via=custom_node)
    _entity(hass, custom, custom_storage, "sensor", "local-lvm_disk_used_perc", disabled=True)
    # A container whose only reporting entity is the custom one: it stays, under the node that stays
    _device(hass, builtin, "container_101", "hermesagent", via=node)
    custom_ct = _device(hass, custom, "LXC_101", "hermesagent", via=custom_node)
    _entity(hass, custom, custom_ct, "sensor", "101_status")

    inv = async_inventory(hass).as_dict()
    assert [n["key"] for n in inv["node"]] == ["node/pve1"]
    assert [v["key"] for v in inv["vm"]] == ["100"] and inv["vm"][0]["node"] == node.id
    assert [c["key"] for c in inv["container"]] == ["101"] and inv["container"][0]["node"] == node.id
    assert [s["key"] for s in inv["storage"]] == ["local-lvm"]
    assert set(inv["vm"][0]["entities"]) == {"cpu", "memory"}
    # The copy that stays knows every entry that reported it
    assert inv["node"][0]["entry_ids"] == [builtin.entry_id, custom.entry_id]
    assert inv["container"][0]["entry_ids"] == [builtin.entry_id, custom.entry_id]


async def test_inventory_keeps_the_same_object_of_two_hosts_apart(hass: HomeAssistant):
    """The same node name, vmid or storage name on two Proxmox hosts are two objects."""
    first = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    first.add_to_hass(hass)
    second = MockConfigEntry(domain=PROXMOX, title="192.168.1.11", state=ConfigEntryState.LOADED)
    second.add_to_hass(hass)
    node_a = _device(hass, first, "node_node/pve1", "pve1", url="https://192.168.1.10:8006/")
    node_b = _device(hass, second, "node_node/pve1", "pve1", url="https://192.168.1.11:8006/")
    _entity(hass, first, node_a, "sensor", "node/pve1_node_cpu")
    _entity(hass, second, node_b, "sensor", "node/pve1_node_cpu")
    # An item without a URL cannot be told from another entry's: it is kept
    _device(hass, second, "vm_101", "win11", via=node_b, url=None)

    inv = async_inventory(hass).as_dict()
    assert len(inv["node"]) == 2
    assert [v["key"] for v in inv["vm"]] == ["101"]


async def test_inventory_splits_a_cluster_storage_per_node(hass: HomeAssistant):
    """A storage defined at cluster level is one device holding the entities of every node: one item per node (#63)."""
    entry = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    node1 = _device(hass, entry, "node_node/node1", "node1")
    node2 = _device(hass, entry, "node_node/node2", "node2")
    storage = _device(hass, entry, "storage_disk1", "Storage (disk1)", via=node1)
    dr.async_get(hass).async_update_device(
        storage.id, configuration_url="https://192.168.1.10:8006/#v1:0:=storage/node1/disk1"
    )
    for node in ("node1", "node2"):
        _entity(hass, entry, storage, "sensor", f"{node}_disk1_storage_used_percentage")
        _entity(hass, entry, storage, "binary_sensor", f"{node}_disk1_storage_active")
    _entity(hass, entry, storage, "sensor", "node2_disk1_storage_total", disabled=True)
    # A storage of one node only keeps its device's place
    local = _device(hass, entry, "storage_local", "Storage (local)", via=node1)
    _entity(hass, entry, local, "sensor", "node1_local_storage_used_percentage")

    inv = async_inventory(hass).as_dict()
    disk1 = [s for s in inv["storage"] if s["key"] == "disk1"]
    assert [s["node"] for s in disk1] == [node1.id, node2.id]
    first, second = disk1
    assert first["entities"]["used_pct"] != second["entities"]["used_pct"]
    assert set(first["entities"]) == set(second["entities"]) == {"used_pct", "active"}
    assert first["disabled"] == [] and second["disabled"] == ["total"]
    assert first["url"].endswith("=storage/node1/disk1") and second["url"].endswith("=storage/node2/disk1")
    assert first["id"] == second["id"] == storage.id
    [loc] = [s for s in inv["storage"] if s["key"] == "local"]
    assert loc["node"] == node1.id and list(loc["entities"]) == ["used_pct"]


def test_storage_node_of():
    assert discovery.storage_node_of("e", "disk1", "e_node2_disk1_storage_used_percentage") == "node2"
    assert discovery.storage_node_of("e", "local-lvm", "e_pve1_local-lvm_storage_active") == "pve1"
    assert discovery.storage_node_of("e", "disk1", "e_storage_used_percentage") is None
    assert discovery.storage_node_of("e", "disk1", "e_disk1_storage_used_percentage") is None
    # A storage named like a description key, with or without a node
    assert discovery.storage_node_of("e", "storage", "e_pve1_storage_storage_active") == "pve1"
    assert discovery.storage_node_of("e", "storage", "e_storage_storage_active") is None
    # Not a storage description
    assert discovery.storage_node_of("e", "disk1", "e_node2_disk1_something") is None


async def test_split_storage_keeps_the_rest_of_the_link(hass: HomeAssistant):
    """The node of a Proxmox link is swapped wherever the storage sits in it, and a link without it is kept (#63)."""
    entry = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    _device(hass, entry, "node_node/node1", "node1")
    _device(hass, entry, "node_node/node2", "node2")
    for key, url in (
        ("disk1", "https://192.168.1.10:8006/#v1:0:=storage/node1/disk1:4"),
        ("disk2", "https://192.168.1.10:8006/"),
    ):
        storage = _device(hass, entry, f"storage_{key}", f"Storage ({key})", url=url)
        for node in ("node1", "node2"):
            _entity(hass, entry, storage, "sensor", f"{node}_{key}_storage_used_percentage")
    inv = async_inventory(hass).as_dict()
    urls = {(s["key"], s["url"]) for s in inv["storage"]}
    assert ("disk1", "https://192.168.1.10:8006/#v1:0:=storage/node1/disk1:4") in urls
    assert ("disk1", "https://192.168.1.10:8006/#v1:0:=storage/node2/disk1:4") in urls
    assert [u for k, u in urls if k == "disk2"] == ["https://192.168.1.10:8006/"]


async def test_split_storage_with_the_custom_integration_and_hidden_nodes(hass: HomeAssistant):
    """Each copy of a cluster storage merges with the custom integration's copy of the same node, and hiding a node
    takes only its own copy (#63)."""
    builtin = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    builtin.add_to_hass(hass)
    custom = MockConfigEntry(domain=PROXMOX_CUSTOM, title="192.168.1.10 (8006)", state=ConfigEntryState.LOADED)
    custom.add_to_hass(hass)
    node1 = _device(hass, builtin, "node_node/node1", "node1")
    node2 = _device(hass, builtin, "node_node/node2", "node2")
    storage = _device(hass, builtin, "storage_disk1", "Storage (disk1)", via=node1)
    for node in ("node1", "node2"):
        _entity(hass, builtin, storage, "sensor", f"{node}_disk1_storage_used_percentage")
    for node in ("node1", "node2"):
        custom_node = _device(hass, custom, f"NODE_{node}", f"Node {node}")
        custom_storage = _device(hass, custom, f"STORAGE_{node}/disk1", f"Storage {node}/disk1", via=custom_node)
        _entity(hass, custom, custom_storage, "sensor", "disk1_disk_used_perc", disabled=True)

    inv = async_inventory(hass).as_dict()
    disk1 = [s for s in inv["storage"] if s["key"].endswith("disk1")]
    assert sorted(s["node"] for s in disk1) == sorted([node1.id, node2.id])
    assert all(s["entry_ids"] == [builtin.entry_id, custom.entry_id] for s in disk1)
    assert disk1[0]["entry_ids"] is not disk1[1]["entry_ids"]

    shown = panel.visible_inventory(inv, ["node2"])
    assert [s["node"] for s in shown["storage"]] == [node1.id]


async def test_inventory_cached_until_something_changes(hass: HomeAssistant):
    """The panel's and cards' commands reuse the last scan until a registry or a Proxmox entry changes."""
    panel.async_register_commands(hass)
    entry = MockConfigEntry(domain=PROXMOX, title="192.168.1.10", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    node = _device(hass, entry, "node_node/pve1", "pve1")
    await hass.async_block_till_done()
    with patch.object(panel, "async_inventory", wraps=discovery.async_inventory) as scan:
        assert panel.cached_inventory(hass)["node"][0]["name"] == "pve1"
        panel.cached_inventory(hass)
        assert scan.call_count == 1
        # Renamed in the device registry: scanned again
        dr.async_get(hass).async_update_device(node.id, name_by_user="pve-main")
        await hass.async_block_till_done()
        assert panel.cached_inventory(hass)["node"][0]["name"] == "pve-main"
        assert scan.call_count == 2
        # The entry's state changes: scanned again
        entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
        assert panel.cached_inventory(hass)["entries"][0]["loaded"] is False
        assert scan.call_count == 3
