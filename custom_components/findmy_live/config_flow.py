"""Native experimental GUI; Apple credentials are never included in an entry."""
from uuid import uuid4
from hashlib import sha256
import logging
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
from .providers import eligible, Apple, runtime_clients
from .apple_web import AppleError

_LOGGER=logging.getLogger(__name__)

def account_id(email):
    return 'native_apple:'+sha256(email.strip().lower().encode()).hexdigest()

def failure(exc):
    if isinstance(exc,AppleError):
        _LOGGER.warning('Native Apple client: %s HTTP %s',exc.phase,exc.status)
    else:
        _LOGGER.warning('Native Apple client: %s',type(exc).__name__)
    return 'apple_failed'

def choice(options, multiple=False):
    return selector.SelectSelector(selector.SelectSelectorConfig(options=options,multiple=multiple,mode=selector.SelectSelectorMode.LIST))

class FindMyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 10
    client = None
    reauth = False

    async def async_step_user(self,user_input=None):
        if user_input:
            mode=user_input['mode']
            if mode=='demo':
                await self.async_set_unique_id('native_demo')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='FindMy Live Demo',data={'mode':'demo','storage_id':uuid4().hex,'interval':120})
            if mode=='local':
                return await self.async_step_local()
            if mode=='apple':
                self.settings={'mode':'apple','storage_id':uuid4().hex,'interval':120}
                return await self.async_step_login()
            return self.async_abort(reason='apple_not_implemented')
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('mode'):choice([
            {'value':'demo','label':'Demo'},
            {'value':'local','label':'Home Assistant GPS'},
            {'value':'apple','label':'Apple – experimental / experimentell'}])}))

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

    async def _discard(self):
        if self.client:
            await self.client.close()
            self.client=None

    async def async_step_login(self,user_input=None):
        errors={}
        if user_input:
            uid=account_id(user_input['email'])
            if self.reauth:
                if uid!=self._get_reauth_entry().unique_id:
                    return self.async_abort(reason='wrong_account')
            else:
                await self.async_set_unique_id(uid)
                self._abort_if_unique_id_configured()
            await self._discard()
            self.settings['family']=user_input.get('family',False)
            self.client=Apple(self.hass,self.settings)
            try:
                await self.client.open()
                needs=await self.client.sign_in(user_input['email'].strip().lower(),user_input['password'],self.settings['family'])
                if needs:
                    return await self.async_step_code()
                return await self._load_devices()
            except Exception as exc:
                errors['base']=failure(exc)
                # Retain a pending challenge if the code delivery call itself failed.
                if isinstance(exc,AppleError) and exc.phase=='send_code':
                    return self._code_form(errors)
                await self._discard()
        return self.async_show_form(step_id='login',data_schema=vol.Schema({
            vol.Required('email'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL)),
            vol.Required('password'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Optional('family',default=self.settings.get('family',False)):bool}),errors=errors)

    def _code_form(self,errors=None):
        return self.async_show_form(step_id='code',data_schema=vol.Schema({
            vol.Optional('code',default=''):str,vol.Optional('resend',default=False):bool}),errors=errors or {})

    async def async_step_code(self,user_input=None):
        if user_input:
            try:
                if user_input.get('resend'):
                    await self.client.resend()
                    return self._code_form()
                code=user_input.get('code','').strip()
                if len(code)!=6 or not code.isascii() or not code.isdigit():
                    return self._code_form({'base':'invalid_code'})
                await self.client.code(code)
            except Exception as exc:
                return self._code_form({'base':failure(exc)})
            try:
                return await self._load_devices()
            except Exception as exc:
                failure(exc)
                await self._discard()
                return self.async_abort(reason='apple_failed')
        return self._code_form()

    async def _load_devices(self):
        self.devices=await self.client.read()
        if not self.devices:
            await self._discard()
            return self.async_abort(reason='no_devices')
        return await self.async_step_devices()

    async def async_step_devices(self,user_input=None):
        options=[{'value':key,'label':point.name} for key,point in self.devices.items()]
        errors={}
        if user_input:
            selected=list(user_input['selected'])
            if selected and set(selected)<=set(self.devices):
                self.settings.update(selected=selected,interval=user_input['interval'])
                # Allowlist: only device preferences, no credentials or session tokens.
                data={key:self.settings[key] for key in ('mode','storage_id','interval','family','selected')}
                cache=runtime_clients(self.hass)
                old=cache.get(data['storage_id'])
                cache[data['storage_id']]=self.client
                self.client=None
                if old:
                    await old.close()
                if self.reauth:
                    return self.async_update_reload_and_abort(self._get_reauth_entry(),data=data)
                return self.async_create_entry(title='FindMy Live – Apple',data=data)
            errors['base']='invalid_sources'
        default=[key for key in self.settings.get('selected',self.devices) if key in self.devices]
        return self.async_show_form(step_id='devices',data_schema=vol.Schema({
            vol.Required('selected',default=default):vol.All(choice(options,True),vol.Length(min=1)),
            vol.Required('interval',default=self.settings.get('interval',120)):vol.All(vol.Coerce(int),vol.Range(min=60,max=1800))}),errors=errors)

    async def async_step_reauth(self,entry_data):
        self.reauth=True
        self.settings={key:entry_data[key] for key in ('mode','storage_id','interval','family','selected') if key in entry_data}
        return await self.async_step_login()

    @staticmethod
    def async_get_options_flow(config_entry):
        return FindMyOptions()

class FindMyOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self,user_input=None):
        if user_input:
            return self.async_create_entry(title='',data=user_input)
        return self.async_show_form(step_id='init',data_schema=vol.Schema({
            vol.Required('interval',default=self.config_entry.options.get('interval',self.config_entry.data.get('interval',30))):vol.All(vol.Coerce(int),vol.Range(min=15,max=1800))}))
