"""Shared step definitions discoverable by all test files in step_defs/.

pytest-bdd only discovers steps from the test module itself and conftest.py
files. Moving shared Given/When/Then steps here makes them available to all
eldercare blueprint test files.
"""
from __future__ import annotations

from homeassistant.core import ServiceCall
from pytest_bdd import then


@then("no notification is sent")
async def no_notification_sent(notify_calls: list[ServiceCall]) -> None:
    """Assert no caregiver notification was dispatched."""
    assert len(notify_calls) == 0, (
        f"Expected 0 notifications but got {len(notify_calls)}: "
        + str([c.data for c in notify_calls])
    )


@then("the warning light is never turned on")
async def warning_light_never_on(light_turn_on_calls: list[ServiceCall]) -> None:
    """Assert light.turn_on was never called."""
    assert len(light_turn_on_calls) == 0, (
        f"Expected light.turn_on to never be called but got {len(light_turn_on_calls)} calls"
    )


@then("switch.turn_off is never called for the outlet")
async def switch_turn_off_never_called(switch_turn_off_calls: list[ServiceCall]) -> None:
    """Assert switch.turn_off was not called (auto-off disabled scenario)."""
    assert len(switch_turn_off_calls) == 0, (
        f"Expected switch.turn_off to never be called but got {len(switch_turn_off_calls)} calls"
    )
