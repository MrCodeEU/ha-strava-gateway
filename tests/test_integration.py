"""Setup, sensors, a new sport appearing, and a revoked token."""

from http import HTTPStatus

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.strava_gateway.const import DOMAIN

URL = "https://gw.example.org"
API = f"{URL}/api/v3"


def activity(number, sport, name):
    return {
        "id": number,
        "name": name,
        "sport_type": sport,
        "start_date": "2026-12-27T09:41:00Z",
        "start_date_local": "2026-12-27T10:41:00Z",
        "distance": 10030.0,
        "moving_time": 4005,
        "total_elevation_gain": 34.0,
        "average_speed": 2.5,
    }


def serve(mock, activities, athlete=True):
    mock.clear_requests()
    mock.get(f"{API}/athlete/activities", json=activities)
    detail = activities[0] | {"average_heartrate": 150.4, "description": "felt good"}
    mock.get(f"{API}/activities/{activities[0]['id']}", json=detail)
    if athlete:
        mock.get(f"{API}/athlete", json={"id": 5})
        totals = {"count": 3, "distance": 30000.0, "moving_time": 9000, "elevation_gain": 90.0}
        mock.get(f"{API}/athletes/5/stats", json={"ytd_run_totals": totals})
    else:
        mock.get(f"{API}/athlete", status=HTTPStatus.NOT_FOUND)


async def add(hass: HomeAssistant, url=URL):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"url": url, "token": "secret"})


async def test_setup_and_sensors(hass: HomeAssistant, aioclient_mock) -> None:
    serve(aioclient_mock, [activity(1, "Run", "Morning run")])
    result = await add(hass, URL + "/")
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"url": URL, "token": "secret"}
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "Bearer secret"

    state = hass.states.get("sensor.strava_latest_activity")
    assert state.state == "Morning run"
    assert state.attributes["description"] == "felt good"
    assert state.attributes["url"] == "https://www.strava.com/activities/1"
    assert hass.states.get("sensor.strava_latest_activity_distance").state == "10.03"
    assert hass.states.get("sensor.strava_latest_activity_average_heart_rate").state == "150.4"
    assert hass.states.get("sensor.strava_latest_activity_average_power").state == "unknown"
    assert hass.states.get("sensor.strava_latest_run").state == "Morning run"
    assert hass.states.get("sensor.strava_this_year_run_distance").state == "30.0"
    assert hass.states.get("sensor.strava_all_time_ride_count").state == "unknown"

    # A sport that shows up later gets its sensor then.
    serve(aioclient_mock, [activity(2, "Ride", "Evening ride"), activity(1, "Run", "Morning run")])
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.strava_latest_ride").state == "Evening ride"
    assert hass.states.get("sensor.strava_latest_run").state == "Morning run"


async def test_before_the_athlete_is_known(hass: HomeAssistant, aioclient_mock) -> None:
    serve(aioclient_mock, [activity(1, "Run", "Morning run")], athlete=False)
    assert (await add(hass))["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("sensor.strava_latest_activity").state == "Morning run"
    assert hass.states.get("sensor.strava_this_year_run_distance").state == "unknown"


async def test_errors(hass: HomeAssistant, aioclient_mock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    flow = result["flow_id"]

    async def enter(url):
        return await hass.config_entries.flow.async_configure(flow, {"url": url, "token": "secret"})

    for status, error in ((401, "invalid_auth"), (302, "cannot_connect"), (500, "cannot_connect")):
        aioclient_mock.clear_requests()
        aioclient_mock.get(f"{API}/athlete/activities", status=status)
        assert (await enter(URL))["errors"] == {"base": error}
    assert (await enter("gw.example.org"))["errors"] == {"url": "invalid_url"}


async def test_revoked_token_asks_for_a_new_one(hass: HomeAssistant, aioclient_mock) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"url": URL, "token": "old"}, unique_id=URL)
    entry.add_to_hass(hass)
    aioclient_mock.get(f"{API}/athlete/activities", status=401)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == "reauth"

    serve(aioclient_mock, [activity(1, "Run", "Morning run")])
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"token": "new"})
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"
    assert entry.data["token"] == "new"
