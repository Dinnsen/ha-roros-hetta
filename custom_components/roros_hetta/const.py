"""Constants for the Røros Hetta (Safera) integration."""

from __future__ import annotations

DOMAIN = "roros_hetta"
MANUFACTURER = "Røros Hetta / Safera"
DEFAULT_NAME = "Røros Hetta"

CONF_PAUSE_MINUTES = "pause_minutes"
DEFAULT_PAUSE_MINUTES = 10

# Used when the configuration could not be read (or reports 0 steps).
FALLBACK_MOTOR_SPEED_COUNT = 4
FALLBACK_LIGHT_STEP_COUNT = 3

# Reconnect back-off (seconds).
RECONNECT_MIN_DELAY = 5
RECONNECT_MAX_DELAY = 300
