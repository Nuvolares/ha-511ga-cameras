"""Constants for the 511GA Traffic Cameras integration."""

DOMAIN = "ga511"

BASE_URL = "https://511ga.org"

CONF_CAMERA = "camera"
CONF_IMAGE_ID = "image_id"

# 511GA stream tokens expire after 120 s; renew every 60 s like the 511ga.org player.
TOKEN_REFRESH_SECONDS = 60
# Keep using a token this long after it was issued if renewing fails (expiry is 120 s).
TOKEN_USABLE_SECONDS = 105
# After a failed renewal, try again this soon.
RENEW_RETRY_SECONDS = 5

REQUEST_TIMEOUT = 15
