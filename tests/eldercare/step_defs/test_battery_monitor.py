"""pytest-bdd step definitions for features/battery_monitor.feature.

Each @scenario decorator binds one test function to one Gherkin scenario.
Steps are async functions; pytest-asyncio (asyncio_mode="auto") handles them
without any additional markers.

Key behaviours under test (Blueprint 1.3):
  - Trigger: sensor.thailand_bateria drops below low_threshold (20%)
  - Actions: notify caregiver; if also below critical_threshold (5%),
             pulse light.recordatorio yellow 4× and send urgent notify
  - Throttle: once-per-day via this.attributes.last_triggered
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_bdd import given, parsers, scenario, then, when

from tests.common import async_mock_service
from tests.eldercare.conftest import (
    BATTERY_SENSOR,
    CAREGIVER_NOTIFY,
    WARNING_LIGHT,
    patch_eldercare_blueprint,
)

# ---------------------------------------------------------------------------
# Scenario bindings
# ---------------------------------------------------------------------------


@scenario(
    "../features/battery_monitor.feature",
    "Low battery triggers a caregiver notification",
)
def test_low_battery_notification() -> None:
    pass


@scenario(
    "../features/battery_monitor.feature",
    "Critical battery triggers notification and yellow light pulse",
)
def test_critical_battery_full_sequence() -> None:
    pass


@scenario(
    "../features/battery_monitor.feature",
    "Battery at exactly the low threshold boundary does not trigger",
)
def test_boundary_does_not_trigger() -> None:
    pass


@scenario(
    "../features/battery_monitor.feature",
    "Critical battery with no warning light configured sends notification only",
)
def test_critical_no_light_config() -> None:
    pass


@scenario(
    "../features/battery_monitor.feature",
    "Automation fires at most once per day",
)
def test_once_per_day_throttle() -> None:
    pass


@scenario(
    "../features/battery_monitor.feature",
    "Automation fires again after the daily throttle resets",
)
def test_throttle_resets_next_day() -> None:
    pass


# ---------------------------------------------------------------------------
# Background steps
# ---------------------------------------------------------------------------


@given("the battery monitor automation is loaded")
async def load_battery_automation(battery_monitor_automation: None) -> None:
    """The fixture handles async_setup_component — nothing extra needed here."""


@given(parsers.parse("the battery sensor is at {level:d} percent"))
async def battery_at_level(hass: HomeAssistant, level: int) -> None:
    hass.states.async_set(
        BATTERY_SENSOR,
        str(float(level)),
        {"device_class": "battery", "unit_of_measurement": "%"},
    )
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Scenario-specific Given steps
# ---------------------------------------------------------------------------


@given("the battery monitor automation is loaded without a warning light")
async def load_battery_automation_no_light(
    hass: HomeAssistant,
    notify_calls: list[ServiceCall],
    light_turn_on_calls: list[ServiceCall],
    light_turn_off_calls: list[ServiceCall],
) -> None:
    """Load blueprint 1.3 with warning_light left as empty string."""
    hass.states.async_set(
        BATTERY_SENSOR,
        "50",
        {"device_class": "battery", "unit_of_measurement": "%"},
    )

    with patch_eldercare_blueprint("1_3_battery_monitor.yaml"):
        from homeassistant.setup import async_setup_component

        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "1_3_battery_monitor.yaml",
                        "input": {
                            "battery_sensor": BATTERY_SENSOR,
                            "warning_light": "",
                            "low_threshold": 20,
                            "critical_threshold": 5,
                            "caregiver_notify": CAREGIVER_NOTIFY,
                            "sensor_friendly_name": "sensor de vibración",
                            "elder_name": "mamá",
                        },
                    }
                }
            },
        )
    await hass.async_block_till_done()


@given("the automation has already fired today")
async def automation_fired_today(hass: HomeAssistant) -> None:
    """Simulate that the automation's last_triggered is within today's date.

    We patch the automation entity's last_triggered attribute so the
    once-per-day template condition evaluates to False.
    """
    today_noon = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    with patch(
        "homeassistant.components.automation.AutomationEntity.action_script",
        new_callable=MagicMock,
    ):
        # Force-set last_triggered on all automation entities to today
        for entity in hass.states.async_all("automation"):
            hass.states.async_set(
                entity.entity_id,
                entity.state,
                {**entity.attributes, "last_triggered": today_noon.isoformat()},
            )
    await hass.async_block_till_done()


@given("the automation last triggered yesterday")
async def automation_fired_yesterday(hass: HomeAssistant) -> None:
    """Ensure last_triggered is yesterday so the once-per-day throttle passes."""
    yesterday_noon = dt_util.now().replace(
        hour=12, minute=0, second=0, microsecond=0
    ) - timedelta(days=1)
    for entity in hass.states.async_all("automation"):
        hass.states.async_set(
            entity.entity_id,
            entity.state,
            {**entity.attributes, "last_triggered": yesterday_noon.isoformat()},
        )
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when(parsers.parse("the battery sensor drops to {level:d} percent"))
async def battery_drops_to(hass: HomeAssistant, level: int) -> None:
    hass.states.async_set(
        BATTERY_SENSOR,
        str(float(level)),
        {"device_class": "battery", "unit_of_measurement": "%"},
    )
    await hass.async_block_till_done()


@when(parsers.parse("the battery sensor is at exactly {level:d} percent"))
async def battery_at_exact_level(hass: HomeAssistant, level: int) -> None:
    hass.states.async_set(
        BATTERY_SENSOR,
        str(float(level)),
        {"device_class": "battery", "unit_of_measurement": "%"},
    )
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("a low battery notification is sent to the caregiver")
async def low_battery_notified(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) >= 1, "Expected at least one low-battery notification"


@then("an urgent critical battery notification is sent to the caregiver")
async def critical_battery_notified(notify_calls: list[ServiceCall]) -> None:
    urgent = [c for c in notify_calls if "CRÍTICA" in c.data.get("title", "")]
    assert len(urgent) >= 1, (
        f"Expected an urgent CRÍTICA notification. Got: {[c.data.get('title') for c in notify_calls]}"
    )


@then("no critical notification is sent")
async def no_critical_notification(notify_calls: list[ServiceCall]) -> None:
    urgent = [c for c in notify_calls if "CRÍTICA" in c.data.get("title", "")]
    assert len(urgent) == 0, f"Expected no critical notification but got: {urgent}"


@then(parsers.parse('the notification title contains "{text}"'))
async def notification_title_contains(
    notify_calls: list[ServiceCall], text: str
) -> None:
    titles = [c.data.get("title", "") for c in notify_calls]
    assert any(text in t for t in titles), (
        f"Expected a notification title containing '{text}'. Got titles: {titles}"
    )


@then("the warning light pulses yellow 4 times")
async def warning_light_pulses_yellow(
    light_turn_on_calls: list[ServiceCall],
) -> None:
    yellow_calls = [
        c
        for c in light_turn_on_calls
        if c.data.get("hs_color") and c.data["hs_color"][0] == 55
    ]
    assert len(yellow_calls) == 4, (
        f"Expected 4 yellow light.turn_on calls (hs_color[0]=55) but got {len(yellow_calls)}"
    )
