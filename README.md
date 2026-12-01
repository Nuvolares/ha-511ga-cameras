<p align="center">
  <img src="custom_components/ga511/brand/logo@2x.png" alt="511GA Traffic Cameras" width="375">
</p>

# 511GA Traffic Cameras for Home Assistant

Watch Georgia DOT traffic cameras from [511ga.org](https://511ga.org) right in Home Assistant. Each camera you add becomes a regular `camera.` entity with:

- **Live video (HLS).** 511GA stream links carry a token that expires after about 2 minutes. The integration relays the video through Home Assistant: players get a permanent local address, and the relay renews the 511GA token every 60 seconds in the background, the same way the 511ga.org player does.
- **Still snapshots.** These come from the same image the 511GA map shows, so they also work for image-only cameras.
- **As many cameras as you like.** Each one is its own device, which you can rename or remove on its own.

You don't need an account or an API key.

## Install

**Manual:** copy `custom_components/ga511` into your Home Assistant `config/custom_components/` folder, then restart.

**HACS:** add this repository as a custom repository (category **Integration**), install **511GA Traffic Cameras**, then restart. This only works once the repository is public.

## Add a camera

1. On 511ga.org, open the camera on the map or in **My Cameras**.
2. Right-click the camera picture and choose **Copy image address**. It looks like `https://511ga.org/map/Cctv/22980`.
3. In Home Assistant, open **Settings → Devices & services → Add integration → 511GA Traffic Cameras**.
4. Paste the address (or just the number) and give the camera a name.

Repeat for each camera.

## Show it on a dashboard

```yaml
type: picture-entity
entity: camera.i_85_pleasant_hill_rd
camera_view: live   # use "auto" for snapshots that open live video on tap
```

## Troubleshooting

Turn on debug logging and look for `ga511` entries:

```yaml
logger:
  logs:
    custom_components.ga511: debug
```

## Notes

- This integration uses the same public endpoints as the 511ga.org map (`/Camera/GetVideoUrl` and `/map/Cctv/<id>`). It isn't an official API and could change without notice.
- It isn't affiliated with or endorsed by Georgia DOT or 511GA. Camera images and video belong to their respective owners.
