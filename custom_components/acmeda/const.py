"""Constants for the Rollease Acmeda Automate integration."""

import logging

from aiopulse.hub import (
    ACK_RETRIES,
    ACK_RETRY_BACKOFF,
    ACK_TIMEOUT,
    HEALTH_INTERVAL,
    HEALTH_RESPONSE_TIMEOUT,
    HEALTH_RETRY_MAX,
    HEALTH_RETRY_MIN,
    KEEPALIVE_INTERVAL,
)

LOGGER = logging.getLogger(__package__)
DOMAIN = "acmeda"

ACMEDA_HUB_UPDATE = "acmeda_hub_update_{}"

# Per-hub tuning option keys (match aiopulse.Hub constructor parameter names)
CONF_ACK_TIMEOUT = "ack_timeout"
CONF_ACK_RETRIES = "ack_retries"
CONF_ACK_RETRY_BACKOFF = "ack_retry_backoff"
CONF_KEEPALIVE_INTERVAL = "keepalive_interval"
CONF_HEALTH_RESPONSE_TIMEOUT = "health_response_timeout"
CONF_HEALTH_INTERVAL = "health_interval"
CONF_HEALTH_RETRY_MIN = "health_retry_min"
CONF_HEALTH_RETRY_MAX = "health_retry_max"

HUB_OPTION_DEFAULTS = {
    CONF_ACK_TIMEOUT: ACK_TIMEOUT,
    CONF_ACK_RETRIES: ACK_RETRIES,
    CONF_ACK_RETRY_BACKOFF: ACK_RETRY_BACKOFF,
    CONF_KEEPALIVE_INTERVAL: KEEPALIVE_INTERVAL,
    CONF_HEALTH_RESPONSE_TIMEOUT: HEALTH_RESPONSE_TIMEOUT,
    CONF_HEALTH_INTERVAL: HEALTH_INTERVAL,
    CONF_HEALTH_RETRY_MIN: HEALTH_RETRY_MIN,
    CONF_HEALTH_RETRY_MAX: HEALTH_RETRY_MAX,
}
