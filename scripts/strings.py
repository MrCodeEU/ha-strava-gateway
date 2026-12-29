"""Write strings.json and translations/en.json; the names are too many to keep by hand."""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent / "custom_components" / "strava_gateway"

PERIODS = {"recent": "Last 4 weeks", "ytd": "This year", "all": "All time"}
SPORTS = {"ride": "ride", "run": "run", "swim": "swim"}
METRICS = {
    "activities": "count",
    "distance": "distance",
    "moving_time": "moving time",
    "elevation_gain": "elevation gain",
}
LATEST = {
    "start": "start",
    "distance": "distance",
    "moving_time": "moving time",
    "elevation_gain": "elevation gain",
    "average_speed": "average speed",
    "average_heartrate": "average heart rate",
    "max_heartrate": "maximum heart rate",
    "average_power": "average power",
    "kudos": "kudos",
}

sensors = {"latest_activity": "Latest activity", "latest_sport": "Latest {sport}"}
sensors |= {f"latest_{key}": f"Latest activity {name}" for key, name in LATEST.items()}
sensors |= {
    f"{period}_{sport}_{metric}": f"{label} {word} {name}"
    for period, label in PERIODS.items()
    for sport, word in SPORTS.items()
    for metric, name in METRICS.items()
}

token = {"token": "Read token"}
token_help = {"token": "Create it on the gateway's Tokens page. Leave write access off."}
strings = {
    "config": {
        "step": {
            "user": {
                "title": "Connect to strava-gateway",
                "data": {"url": "Address"} | token,
                "data_description": {
                    "url": "The address of the gateway's web page, such as https://strava.example.org."
                }
                | token_help,
            },
            "reauth_confirm": {"title": "New token", "data": token, "data_description": token_help},
        },
        "error": {
            "invalid_url": "Enter an address that starts with http:// or https://.",
            "invalid_auth": "The gateway does not accept this token.",
            "cannot_connect": "No gateway answers at this address. A login page in front of it must let /api/v3/ through.",
        },
        "abort": {"already_configured": "This gateway is already set up.", "reauth_successful": "The new token works."},
    },
}
strings["entity"] = {"sensor": {key: {"name": name} for key, name in sensors.items()}}

text = json.dumps(strings, indent=2) + "\n"
(ROOT / "translations" / "en.json").write_text(text)
(ROOT / "strings.json").write_text(text)
