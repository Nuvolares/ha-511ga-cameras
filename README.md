# 511GA Traffic Cameras for Home Assistant

Adds Georgia DOT traffic cameras from [511ga.org](https://511ga.org) to Home Assistant as camera entities:

- **Still image** from the same source the 511GA map uses.
- **Live video** (HLS). 511GA stream links carry a token that expires after about 2 minutes, so the integration fetches a new link every 90 seconds and hands it to the running stream. You may see a short hitch when that happens.

No account or API key is needed.

## Install

1. In HACS, add this repository as a custom repository (category **Integration**) and install it. Or copy `custom_components/ga511` into your `config/custom_components`.
2. Restart Home Assistant.

## Add a camera

1. On 511ga.org, open the camera on the map (or in **My Cameras**).
2. Right-click the camera picture and choose **Copy image address**. It looks like `https://511ga.org/map/Cctv/22980`.
3. In Home Assistant, go to **Settings → Devices & services → Add integration → 511GA Traffic Cameras**. Paste the address (or just the number) and give the camera a name.

Repeat for each camera. Each one becomes its own device with a `camera.` entity that you can use in a Picture Entity or Picture Glance card. Set the card's camera view to `live` for video.

## Notes

- This uses the same public endpoints as the 511ga.org map (`/Camera/GetVideoUrl` and `/map/Cctv/<id>`). It isn't an official API, so 511GA could change it.
- Some cameras are image-only. For those, `stream_source` returns nothing and only the still image works.
