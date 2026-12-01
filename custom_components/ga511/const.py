"""Constants for the 511GA Traffic Cameras integration."""

DOMAIN = "ga511"

BASE_URL = "https://511ga.org"

CONF_CAMERA = "camera"
CONF_IMAGE_ID = "image_id"

# 511GA stream tokens expire after 120 s; renew every 60 s like the 511ga.org player.
TOKEN_REFRESH_SECONDS = 60

REQUEST_TIMEOUT = 15
