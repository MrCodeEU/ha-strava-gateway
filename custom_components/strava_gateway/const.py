"""Constants of the Strava Gateway integration."""

from datetime import timedelta

DOMAIN = "strava_gateway"
# The gateway itself reads Strava every 30 minutes by default.
UPDATE_INTERVAL = timedelta(minutes=10)
# The newest activities are searched for the latest one of each sport.
RECENT_ACTIVITIES = 200
