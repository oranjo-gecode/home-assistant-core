"""Shared fixtures and helpers for eldercare blueprint BDD tests.

Patterns follow tests/components/automation/test_blueprint.py — specifically
the patch_blueprint() context manager and async_setup_component loading style.
"""
from __future__ import annotations

# Suppress the PytestWarning raised by pytest-bdd's @scenario decorator when it
# applies @pytest.mark.usefixtures() with no arguments. The warning fires at
# collection time (before ini-based filterwarnings take effect) so we must
# suppress it programmatically here.
import warnings
warnings.filterwarnings(
    "ignore",
    message=r"usefixtures\(\) in .* without arguments has no effect",
    category=UserWarning,
)

import asyncio
import contextlib
import pathlib
from collections.abc import AsyncGenerator, Callable, Coroutine, Iterator
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components import automation
from homeassistant.components.blueprint import models
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util import yaml as yaml_util

from tests.common import async_fire_time_changed, async_mock_service

# ---------------------------------------------------------------------------
# Constants — real entity IDs from Tuya diagnostics
# ---------------------------------------------------------------------------

BATTERY_SENSOR: str = "sensor.thailand_bateria"
WARNING_LIGHT: str = "light.recordatorio"
OUTLET_ENTITY: str = "switch.interruptor_1"

# The blueprints use: service: "{{ notify_svc }}" which resolves at runtime to
# the domain + service parts split by ".". We mock domain="notify", service="mobile_app_cuidador".
CAREGIVER_NOTIFY: str = "notify.mobile_app_cuidador"
_NOTIFY_DOMAIN: str = "notify"
_NOTIFY_SERVICE: str = "mobile_app_cuidador"

ELDERCARE_BLUEPRINT_FOLDER: pathlib.Path = (
    pathlib.Path(__file__).parent.parent.parent / "blueprints" / "eldercare"
)

# ---------------------------------------------------------------------------
# Blueprint loading helper
# ---------------------------------------------------------------------------


@contextlib.contextmanager
def patch_eldercare_blueprint(blueprint_filename: str) -> Iterator[None]:
    """Load an eldercare blueprint from blueprints/eldercare/ during tests.

    Replicates the patch_blueprint() pattern from
    tests/components/automation/test_blueprint.py, redirecting blueprint
    loading to the local blueprints/eldercare/ folder instead of the HA
    config directory.
    """

    data_path = ELDERCARE_BLUEPRINT_FOLDER / blueprint_filename

    @callback
    def mock_load_blueprint(self: Any, path: str) -> models.Blueprint:
        return models.Blueprint(
            yaml_util.load_yaml(data_path),
            expected_domain=self.domain,
            path=path,
            schema=automation.config.AUTOMATION_BLUEPRINT_SCHEMA,
        )

    with patch(
        "homeassistant.components.blueprint.models.DomainBlueprints._load_blueprint",
        mock_load_blueprint,
    ):
        yield


# ---------------------------------------------------------------------------
# Shared service-capture fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def notify_calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Register the caregiver notify service and return a live call log.

    Must be requested before async_setup_component so the service exists in
    the HA registry when the blueprint action fires.
    """
    return async_mock_service(hass, _NOTIFY_DOMAIN, _NOTIFY_SERVICE)


@pytest.fixture
def light_turn_on_calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Capture light.turn_on calls."""
    return async_mock_service(hass, "light", "turn_on")


@pytest.fixture
def light_turn_off_calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Capture light.turn_off calls."""
    return async_mock_service(hass, "light", "turn_off")


@pytest.fixture
def switch_turn_off_calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Capture switch.turn_off calls (for auto-off scenario in blueprint 4.1)."""
    return async_mock_service(hass, "switch", "turn_off")


# ---------------------------------------------------------------------------
# Time-advancement helper
# ---------------------------------------------------------------------------


@pytest.fixture
def advance_time(
    hass: HomeAssistant,
) -> Callable[..., Coroutine[Any, Any, None]]:
    """Return an async callable that advances the mocked HA clock.

    Usage:
        await advance_time(hours=2)
        await advance_time(minutes=30)

    After firing the time-changed event the coroutine:
    1. Calls async_block_till_done() to flush HA event queue.
    2. Iterates asyncio.sleep(0) 15 times to cooperatively advance any
       running script delay: steps inside the blueprint.
    """

    async def _advance(
        hours: float = 0, minutes: float = 0, seconds: float = 0
    ) -> None:
        delta = timedelta(hours=hours, minutes=minutes, seconds=seconds)
        async_fire_time_changed(hass, dt_util.utcnow() + delta)
        await hass.async_block_till_done()
        for _ in range(15):
            await asyncio.sleep(0)

    return _advance


# ---------------------------------------------------------------------------
# Per-blueprint automation setup fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def battery_monitor_automation(
    hass: HomeAssistant,
    notify_calls: list[ServiceCall],
    light_turn_on_calls: list[ServiceCall],
    light_turn_off_calls: list[ServiceCall],
) -> None:
    """Load blueprint 1.3 with default thresholds.

    Battery sensor starts at 50% (safe) so the trigger does not fire on
    setup. Service mocks are injected before setup so they are already
    registered when the automation runs.
    """
    hass.states.async_set(
        BATTERY_SENSOR,
        "50",
        {"device_class": "battery", "unit_of_measurement": "%"},
    )
    hass.states.async_set(WARNING_LIGHT, "off")

    with patch_eldercare_blueprint("1_3_battery_monitor.yaml"):
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "1_3_battery_monitor.yaml",
                        "input": {
                            "battery_sensor": BATTERY_SENSOR,
                            "warning_light": WARNING_LIGHT,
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


@pytest.fixture
async def morning_routine_automation(
    hass: HomeAssistant,
    notify_calls: list[ServiceCall],
    light_turn_on_calls: list[ServiceCall],
    light_turn_off_calls: list[ServiceCall],
) -> None:
    """Load blueprint 2.2 with check time 09:00 and 30-min wait windows.

    The outlet last_changed is backdated to yesterday 21:00 UTC via the
    `timestamp` parameter of async_set. This ensures the blueprint condition
    `states[outlet].last_changed | as_local < today_at()` evaluates to True
    regardless of the local timezone configured in the test HA instance.
    """
    yesterday_evening = (
        dt_util.utcnow().replace(hour=21, minute=0, second=0, microsecond=0)
        - timedelta(days=1)
    )
    hass.states.async_set(
        OUTLET_ENTITY,
        "off",
        timestamp=yesterday_evening.timestamp(),
    )
    hass.states.async_set(WARNING_LIGHT, "off")

    with patch_eldercare_blueprint("2_2_morning_routine_confirmation.yaml"):
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "2_2_morning_routine_confirmation.yaml",
                        "input": {
                            "outlet_entity": OUTLET_ENTITY,
                            "reminder_light": WARNING_LIGHT,
                            "morning_check_time": "09:00:00",
                            "first_wait_minutes": 30,
                            "second_wait_minutes": 30,
                            "caregiver_notify": CAREGIVER_NOTIFY,
                            "elder_name": "mamá",
                            "appliance_name": "la cafetera",
                        },
                    }
                }
            },
        )
    await hass.async_block_till_done()


@pytest.fixture
async def forgotten_appliance_automation(
    hass: HomeAssistant,
    notify_calls: list[ServiceCall],
    light_turn_on_calls: list[ServiceCall],
    light_turn_off_calls: list[ServiceCall],
    switch_turn_off_calls: list[ServiceCall],
) -> None:
    """Load blueprint 4.1 with allow_auto_off=False (safe default)."""
    hass.states.async_set(OUTLET_ENTITY, "off")
    hass.states.async_set(WARNING_LIGHT, "off")

    with patch_eldercare_blueprint("4_1_forgotten_appliance_alert.yaml"):
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "4_1_forgotten_appliance_alert.yaml",
                        "input": {
                            "outlet_entity": OUTLET_ENTITY,
                            "warning_light": WARNING_LIGHT,
                            "alert_threshold": {"hours": 2, "minutes": 0, "seconds": 0},
                            "auto_off_wait": {"hours": 2, "minutes": 0, "seconds": 0},
                            "allow_auto_off": False,
                            "caregiver_notify": CAREGIVER_NOTIFY,
                            "elder_name": "mamá",
                            "appliance_name": "la cafetera",
                        },
                    }
                }
            },
        )
    await hass.async_block_till_done()


@pytest.fixture
async def forgotten_appliance_auto_off_automation(
    hass: HomeAssistant,
    notify_calls: list[ServiceCall],
    light_turn_on_calls: list[ServiceCall],
    light_turn_off_calls: list[ServiceCall],
    switch_turn_off_calls: list[ServiceCall],
) -> None:
    """Load blueprint 4.1 with allow_auto_off=True for consent-based scenarios."""
    hass.states.async_set(OUTLET_ENTITY, "off")
    hass.states.async_set(WARNING_LIGHT, "off")

    with patch_eldercare_blueprint("4_1_forgotten_appliance_alert.yaml"):
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "4_1_forgotten_appliance_alert.yaml",
                        "input": {
                            "outlet_entity": OUTLET_ENTITY,
                            "warning_light": WARNING_LIGHT,
                            "alert_threshold": {"hours": 2, "minutes": 0, "seconds": 0},
                            "auto_off_wait": {"hours": 2, "minutes": 0, "seconds": 0},
                            "allow_auto_off": True,
                            "caregiver_notify": CAREGIVER_NOTIFY,
                            "elder_name": "mamá",
                            "appliance_name": "la cafetera",
                        },
                    }
                }
            },
        )
    await hass.async_block_till_done()
