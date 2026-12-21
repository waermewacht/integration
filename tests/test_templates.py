"""The template registry: every template once, each finds only its own fixture."""

from __future__ import annotations

import pytest

from custom_components.waermewacht.profiles import RegistryEntry, find
from custom_components.waermewacht.templates import TEMPLATES

from .conftest import load_fixture

# Fixture -> template key; the platform comes from the template.
FIXTURES = {
    "ems_esp_cs6800i.json": "ems_esp",
    "ems_esp_long_names.json": "ems_esp",
    "ems_esp_hm200_hybrid.json": "ems_esp_heatpump",
    "ems_esp_hm200_hybrid_real.json": "ems_esp_heatpump",
    "bosch_homecom_k40.json": "bosch_homecom",
    "luxtronik_lwd70a.json": "luxtronik",
    "stiebel_isg_wpmsystem.json": "stiebel_isg",
    "stiebel_isg_lwz.json": "stiebel_isg",
    "heishamon_wh_mdc07j3e5.json": "heishamon",
    "lambda_eu08l.json": "lambda",
    "lambda_eu13l_real.json": "lambda",
    "idm_navigator20.json": "idm",
    "vicare_vitocal250a.json": "vicare",
    "vicare_vitocal151a_real.json": "vicare",
    "vicare_vitocal333g.json": "vicare",
    "melcloud_ecodan.json": "melcloud",
    "vaillant_mypyllant_arotherm.json": "mypyllant",
    "f1p_ecodan.json": "f1p",
    "vicare_vitocal200a.json": "vicare",
    "waterkotte_ecotouch.json": "waterkotte",
    "esphome_ecodan.json": "esphome_ecodan",
    "buderus_mx300.json": "buderus",
    "buderus_k40_real.json": "buderus",
    "bosch_buderus_heating_k40.json": "bosch_buderus",
    "bosch_buderus_heating_k40_real.json": "bosch_buderus",
    "p1p2mqtt_altherma3.json": "p1p2mqtt",
    "p1p2mqtt_altherma3_real.json": "p1p2mqtt",
    "wolflink_cha07.json": "wolf",
}


def entries(fixture: str, platform: str) -> list[RegistryEntry]:
    return [
        RegistryEntry(e["entity_id"], platform, e["unique_id"], e.get("original_name"))
        for e in load_fixture(fixture)["entities"]
    ]


def test_keys_and_platforms_are_unique() -> None:
    assert all(key == t.key for key, t in TEMPLATES.items())
    # EMS-ESP, the F1p bridge and P1P2MQTT share the platform (all MQTT);
    # their keys keep them apart (test_each_fixture_found_by_its_template_only).
    mqtt = ("f1p", "p1p2mqtt", "ems_esp_heatpump")
    platforms = [t.platform for t in TEMPLATES.values() if t.key not in mqtt]
    assert len(platforms) == len(set(platforms))
    assert {TEMPLATES[k].platform for k in (*mqtt, "ems_esp")} == {"mqtt"}


def test_confirmed_templates() -> None:
    """Confirmed on real installations; all others are beta."""
    confirmed = {k for k, t in TEMPLATES.items() if not t.experimental}
    assert confirmed == {
        "ems_esp",
        "bosch_homecom",
        "p1p2mqtt",
        "lambda",
        "vicare",
        "heishamon",
        "luxtronik",
    }


@pytest.mark.parametrize(("fixture", "key"), FIXTURES.items())
def test_each_fixture_found_by_its_template_only(fixture: str, key: str) -> None:
    for other_key, template in TEMPLATES.items():
        found = find(template, entries(fixture, TEMPLATES[key].platform))
        assert bool(found) == (other_key == key), (fixture, other_key)
