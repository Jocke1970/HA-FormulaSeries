from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from . import DOMAIN

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([TimingSensor(hass.data[DOMAIN][entry.entry_id])])

class TimingSensor(CoordinatorEntity,SensorEntity):
    _attr_name="FormulaSeries F2 Timing"
    _attr_unique_id="formula_series_f2_timing"
    _attr_icon="mdi:flag-checkered"
    _unrecorded_attributes=frozenset({"results","drivers","comments","weather","track","details","expected","clock","clock_running","last_frame","last_update","received_at","frames","fastest","capture_path","lap"})
    @property
    def native_value(self):
        return self.coordinator.data.get("session") or "Waiting"
    @property
    def extra_state_attributes(self):
        return self.coordinator.data
