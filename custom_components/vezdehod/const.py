"""Constants for the Vezdehod integration."""

from datetime import timedelta

DOMAIN = "vezdehod"

CONF_MOBILE_KEY = "mobile_key"
CONF_PHONE = "phone"

API_BASE_URL = "https://lk.comendant24.ru/vezdehod/v1/"
API_TIMEOUT_SECONDS = 15
COORDINATOR_UPDATE_INTERVAL = timedelta(minutes=1)

PLATFORMS = ["button", "camera"]
