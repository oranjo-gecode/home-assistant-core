"""pytest-bdd step definitions for features/morning_routine.feature.

Each @scenario decorator binds one test function to one Gherkin scenario.

Key behaviours under test (Blueprint 2.2):
  - Trigger: time reaches 09:00
  - Condition: switch.interruptor_1 last_changed | as_local < today_at()
  - Actions:
      1. Turn on light.recordatorio (warm white 2500K)
      2. wait_for_trigger on outlet — first window (30 min)
      3. If no activity → first notify ("Revisión matutina")
      4. wait_for_trigger on outlet — second window (30 min)
      5. If still no activity → urgent notify ("ATENCIÓN")
      6. Turn off light
  - mode: single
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
    "../features/morning_routine.feature",
    "Outlet used before check time — condition fails, no trigger",
)
def test_outlet_used_before_check_time() -> None:
    pass


@scenario(
    "../features/morning_routine.feature",
    "Elder activates outlet during the first wait window — no notification",
)
def test_outlet_used_in_first_window() -> None:
    pass


@scenario(
    "../features/morning_routine.feature",
    "No activity after first 30 minutes — first-tier notification fires",
)
def test_first_tier_notification() -> None:
    pass


@scenario(
    "../features/morning_routine.feature",
    "No activity after full 60 minutes — urgent notification fires",
)
def test_urgent_notification() -> None:
    pass


@scenario(
    "../features/morning_routine.feature",
    "Elder activates outlet between first and second wait windows",
)
def test_outlet_used_in_second_window() -> None:
    pass


@scenario(
    "../features/morning_routine.feature",
    "Outlet already used today — condition blocks trigger at check time",
)
def test_outlet_already_used_today() -> None:
    pass


# ---------------------------------------------------------------------------
# Background steps
# ---------------------------------------------------------------------------


@given("the morning routine automation is loaded")
async def load_morning_routine(morning_routine_automation: None) -> None:
    """Fixture handles async_setup_component with backdated outlet last_changed."""


@given("the outlet last changed state before midnight")
async def outlet_last_changed_before_midnight() -> None:
    """The morning_routine_automation fixture already sets this via timestamp=."""


# ---------------------------------------------------------------------------
# Scenario-specific Given steps
# ---------------------------------------------------------------------------


@given("the outlet changed state at 08:30 today")
async def outlet_changed_at_0830(hass: HomeAssistant) -> None:
    """Set outlet last_changed to 08:30 today — condition should block the trigger."""
    today_0830 = dt_util.utcnow().replace(
        hour=8, minute=30, second=0, microsecond=0
    )
    hass.states.async_set(
        OUTLET_ENTITY,
        "on",
        timestamp=today_0830.timestamp(),
    )
    await hass.async_block_till_done()


@given("the outlet changed state at 07:00 today")
async def outlet_changed_at_0700(hass: HomeAssistant) -> None:
    today_0700 = dt_util.utcnow().replace(
        hour=7, minute=0, second=0, microsecond=0
    )
    hass.states.async_set(
        OUTLET_ENTITY,
        "on",
        timestamp=today_0700.timestamp(),
    )
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("the check time of 09:00 arrives")
async def check_time_arrives(hass: HomeAssistant, advance_time) -> None:
    """Advance the mocked clock to 09:00 local time to fire the time trigger."""
    now = dt_util.utcnow()
    target = now.replace(hour=9, minute=0, second=1, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    await advance_time(
        seconds=(target - now).total_seconds()
    )


@when("30 minutes pass with no outlet activity")
async def thirty_minutes_pass(advance_time) -> None:
    await advance_time(minutes=31)


@when("30 more minutes pass with no outlet activity")
async def thirty_more_minutes_pass(advance_time) -> None:
    await advance_time(minutes=31)


@when("the elder activates the outlet within 30 minutes")
async def elder_activates_outlet(hass: HomeAssistant, advance_time) -> None:
    await advance_time(minutes=15)
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


@when("the elder activates the outlet within the second 30 minute window")
async def elder_activates_outlet_second_window(
    hass: HomeAssistant, advance_time
) -> None:
    await advance_time(minutes=15)
    hass.states.async_set(OUTLET_ENTITY, "on")
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("the reminder light turns on with warm white color")
async def light_turns_on_warm_white(
    light_turn_on_calls: list[ServiceCall],
) -> None:
    warm_calls = [
        c
        for c in light_turn_on_calls
        if c.data.get("color_temp_kelvin") == 2500
    ]
    assert len(warm_calls) >= 1, (
        f"Expected light.turn_on with color_temp_kelvin=2500 but got: "
        f"{[c.data for c in light_turn_on_calls]}"
    )


@then("no notification is sent to the caregiver")
async def no_notify_sent(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) == 0, (
        f"Expected 0 notifications but got: {[c.data for c in notify_calls]}"
    )


@then("the reminder light is not turned on")
async def reminder_light_not_on(light_turn_on_calls: list[ServiceCall]) -> None:
    assert len(light_turn_on_calls) == 0, (
        f"Expected light.turn_on to not be called but got {len(light_turn_on_calls)} calls"
    )


@then("the reminder light is turned off")
async def reminder_light_turned_off(
    light_turn_off_calls: list[ServiceCall],
) -> None:
    assert len(light_turn_off_calls) >= 1, (
        "Expected light.turn_off to be called but it was not"
    )


@then("the first caregiver notification is sent")
async def first_notification_sent(notify_calls: list[ServiceCall]) -> None:
    assert len(notify_calls) >= 1, (
        "Expected at least one notification (first tier) but got none"
    )


@then("the urgent caregiver notification is sent")
async def urgent_notification_sent(notify_calls: list[ServiceCall]) -> None:
    urgent = [c for c in notify_calls if "ATENCIÓN" in c.data.get("title", "")]
    assert len(urgent) >= 1, (
        f"Expected an urgent ATENCIÓN notification. Got titles: "
        f"{[c.data.get('title') for c in notify_calls]}"
    )


@then("no urgent notification is sent")
async def no_urgent_notification(notify_calls: list[ServiceCall]) -> None:
    urgent = [c for c in notify_calls if "ATENCIÓN" in c.data.get("title", "")]
    assert len(urgent) == 0, (
        f"Expected no urgent ATENCIÓN notification but got: {urgent}"
    )


@then(
    "the reminder light is turned off after the sequence"
)
async def reminder_light_off_after_sequence(
    light_turn_off_calls: list[ServiceCall],
) -> None:
    assert len(light_turn_off_calls) >= 1, (
        "Expected light.turn_off to be called at end of automation sequence"
    )


@then(parsers.parse('the notification title contains "{text}"'))
async def morning_notification_title_contains(
    notify_calls: list[ServiceCall], text: str
) -> None:
    titles = [c.data.get("title", "") for c in notify_calls]
    assert any(text in t for t in titles), (
        f"Expected notification title containing '{text}'. Got: {titles}"
    )
