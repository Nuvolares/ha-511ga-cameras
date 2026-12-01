"""Constants for the 511GA Traffic Cameras integration."""

from datetime import timedelta

DOMAIN = "ga511"

BASE_URL = "https://511ga.org"

CONF_CAMERA = "camera"
CONF_IMAGE_ID = "image_id"

# 511GA hands out stream tokens that expire after 120 s; refresh well before that.
STREAM_REFRESH_INTERVAL = timedelta(seconds=90)

REQUEST_TIMEOUT = 15
