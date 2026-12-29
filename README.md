# Strava Gateway for Home Assistant

<img src="https://raw.githubusercontent.com/MrCodeEU/ha-strava-gateway/main/custom_components/strava_gateway/brand/icon.png" alt="" width="96">

Your Strava activities and totals as sensors, without a Strava API
subscription. The data comes from your own
[strava-gateway](https://github.com/MrCodeEU/glucava/blob/main/docs/GATEWAY.md),
which signs in to Strava's website for you.

Not affiliated with Strava or Home Assistant.

<!-- ha-marketplace:exclude-start -->
## Install

Needs Home Assistant 2026.11 or newer.

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=MrCodeEU&repository=ha-strava-gateway&category=integration)

Or go to **Settings → Marketplace → Add from link** and enter
`MrCodeEU/ha-strava-gateway`. Restart Home Assistant after installing.

[![Open your Home Assistant instance and start setting up the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=strava_gateway)
<!-- ha-marketplace:exclude-end -->

## Set up

1. On the gateway's **Tokens** page, create a token. Leave write access off.
2. In Home Assistant, add the **Strava Gateway** integration.
3. Enter the gateway's address, such as `https://strava.example.org`, and the token.

If a login page (Authelia, Authentik, basic auth) sits in front of the gateway,
let `/api/v3/*` pass without it. The token still protects the API. Use `https`
for anything that leaves your own network.

## Sensors

| Sensors | Notes |
|---|---|
| Latest activity | Name, with sport, date, link and description as attributes |
| Latest activity start, distance, moving time, elevation gain, average speed, heart rate, power, kudos | Values the activity does not have stay unknown |
| Latest *sport* | One per sport type among your newest 200 activities |
| Count and distance for ride, run and swim: last 4 weeks, this year, all time | Moving time and elevation gain exist too, disabled by default |

Home Assistant asks the gateway every 10 minutes. How new the data is depends on
the gateway's own sync, 30 minutes by default. Averages and maxima come from the
activity's recorded streams and can differ slightly from Strava's. Totals stay
unknown until the gateway has read its first activity.
