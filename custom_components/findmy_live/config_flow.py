"""Native branch: no credential fields until an Apple implementation exists."""
from uuid import uuid4
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
from .providers import eligible

def choice(options, multiple=False):
    return selector.SelectSelector(selector.SelectSelectorConfig(options=options,multiple=multiple,mode=selector.SelectSelectorMode.LIST))

class FindMyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 10

    async def async_step_user(self,user_input=None):
        if user_input:
            mode=user_input['mode']
            if mode=='demo':
                await self.async_set_unique_id('native_demo')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='FindMy Live Demo',data={'mode':'demo','storage_id':uuid4().hex,'interval':120})
            if mode=='local':
                return await self.async_step_local()
            return self.async_abort(reason='apple_not_implemented')
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('mode'):choice([
            {'value':'demo','label':'Demo'},
            {'value':'local','label':'Home Assistant GPS'},
            {'value':'apple','label':'Apple – in development / in Entwicklung'}])}))

    async def async_step_local(self,user_input=None):
        options=[{'value':s.entity_id,'label':s.name} for s in self.hass.states.async_all('device_tracker') if eligible(s)]
        if not options:
            return self.async_abort(reason='no_sources')
        errors={}
        if user_input:
            selected=list(user_input['selected'])
            valid={o['value'] for o in options}
            if selected and set(selected)<=valid:
                return self.async_create_entry(title='FindMy Live – HA GPS',data={'mode':'local','storage_id':uuid4().hex,'selected':selected,'interval':user_input['interval']})
            errors['base']='invalid_sources'
        return self.async_show_form(step_id='local',data_schema=vol.Schema({
            vol.Required('selected'):vol.All(choice(options,True),vol.Length(min=1)),
            vol.Required('interval',default=30):vol.All(vol.Coerce(int),vol.Range(min=15,max=1800))}),errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return FindMyOptions()

class FindMyOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self,user_input=None):
        if user_input:
            return self.async_create_entry(title='',data=user_input)
        return self.async_show_form(step_id='init',data_schema=vol.Schema({
            vol.Required('interval',default=self.config_entry.options.get('interval',self.config_entry.data.get('interval',30))):vol.All(vol.Coerce(int),vol.Range(min=15,max=1800))}))
