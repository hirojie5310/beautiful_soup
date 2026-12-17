# tests/test_web_wasm_bootstrap_python.py
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from combat.runtime_state import RuntimeStateInvariantError


@pytest.mark.parametrize("count", [2, 6])
def test_altar_cave_b3_goblin_groups_only_after_ambush(monkeypatch, count):
    from web_wasm import bootstrap_runtime as runtime

    monkeypatch.setattr(runtime, "state", runtime.init_runtime_state())
    monkeypatch.setattr(runtime, "engine", None)

    def roll(low, high):
        assert (low, high) == (2, 6)
        return count

    monkeypatch.setattr(runtime, "randint", roll)

    def encounter(flags, forced=()):
        save = dict(runtime.state.save, event_flag=flags)
        payload = runtime.boot_engine_for_location_with_save_json(
            "Altar Cave", "Altar Cave B3", json.dumps(save), 7, json.dumps(forced)
        )
        return [e["name"] for e in json.loads(payload)["session_status"]["enemies"]]

    cleared = {"altar_cave_b3_goblin_ambush_cleared": True}
    group = [f"Goblin {letter}" for letter in "ABCDEF"]
    assert encounter({}) == ["Goblin"]
    assert encounter({}, ["Goblin"] * 4) == group[:4]
    assert encounter(cleared) == group[:count]
    assert encounter(cleared, ["Goblin"] * 4) == group[:4]
    assert encounter({}) == ["Goblin"]


def test_bootstrap_python_file_is_syntax_valid() -> None:
    source = Path("web_wasm/bootstrap_runtime.py").read_text(encoding="utf-8")
    compile(source, "<web_wasm_bootstrap>", "exec")


def test_main_js_loads_external_bootstrap_python_file() -> None:
    source = Path("web_wasm/pyodide_runtime.js").read_text(encoding="utf-8")
    assert 'loadPackage("jsonschema")' in source
    assert "fetch(`./bootstrap_runtime.py?v=${RUNTIME_DATA_VERSION}`" in source
    assert "runPythonAsync(bootstrapPython)" in source


def test_bootstrap_migrate_save_upgrades_v1_legacy_save_to_v2() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    migrated = module.migrate_save(
        {
            "schema_version": 1,
            "party": [
                {
                    "name": "Refia",
                    "job": "Dragoon",
                    "mp": {"L1MP": 3, "L8MP": 1},
                }
            ],
            "inventory": {},
            "gil": 0,
            "CP": 0,
        }
    )

    assert migrated["schema_version"] == 2
    assert migrated["party"][0]["name"] == "Refia"
    assert migrated["party"][0]["current_job"] == "Dragoon"
    assert migrated["party"][0]["mp_levels"]["1"]["current"] == 3
    assert migrated["party"][0]["mp_levels"]["8"]["current"] == 1


def test_boot_engine_explicit_empty_inventory_and_item_stock_override_base() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    original_save = module._merge_save_data(None, module.state.save)
    original_boot = module.boot_engine_for_location

    def _fake_boot_engine_for_location(location_group, location, seed=7):
        return {
            "location_group": location_group,
            "location": location,
            "seed": seed,
        }

    module.boot_engine_for_location = _fake_boot_engine_for_location

    try:
        module.boot_engine_for_location_with_save_json(
            module.default_group,
            module.default_location,
            '{"schema_version":2,"inventory":{},"item_stock":{},"party":[]}',
            7,
        )
        assert module.state.save["inventory"] == {}
        assert module.state.save["item_stock"] == {}
    finally:
        module.state.save = original_save
        module.boot_engine_for_location = original_boot


def test_boot_engine_explicit_empty_magic_slots_override_base_party_magic() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    original_save = module._merge_save_data(None, module.state.save)
    original_boot = module.boot_engine_for_location

    def _fake_boot_engine_for_location(location_group, location, seed=7):
        return {
            "location_group": location_group,
            "location": location,
            "seed": seed,
        }

    module.boot_engine_for_location = _fake_boot_engine_for_location

    try:
        module.boot_engine_for_location_with_save_json(
            module.default_group,
            module.default_location,
            '{"schema_version":2,"party":[{"Magic":{"LV1":[null,null,null],"LV2":[null,null,null],"LV3":[null,null,null],"LV4":[null,null,null],"LV5":[null,null,null],"LV6":[null,null,null],"LV7":[null,null,null],"LV8":[null,null,null]}}]}',
            7,
        )
        assert module.state.save["party"][0]["Magic"] == {
            "LV1": [None, None, None],
            "LV2": [None, None, None],
            "LV3": [None, None, None],
            "LV4": [None, None, None],
            "LV5": [None, None, None],
            "LV6": [None, None, None],
            "LV7": [None, None, None],
            "LV8": [None, None, None],
        }
    finally:
        module.state.save = original_save
        module.boot_engine_for_location = original_boot


def test_boot_engine_with_save_json_rejects_invalid_runtime_state() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    original_save = module._merge_save_data(None, module.state.save)
    original_boot = module.boot_engine_for_location

    def _fake_boot_engine_for_location(location_group, location, seed=7):
        return {
            "location_group": location_group,
            "location": location,
            "seed": seed,
        }

    module.boot_engine_for_location = _fake_boot_engine_for_location

    try:
        with pytest.raises(RuntimeStateInvariantError, match="save.gil"):
            module.boot_engine_for_location_with_save_json(
                module.default_group,
                module.default_location,
                '{"schema_version":2,"gil":-1,"inventory":{},"party":[]}',
                7,
            )
        assert module.state.save == original_save
    finally:
        module.state.save = original_save
        module.boot_engine_for_location = original_boot


def test_boot_engine_for_location_uses_forced_enemy_names_when_provided() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    payload = module.boot_engine_for_location(
        module.default_group,
        module.default_location,
        7,
        '["Land Turtle"]',
    )

    parsed = module.json.loads(payload)
    enemies = parsed.get("session_status", {}).get("enemies", [])
    assert [enemy.get("name") for enemy in enemies] == ["Land Turtle"]


def test_recover_party_for_save_json_restores_hp_and_mp_without_changing_boot() -> None:
    path = Path("web_wasm/bootstrap_runtime.py")
    spec = importlib.util.spec_from_file_location("bootstrap_runtime_for_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    original_save = module._merge_save_data(None, module.state.save)
    original_engine = module.engine
    damaged_save = module._merge_save_data(None, original_save)
    damaged_save["party"][0]["hp"] = 1
    damaged_save["party"][0]["mp"] = {f"L{level}MP": 0 for level in range(1, 9)}

    try:
        boot_payload = module.json.loads(
            module.boot_engine_for_location_with_save_json(
                module.default_group,
                module.default_location,
                module.json.dumps(damaged_save, ensure_ascii=False),
                7,
            )
        )
        boot_member = boot_payload["session_status"]["party"][0]
        assert boot_member["hp"] == 1
        assert boot_member["mp_levels"]["1"]["current"] == 0

        recover_payload = module.json.loads(
            module.recover_party_for_save_json(
                module.default_group,
                module.default_location,
                module.json.dumps(damaged_save, ensure_ascii=False),
                7,
            )
        )
        recovered_member = recover_payload["session_status"]["party"][0]
        assert recovered_member["hp"] == recovered_member["max_hp"]
        assert (
            recovered_member["mp_levels"]["1"]["current"]
            == recovered_member["mp_levels"]["1"]["max"]
        )
    finally:
        module.state.save = original_save
        module.engine = original_engine
