"""pytest-bdd step definitions for features/forgotten_appliance.feature.

Each @scenario decorator binds one test function to one Gherkin scenario.

Key behaviours under test (Blueprint 4.1):
  - Trigger: switch.interruptor_1 ON for `alert_threshold` (2h) — for: dict
  - Actions:
      1. 3× orange flash on light.recordatorio (hs_color [30,100])
      2. First notify ("Electrodoméstico encendido")
      3. wait_for_trigger outlet OFF — timeout = auto_off_wait (2h)
      4. If still ON and allow_auto_off=True → notify + switch.turn_off
      5. If still ON and allow_auto_off=False → urgent notify ("URGENTE")
  - mode: restart — new ON trigger while running cancels the current run
"""
from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_bdd import given, parsers, scenario, then, when

from tests.eldercare.conftest import OUTLET_ENTITY, WARNING_LIGHT

# ---------------------------------------------------------------------------
# Scenario bindings
# ---------------------------------------------------------------------------


@scenario(
    "../features/forgotten_appliance.feature",
    "Appliance turned off before 2-hour threshold — no alert fires",
)
def test_turned_off_before_threshold() -> None:
    pass


@scenario(
    "../features/forgotten_appliance.feature",
    "Appliance left on for 2 hours — orange flash and notification fire",
)
def test_alert_fires_after_two_hours() -> None:
    pass


@scenario(
    "../features/forgotten_appliance.feature",
    "Outlet cycles off and on — mode restart resets the 2-hour timer",
)
def test_mode_restart_resets_timer() -> None:
    pass


@scenario(
    "../features/forgotten_appliance.feature",
    "Auto-off disabled — urgent notification after second threshold, outlet stays on",
)
def test_no_auto_off_urgent_notify() -> None:
    pass


@scenario(
    "../features/forgotten_appliance.feature",
    "Auto-off enabled — outlet is turned off after second threshold",
)
def test_auto_off_turns_off_outlet() -> None:
    pass


@scenario(
    "../features/forgotten_appliance.feature",
    "New outlet cycle after first alert sends exactly one additional notification",
)
def test_second_cycle_sends_one_more_notification() -> None:
    pass


# ---------------------------------------------------------------------------
# Background steps
# ---------------------------------------------------------------------------


@given("the forgotten appliance automation is loaded with auto-off disabled")
async def load_appliance_automation_no_autoff(
    forgotten_appliance_automation: None,
) -> None:
    """Fixture loads blueprint 4.1 with allow_auto_off=False."""


@given("the outlet is off")
async def outlet_is_off(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "off")
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Scenario-specific Given steps
# ---------------------------------------------------------------------------


@given("the forgotten appliance automation is loaded with auto-off enabled")
async def load_appliance_automation_with_autoff(
    forgotten_appliance_auto_off_automation: None,
) -> None:
    """Fixture loads blueprint 4.1 with allow_auto_off=True."""


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@given("the outlet turns on")
async def given_outlet_turns_on(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


@when("the outlet turns on")
async def outlet_turns_on(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


@when("1 hour and 55 minutes pass")
async def one_hour_55_pass(advance_time) -> None:
    await advance_time(hours=1, minutes=55)


@when("1 hour and 30 minutes pass")
async def one_hour_30_pass(advance_time) -> None:
    await advance_time(hours=1, minutes=30)


@when("2 hours pass")
async def two_hours_pass(advance_time) -> None:
    await advance_time(hours=2)


@when("2 more hours pass")
async def two_more_hours_pass(advance_time) -> None:
    await advance_time(hours=2)


@when("2 more hours pass with the outlet still on")
async def two_more_hours_outlet_still_on(advance_time) -> None:
    await advance_time(hours=2)


@when("the outlet turns off")
async def outlet_turns_off(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "off")
    await hass.async_block_till_done()


@when("the outlet turns on again")
async def outlet_turns_on_again(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


@when("the outlet turns off and immediately turns on again")
async def outlet_cycles(hass: HomeAssistant) -> None:
    hass.states.async_set(OUTLET_ENTITY, "off")
    await hass.async_block_till_done()
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("no notification is sent yet")
async def no_notification_yet(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) == 0, (
        f"Expected 0 notifications at this point but got {len(notify_calls)}"
    )


@then("a forgotten appliance notification is sent to the caregiver")
async def forgotten_appliance_notified(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) >= 1, (
        "Expected at least one forgotten-appliance notification but got none"
    )


@then("an urgent notification is sent to the caregiver")
async def urgent_notify_sent(notify_calls: list[ServiceCall]) -> None:
    urgent = [c for c in notify_calls if "URGENTE" in c.data.get("title", "")]
    assert len(urgent) >= 1, (
        f"Expected URGENTE notification. Got titles: "
        f"{[c.data.get('title') for c in notify_calls]}"
    )


@then("the auto-off notification is sent to the caregiver")
async def auto_off_notify_sent(notify_calls: list[ServiceCall]) -> None:
    auto_off = [
        c for c in notify_calls if "Auto-apagado" in c.data.get("title", "")
    ]
    assert len(auto_off) >= 1, (
        f"Expected Auto-apagado notification. Got titles: "
        f"{[c.data.get('title') for c in notify_calls]}"
    )


@then("the warning light flashes orange 3 times")
async def warning_light_flashes_orange(
    light_turn_on_calls: list[ServiceCall],
) -> None:
    orange_calls = [
        c
        for c in light_turn_on_calls
        if c.data.get("hs_color") and c.data["hs_color"][0] == 30
    ]
    assert len(orange_calls) == 3, (
        f"Expected 3 orange light.turn_on calls (hs_color[0]=30) "
        f"but got {len(orange_calls)}"
    )


@then("switch.turn_off is called for the outlet")
async def switch_turn_off_called(switch_turn_off_calls: list[ServiceCall]) -> None:
    assert len(switch_turn_off_calls) >= 1, (
        "Expected switch.turn_off to be called for auto-off but it was not"
    )


@then(parsers.parse('the notification title contains "{text}"'))
async def appliance_notification_title_contains(
    notify_calls: list[ServiceCall], text: str
) -> None:
    titles = [c.data.get("title", "") for c in notify_calls]
    assert any(text in t for t in titles), (
        f"Expected notification title containing '{text}'. Got: {titles}"
    )


@then("exactly 2 notifications have been sent in total")
async def exactly_two_notifications(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) == 2, (
        f"Expected exactly 2 total notifications but got {len(notify_calls)}: "
        f"{[c.data.get('title') for c in notify_calls]}"
    )
