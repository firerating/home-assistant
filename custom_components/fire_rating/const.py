"""Constants for the Fire Rating integration (docs/home-assistant.md in the Fire Rating repository)."""

from __future__ import annotations

DOMAIN = "fire_rating"

CONF_SERVER = "server"
CONF_REGION = "region"
CONF_COMMUNITY = "community"
CONF_LANGUAGE = "language"

SERVERS = {
    "production": "https://api.firerating.ca",
    "staging": "https://staging-api.firerating.ca",
}
DEFAULT_SERVER = "production"

# Canadian provinces and territories, as the API names them (ISO 3166-2).
REGIONS = {
    "CA-BC": "British Columbia",
    "CA-AB": "Alberta",
    "CA-SK": "Saskatchewan",
    "CA-MB": "Manitoba",
    "CA-ON": "Ontario",
    "CA-QC": "Quebec",
    "CA-NB": "New Brunswick",
    "CA-NS": "Nova Scotia",
    "CA-PE": "Prince Edward Island",
    "CA-NL": "Newfoundland and Labrador",
    "CA-YT": "Yukon",
    "CA-NT": "Northwest Territories",
    "CA-NU": "Nunavut",
}

LANGUAGES = {"auto": "Home Assistant's language", "en": "English", "fr": "Français"}

# While the live connection is up, a quiet check this often; when it's down, this often.
CHECK_CONNECTED = 300
CHECK_DISCONNECTED = 60
# Wait before reconnecting the live connection after it fails (seconds), doubling up to the maximum.
RECONNECT_FIRST = 5
RECONNECT_MAX = 300

# The event fired on Home Assistant's bus when a community's rating changes (device triggers listen to it).
EVENT_RATING_CHANGED = f"{DOMAIN}_rating_changed"

GENERIC_LEVELS = ["low", "moderate", "high", "extreme"]
