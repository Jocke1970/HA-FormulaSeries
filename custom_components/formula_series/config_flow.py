from homeassistant import config_entries
import voluptuous as vol

class FormulaSeriesConfigFlow(config_entries.ConfigFlow, domain="formula_series"):
    VERSION=1
    async def async_step_user(self,user_input=None):
        await self.async_set_unique_id("formula_series_f2")
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="FormulaSeries F2",data={})
        return self.async_show_form(step_id="user",data_schema=vol.Schema({}))
