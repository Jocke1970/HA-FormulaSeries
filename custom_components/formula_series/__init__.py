"""FormulaSeries integration; the collector runs separately."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from datetime import timedelta
import logging
from .engine import Reader
from .fia_index import FIAIndex
from .fia_pdf import verify_candidate
from homeassistant.helpers.event import async_track_time_interval
from pathlib import Path
from .assets import install_card, CARD_URL

DOMAIN="formula_series"
_LOGGER=logging.getLogger(__name__)

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        changed = await hass.async_add_executor_job(install_card, hass.config.config_dir)
        if changed:
            _LOGGER.info("Installed bundled FormulaSeries card: %s", CARD_URL)
    except OSError:
        _LOGGER.exception("Could not install bundled FormulaSeries card at %s; timing backend remains available", CARD_URL)
    reader=Reader("/share/HA-FormulaSeries/captures")
    fia=await hass.async_add_executor_job(lambda: FIAIndex(Path(hass.config.config_dir)/"formula_series"/"fia_index.json", verify=verify_candidate))
    async def update():
        try:
            data=await hass.async_add_executor_job(reader.read)
            data["fia_index"]=fia.status(data)
            return data
        except OSError as err:
            raise UpdateFailed(str(err)) from err
    coordinator=DataUpdateCoordinator(
        hass,_LOGGER,name="FormulaSeries F2",update_method=update,
        update_interval=timedelta(seconds=2),
    )
    await coordinator.async_config_entry_first_refresh()
    async def check_fia(_now):
        await hass.async_add_executor_job(fia.tick, coordinator.data)
    entry.async_on_unload(async_track_time_interval(hass, check_fia, timedelta(minutes=1)))
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=coordinator
    await hass.config_entries.async_forward_entry_setups(entry,[Platform.SENSOR])
    return True

async def async_unload_entry(hass,entry):
    ok=await hass.config_entries.async_unload_platforms(entry,[Platform.SENSOR])
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id,None)
    return ok
