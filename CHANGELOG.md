# Changelog

## 0.3.1
- Fewer freezes: a failed token renewal now keeps using the current token, which is still valid, and retries after 5 seconds instead of interrupting the stream. A playlist or segment request that hits a network hiccup is retried once.

## 0.3.0
- Live video now goes through a local relay inside Home Assistant. go2rtc and the stream component get a permanent local URL, and the relay renews the 511GA token every 60 seconds behind it. This fixes freezes when a token expired mid-stream and the "Camera has no stream source" error.

## 0.2.2
- Smoother live video: the 90-second token refresh no longer restarts the running stream. The new link is kept ready for the next stream start.

## 0.2.1
- Fixed: after a camera was removed, re-added or other cameras stopped working with "Session is closed". Each camera now has its own connection.

## 0.2.0
- Setup dialog text: example address shown via placeholders (fixes hassfest).
- Added a brand icon and logo (light and dark) that Home Assistant shows on the integration and its devices.
- Expanded the README: features, dashboard example, troubleshooting.

## 0.1.0
- First release: 511GA cameras as `camera` entities with snapshots and live HLS. Stream tokens are refreshed every 90 seconds. Cameras are added one per entry through the UI.
