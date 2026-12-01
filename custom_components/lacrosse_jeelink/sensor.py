
"""Sensor platform for LaCrosse Jeelink."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import LaCrosseConfigEntry
from .const import (
    CONF_TEMPERATURE_OFFSET,
    CONF_EXTERNAL_TEMPERATURE_OFFSET,
    DOMAIN,
    CONF_EXPIRE_AFTER,
    CONF_HAS_HUMIDITY,
    CONF_RADIO_ID,
    CONF_SENSORS,
    DEFAULT_EXPIRE_AFTER,
)
from .device import LaCrosseDeviceData
from .entity import LaCrosseEntity


CONF_MULTI_CHANNEL = "multi_channel"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LaCrosseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up temperature and humidity entities."""

    sensors_config = entry.options.get(CONF_SENSORS, {})
    entities: list[SensorEntity] = []
    entity_registry = er.async_get(hass)

    device_data = hass.data.setdefault(
        "lacrosse_jeelink_device_data",
        {},
    ).setdefault(
        entry.entry_id,
        {},
    )

    for sensor_key, sensor_config in sensors_config.items():
        data = device_data.get(sensor_key)

        multi_channel = (
            sensor_config.get(CONF_MULTI_CHANNEL, False) is True
        )

        if data is None:
            data = LaCrosseDeviceData(
                hass=hass,
                lacrosse=entry.runtime_data.lacrosse,
                radio_id=int(sensor_config[CONF_RADIO_ID]),
                expire_after=int(
                    sensor_config.get(
                        CONF_EXPIRE_AFTER,
                        DEFAULT_EXPIRE_AFTER,
                    )
                ),
                multi_channel=multi_channel,
            )
            device_data[sensor_key] = data

        name = sensor_config["name"]

        # Preserve the existing temperature entity and unique ID.
        entities.append(
            LaCrosseTemperature(
                data,
                entry.entry_id,
                sensor_key,
                name,
                offset=float(sensor_config.get(CONF_TEMPERATURE_OFFSET, 0.0)),
            )
        )

        if multi_channel:
            entities.append(
                LaCrosseExternalTemperature(
                    data,
                    entry.entry_id,
                    sensor_key,
                    name,
                    offset=float(sensor_config.get(CONF_EXTERNAL_TEMPERATURE_OFFSET, 0.0)),
                )
            )

        # Existing configurations created before has_humidity was
        # introduced default to True for backwards compatibility.
        #
        # TX25TP-IT packets do not contain valid humidity readings
        # in the observed protocol format.
        if (
            not multi_channel
            and sensor_config.get(CONF_HAS_HUMIDITY, True)
        ):
            entities.append(
                LaCrosseHumidity(
                    data,
                    entry.entry_id,
                    sensor_key,
                    name,
                )
            )
        else:
            # A disabled humidity capability must also remove the
            # previously registered entity. Merely skipping entity
            # creation leaves an orphaned, unavailable HA entity.
            #
            # Use the exact stable unique ID so temperature and other
            # sensors remain untouched. Re-enabling humidity later
            # recreates the entity with the same unique ID.
            humidity_unique_id = (
                f"{entry.entry_id}_{sensor_key}_humidity"
            )
            humidity_entity_id = entity_registry.async_get_entity_id(
                "sensor",
                "lacrosse_jeelink",
                humidity_unique_id,
            )
            if humidity_entity_id is not None:
                entity_registry.async_remove(humidity_entity_id)

    entities.extend(
        LaCrosseReceiverDiagnostic(entry, key, name, device_class)
        for key, name, device_class in RECEIVER_DIAGNOSTICS
    )
    async_add_entities(entities)


class LaCrosseTemperature(LaCrosseEntity, SensorEntity):
    """LaCrosse temperature sensor."""

    _attr_translation_key = "temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(
        self,
        data,
        entry_id: str,
        sensor_key: str,
        device_name: str,
        offset: float = 0.0,
    ) -> None:
        self._offset = offset
        super().__init__(
            data,
            entry_id,
            sensor_key,
            device_name,
            "temperature",
        )

    @property
    def native_value(self) -> float | None:
        """Return primary temperature."""
        value = self.data.temperature
        return round(value + self._offset, 2) if value is not None else None


class LaCrosseExternalTemperature(LaCrosseEntity, SensorEntity):
    """External temperature of a dual-channel LaCrosse sensor."""

    _attr_translation_key = "temperature_external"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(
        self,
        data,
        entry_id: str,
        sensor_key: str,
        device_name: str,
        offset: float = 0.0,
    ) -> None:
        self._offset = offset
        super().__init__(
            data,
            entry_id,
            sensor_key,
            device_name,
            "temperature_external",
        )

    @property
    def available(self) -> bool:
        """Return whether external temperature is available."""
        return self.data.external_available

    @property
    def native_value(self) -> float | None:
        """Return external temperature."""
        value = self.data.temperature_external
        return round(value + self._offset, 2) if value is not None else None


class LaCrosseHumidity(LaCrosseEntity, SensorEntity):
    """LaCrosse humidity sensor."""

    _attr_translation_key = "humidity"
    _attr_device_class = SensorDeviceClass.HUMIDITY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(
        self,
        data,
        entry_id: str,
        sensor_key: str,
        device_name: str,
    ) -> None:
        super().__init__(
            data,
            entry_id,
            sensor_key,
            device_name,
            "humidity",
        )

    @property
    def available(self) -> bool:
        """Return whether valid humidity data is available."""
        return self.data.humidity_available

    @property
    def native_value(self) -> int | None:
        """Return the last valid humidity reading."""
        return self.data.humidity


# Receiver counters are scoped to the current receiver lifetime, not persisted.
RECEIVER_DIAGNOSTICS = (
    ("status", "Receiver status", SensorDeviceClass.ENUM),
    ("last_packet_at", "Last received telegram", SensorDeviceClass.TIMESTAMP),
    ("last_connected_at", "Last serial connection", SensorDeviceClass.TIMESTAMP),
    ("connection_attempts", "Connection attempts", None),
    ("successful_connections", "Successful connections", None),
    ("last_error", "Last connection error", None),
    ("valid_packets", "Valid telegrams", None),
    ("invalid_packets", "Invalid telegrams", None),
)


RECEIVER_ICONS = {
    "status": "mdi:usb",
    "connection_attempts": "mdi:connection",
    "successful_connections": "mdi:check-circle-outline",
    "last_error": "mdi:alert-circle-outline",
    "valid_packets": "mdi:check-network-outline",
    "invalid_packets": "mdi:alert-network-outline",
}


class LaCrosseReceiverDiagnostic(SensorEntity):
    """Expose receiver diagnostics without touching radio sensor entities."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(self, entry, key, name, device_class) -> None:
        self._adapter = entry.runtime_data.lacrosse
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_receiver_{key}"
        self._attr_translation_key = f"receiver_{key}"
        self._attr_icon = RECEIVER_ICONS.get(key)
        self._attr_device_class = device_class
        if key == "status":
            self._attr_options = ["connected", "connecting", "reconnecting", "stopped"]
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
        }

    @property
    def native_value(self):
        """Read a thread-safe snapshot of the current receiver."""
        if self._key in ("valid_packets", "invalid_packets"):
            return getattr(self._adapter.reception_statistics, self._key)
        value = getattr(self._adapter.health, self._key)
        if self._key == "last_error":
            # HA states are limited to 255 characters.
            return value[:255] if value else None
        return value
