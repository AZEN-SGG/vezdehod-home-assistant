"""Constants for the Vezdehod integration."""

from datetime import timedelta
from hashlib import sha256

DOMAIN = "vezdehod"
CONFIG_ENTRY_VERSION = 2

CONF_MOBILE_KEY = "mobile_key"
CONF_PHONE = "phone"

API_BASE_URL = "https://lk.comendant24.ru/vezdehod/v1/"
API_TIMEOUT_SECONDS = 15
COORDINATOR_UPDATE_INTERVAL = timedelta(minutes=1)

PLATFORMS = ["button", "camera"]


def account_title(mobile_key: str) -> str:
    """Return a stable account label that never contains the phone number."""

    account_ref = sha256(mobile_key.encode("utf-8")).hexdigest()[:8].upper()
    return f"Вездеход {account_ref}"
