# Fire Rating for Home Assistant

Your community's fire danger rating (Canada) in Home Assistant, the moment the fire department changes it. Free, no account.

## Install
With [HACS](https://hacs.xyz):

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=firerating&repository=home-assistant&category=integration)

or add `https://github.com/firerating/home-assistant` as a custom repository (type Integration), install
**Fire Rating**, restart Home Assistant. Without HACS: copy `custom_components/fire_rating` into your
`config/custom_components/` and restart.

Then Settings, Devices & services, Add integration, **Fire Rating**: choose your province or territory and your
community. Add it again for another community.

## What it adds (per community)
- **Fire rating** sensor: the level's name, with its colour (`color`, `rgb_color`), what is and isn't allowed, the
  department's footer, the note, since when, who issued it and a details link as attributes.
- **Level** sensor (1 is lowest) and **Danger** sensor (low, moderate, high, extreme: the same in every community).
- **Fire season** binary sensor.
- **Dial**, **Scale** and **Card** pictures (Scale and Card are off until you enable them).
- **Device triggers:** fire rating changed, went up, went down; fire season started, ended. Also the event
  `fire_rating_rating_changed`.
- Updates live, within a second or two of the fire department publishing, with a check every 5 minutes as a
  backstop.
- Options: the rating's language (English, French or Home Assistant's own).

## Blueprints
- **Light follows the fire rating**
  [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffirerating%2Fhome-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffire_rating%2Flight_follows_rating.yaml): bulbs take the rating's colour (the department's own, or standard green to
  red), with brightness, quiet hours, an off-season choice and an optional flash when it goes up.
- **Announce fire rating changes**
  [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffirerating%2Fhome-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffire_rating%2Fannounce_rating.yaml): a phone notification and, optionally, a spoken announcement.

Example without a blueprint:

```yaml
trigger:
  - trigger: state
    entity_id: sensor.gabriola_island_fire_rating
action:
  - action: light.turn_on
    target: {entity_id: light.porch}
    data:
      rgb_color: "{{ state_attr('sensor.gabriola_island_fire_rating', 'rgb_color') }}"
```

## Privacy
It reads only the public rating from Fire Rating's API; nothing about you or your home is sent.

## Licence
MIT. Fire Rating: https://firerating.ca. Problems and ideas: [issues](https://github.com/firerating/home-assistant/issues).
