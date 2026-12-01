"""Constants for the LaCrosse Jeelink integration."""

DOMAIN = "lacrosse_jeelink"

CONF_BAUD = "baud"
CONF_SENSORS = "sensors"
CONF_SENSOR_KEY = "sensor_key"
CONF_SENSOR_NAME = "sensor_name"
CONF_RADIO_ID = "radio_id"
CONF_EXPIRE_AFTER = "expire_after"
CONF_HAS_HUMIDITY = "has_humidity"

DEFAULT_BAUD = 57600
DEFAULT_EXPIRE_AFTER = 300
DEFAULT_DEVICE = "/dev/ttyUSB0"

PLATFORMS = ["sensor", "binary_sensor", "switch"]

CONF_AUTO_RECONNECT = "auto_reconnect"
CONF_RETRY_INITIAL = "retry_initial"
CONF_RETRY_MAX = "retry_max"
DEFAULT_AUTO_RECONNECT = True
DEFAULT_RETRY_INITIAL = 1
DEFAULT_RETRY_MAX = 60

CONF_TEMPERATURE_OFFSET = "temperature_offset"
CONF_EXTERNAL_TEMPERATURE_OFFSET = "external_temperature_offset"
