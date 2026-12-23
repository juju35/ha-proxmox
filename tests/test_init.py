"""Setup, the sidebar panel and the WebSocket commands."""

from homeassistant.auth.permissions import PolicyPermissions
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.proxmox_panel.const import (
    BADGE_URL,
    CARDS_URL,
    COMMON_URL,
    DEFAULTS,
    DOMAIN,
    PANEL_ICON,
    PANEL_PATH,
    VERSION,
)
from custom_components.proxmox_panel.panel import readable_inventory


async def _setup(hass: HomeAssistant, options=None) -> MockConfigEntry:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "lovelace", {})
    entry = MockConfigEntry(domain=DOMAIN, title="Proxmox Panel", data={}, options=options or dict(DEFAULTS))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_config_flow_single_entry(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == "create_entry"
    assert result["options"] == DEFAULTS
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "abort"
    assert result["reason"] == "single_instance_allowed"


async def test_panel_and_icons(hass: HomeAssistant, stub_frontend):
    entry = await _setup(hass)
    panel = hass.data["frontend_panels"][PANEL_PATH]
    assert panel.sidebar_icon == PANEL_ICON == "proxmox_panel:logo"
    assert panel.require_admin is True
    assert any("proxmox-icons.js" in call.args[1] for call in stub_frontend.call_args_list)
    # The sidebar count, loaded on every page, versioned
    assert any(call.args[1] == f"{BADGE_URL}?v={VERSION}" for call in stub_frontend.call_args_list)
    await hass.config_entries.async_unload(entry.entry_id)
    assert PANEL_PATH not in hass.data["frontend_panels"]


async def test_inventory_command(hass: HomeAssistant, hass_ws_client):
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/inventory"})
    res = await client.receive_json()
    assert res["success"]
    assert res["result"]["configured"] is False
    assert res["result"]["settings"] == DEFAULTS


async def test_administrators_only(hass: HomeAssistant, hass_ws_client, hass_admin_user):
    # An option of 0.1.0 opened the panel to everyone: it is no longer read
    await _setup(hass, options={**DEFAULTS, "admin_only": False})
    assert hass.data["frontend_panels"][PANEL_PATH].require_admin is True
    hass_admin_user.groups = []  # no longer an administrator
    client = await hass_ws_client(hass)
    for command in ("inventory", "settings", "update_settings"):
        await client.send_json_auto_id({"type": f"{DOMAIN}/{command}"})
        res = await client.receive_json()
        assert not res["success"] and res["error"]["code"] == "unauthorized", command


async def test_update_settings(hass: HomeAssistant, hass_ws_client):
    entry = await _setup(hass, options={**DEFAULTS, "admin_only": False})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "show_stopped": False})
    res = await client.receive_json()
    assert res["success"] and res["result"]["ok"]
    await hass.async_block_till_done()
    assert dict(entry.options) == {**DEFAULTS, "show_stopped": False}
    assert hass.data["frontend_panels"][PANEL_PATH].require_admin is True

    await client.send_json_auto_id({"type": f"{DOMAIN}/settings"})
    res = await client.receive_json()
    assert res["result"]["settings"] == {**DEFAULTS, "show_stopped": False}

    for bad in ({"admin_only": False}, {"unknown": True}):
        await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", **bad})
        res = await client.receive_json()
        assert not res["success"], bad


async def test_cards_command_for_every_user(hass: HomeAssistant, hass_ws_client, hass_admin_user):
    await _setup(hass, options={**DEFAULTS, "confirm_actions": False})
    hass_admin_user.groups = []  # not an administrator: the cards still read the inventory
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/cards"})
    res = await client.receive_json()
    assert res["success"]
    assert res["result"]["configured"] is False
    assert res["result"]["confirm_actions"] is False
    assert "settings" not in res["result"]


async def test_cards_resource_and_files(hass: HomeAssistant, hass_client):
    entry = await _setup(hass)
    resources = hass.data["lovelace"].resources
    await resources.async_get_info()
    assert [item["url"] for item in resources.async_items()] == [f"{CARDS_URL}?v={VERSION}"]
    client = await hass_client()
    for url, marker in (
        (CARDS_URL, f'PROXMOX_CARDS_VERSION = "{VERSION}"'),
        (COMMON_URL, "export const proxmoxRing"),
        (BADGE_URL, "proxmoxProblems"),
    ):
        resp = await client.get(url)
        assert resp.status == 200
        assert marker in await resp.text()
    # An older version is replaced, a duplicate removed
    first = resources.async_items()[0]["id"]
    await resources.async_update_item(first, {"res_type": "module", "url": f"{CARDS_URL}?v=0.0.1"})
    await resources.async_create_item({"res_type": "module", "url": f"{CARDS_URL}?v=0.0.2"})
    hass.data["proxmox_panel_cards_loaded"] = False
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert [item["url"] for item in resources.async_items()] == [f"{CARDS_URL}?v={VERSION}"]
    # Removed with the entry
    await hass.config_entries.async_remove(entry.entry_id)
    assert not list(resources.async_items())


def test_visible_inventory_hides_nodes_and_their_children():
    from custom_components.proxmox_panel.panel import node_choices, visible_inventory

    inventory = {
        "configured": True,
        "node": [
            {"id": "n1", "key": "node/production", "name": "production"},
            {"id": "n2", "key": "node/pvebakup", "name": "pvebakup"},  # Proxmox VE: node/<name>
            {"id": "n3", "key": "pvebakup", "name": "pvebakup"},  # the same node seen by Proxmox Extended Sensors
        ],
        "vm": [{"id": "v1", "node": "n1"}, {"id": "v2", "node": "n2"}],
        "container": [{"id": "c1", "node": "n3"}],
        "storage": [{"id": "s1", "node": "n1"}, {"id": "s2", "node": "n2"}],
        "disk": [{"id": "d1", "node": "n3"}],
        "pbs": [{"id": "p1", "node": None}],
    }
    assert visible_inventory(inventory, []) is inventory
    out = visible_inventory(inventory, ["pvebakup"])
    assert [n["id"] for n in out["node"]] == ["n1"]
    assert [i["id"] for i in out["vm"]] == ["v1"]
    assert out["container"] == [] and out["disk"] == []
    assert [i["id"] for i in out["storage"]] == ["s1"]
    assert [i["id"] for i in out["pbs"]] == ["p1"]
    assert len(inventory["node"]) == 3  # the cached inventory is left untouched
    assert node_choices(inventory) == [
        {"key": "production", "name": "production"},
        {"key": "pvebakup", "name": "pvebakup"},
    ]


def test_instance_choices_and_visible_instances():
    from custom_components.proxmox_panel.panel import instance_choices, visible_instances

    inventory = {
        "configured": True,
        "entries": [
            {"entry_id": "e1", "title": "pve", "domain": "proxmoxve"},
            {"entry_id": "e2", "title": "pve", "domain": "proxmox_panel", "source": "sensors"},
            {"entry_id": "e3", "title": "pvebakup", "domain": "proxmoxve"},
        ],
        "node": [
            {"id": "n1", "entry_id": "e1", "key": "node/production", "name": "production"},
            {"id": "n2", "entry_id": "e3", "key": "node/pvebakup", "name": "pvebakup"},
        ],
        "vm": [{"id": "v1", "node": "n1", "entry_id": "e1"}, {"id": "v2", "node": "n2", "entry_id": "e3"}],
        "container": [{"id": "c1", "node": "n2", "entry_id": "e3"}],
        "storage": [{"id": "s1", "node": "n1", "entry_id": "e1"}, {"id": "s2", "node": "n2", "entry_id": "e3"}],
        "disk": [],
        "pbs": [{"id": "p1", "node": None, "entry_id": "e3"}],
    }
    # Same title on two integrations: told apart by the integration
    assert instance_choices(inventory) == [
        {"key": "e1", "name": "pve (proxmoxve)"},
        {"key": "e2", "name": "pve (sensors)"},
        {"key": "e3", "name": "pvebakup"},
    ]
    assert visible_instances(inventory, []) is inventory
    out = visible_instances(inventory, ["e3"])
    assert [n["id"] for n in out["node"]] == ["n1"]
    assert [i["id"] for i in out["vm"]] == ["v1"]
    assert out["container"] == [] and out["storage"] == [out["storage"][0]] and out["disk"] == []
    assert out["pbs"] == []  # a PBS server the hidden instance brings goes with it
    assert len(inventory["node"]) == 2  # the cached inventory is left untouched
    # A node two entries report (merged into one item) stays while one of them is ticked, with its machines
    shared = {
        **inventory,
        "node": [{"id": "n1", "entry_id": "e1", "entry_ids": ["e1", "e3"], "key": "node/pve", "name": "pve"}],
        "vm": [{"id": "v1", "node": "n1", "entry_id": "e3", "entry_ids": ["e3"]}],
        "container": [],
        "storage": [],
        "pbs": [],
    }
    out = visible_instances(shared, ["e1"])
    assert [n["id"] for n in out["node"]] == ["n1"] and [v["id"] for v in out["vm"]] == ["v1"]
    out = visible_instances(shared, ["e1", "e3"])
    assert out["node"] == [] and out["vm"] == []


def _item(item_id, node: str | None = "n1", entities=None, disabled=None):
    return {"id": item_id, "node": node, "entities": entities or {}, "disabled": disabled or []}


def test_filtered_inventory_hides_disabled():
    from custom_components.proxmox_panel.panel import filtered_inventory

    inventory = {
        "configured": True,
        "node": [_item("n1", node=None, disabled=["cpu", "memory_pct"])],
        "vm": [
            _item("v1", entities={"status": "sensor.running"}),
            _item("v2", entities={"status": "sensor.gone"}),  # unavailable: the panel hides it, from the live states
            _item("v3", entities={}, disabled=["status", "cpu"]),
        ],
        "container": [_item("c1", entities={})],  # no entity at all: not disabled
        "storage": [_item("s1", entities={}, disabled=["usage"])],
        "disk": [],
        "pbs": [],
    }
    # Off by default: nothing is left out, Hide unavailable is not applied here
    assert filtered_inventory(inventory, {"hide_unavailable": True, "hide_disabled": False}) is inventory
    out = filtered_inventory(inventory, {"hide_unavailable": False, "hide_disabled": True})
    assert [i["id"] for i in out["vm"]] == ["v1", "v2"]
    assert [i["id"] for i in out["container"]] == ["c1"]
    assert [i["id"] for i in out["storage"]] == []
    assert [n["id"] for n in out["node"]] == ["n1"]  # a node down is what the sidebar count warns about
    assert len(inventory["vm"]) == 3  # the cached inventory is left untouched


def test_filtered_inventory_never_counts_buttons():
    """A button is no reason to keep an item whose values are all disabled (#52)."""
    from custom_components.proxmox_panel.panel import filtered_inventory

    def vm(item_id, entities, disabled):
        return {"kind": "vm", "id": item_id, "node": "n1", "entities": entities, "disabled": disabled}

    inventory = {
        "configured": True,
        "node": [],
        "vm": [
            # Only its actions are enabled: disabled once the buttons are left out
            vm("v1", {"restart": "button.v1_restart"}, ["cpu"]),
            # A healthy machine keeps its buttons: it stays
            vm("v2", {"status": "sensor.v2_status", "restart": "button.v2_restart"}, []),
            # Disabled buttons among disabled values: still disabled
            vm("v3", {"restart": "button.v3_restart"}, ["status", "cpu", "start", "stop"]),
            # Only buttons are disabled, a value is enabled: shown
            vm("v4", {"status": "sensor.v4_status"}, ["start", "stop"]),
        ],
        "container": [],
        "storage": [],
        "disk": [],
        "pbs": [],
    }
    out = filtered_inventory(inventory, {"hide_unavailable": False, "hide_disabled": True})
    assert [i["id"] for i in out["vm"]] == ["v2", "v4"]


async def test_update_hide_unavailable_and_disabled(hass: HomeAssistant, hass_ws_client):
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    assert entry.options["hide_unavailable"] is False and entry.options["hide_disabled"] is False
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "hide_unavailable": True})
    res = await client.receive_json()
    assert res["success"] and res["result"]["settings"]["hide_unavailable"] is True
    await hass.async_block_till_done()
    assert entry.options["hide_unavailable"] is True
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "phone_header": "tall"})
    assert (await client.receive_json())["result"]["settings"]["phone_header"] == "tall"
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "phone_header": "huge"})
    assert not (await client.receive_json())["success"]
    # Not a bool: rejected
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "hide_disabled": "yes"})
    res = await client.receive_json()
    assert not res["success"]


async def test_update_hidden_nodes(hass: HomeAssistant, hass_ws_client):
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "hidden_nodes": ["pvebakup"]})
    res = await client.receive_json()
    assert res["success"] and res["result"]["settings"]["hidden_nodes"] == ["pvebakup"]
    await hass.async_block_till_done()
    assert entry.options["hidden_nodes"] == ["pvebakup"]
    await client.send_json_auto_id({"type": f"{DOMAIN}/inventory"})
    res = await client.receive_json()
    assert res["result"]["all_nodes"] == []
    await client.send_json_auto_id({"type": f"{DOMAIN}/update_settings", "hidden_nodes": "pvebakup"})
    res = await client.receive_json()
    assert not res["success"]


def test_cards_leave_out_what_a_user_may_not_read():
    inventory = {
        "configured": True,
        "node": [{"id": "n", "entities": {"cpu": "sensor.n_cpu", "status": "sensor.n_status"}}],
        "vm": [{"id": "v", "entities": {"cpu": "sensor.v_cpu"}}],
    }
    permissions = PolicyPermissions({"entities": {"entity_ids": {"sensor.n_cpu": True}}}, None)
    seen = readable_inventory(inventory, permissions)
    assert seen["node"] == [{"id": "n", "entities": {"cpu": "sensor.n_cpu"}}]
    assert seen["vm"] == [] and seen["configured"] is True
    assert readable_inventory(inventory, PolicyPermissions({"entities": True}, None)) is inventory
