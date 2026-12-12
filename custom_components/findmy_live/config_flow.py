"""GUI-only setup; no YAML. Separate accounts for devices and accessories."""
import json
import logging
from uuid import uuid4
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
from .geofence import valid_location, valid_number
from .diagnostics import classify
from .privacy import safe_entry_data, without_passwords
from .providers import provider, AuthRequired, CodeDeliveryFailed, pending_clients

_LOGGER = logging.getLogger(__name__)


def error_key(exc, fallback):
    key, name, statuses, codes = classify(exc, fallback)
    _LOGGER.warning('FindMy Live setup failed (%s): %s; HTTP=%s; Apple codes=%s',
                    fallback, name, statuses, codes)
    return key


def choice(options, multiple=False):
    return selector.SelectSelector(selector.SelectSelectorConfig(options=options, multiple=multiple, mode=selector.SelectSelectorMode.LIST))


class FindMyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 3
    client = None

    async def async_step_user(self, user_input=None):
        if user_input:
            self.data = {'mode': user_input['mode'], 'storage_id': uuid4().hex}
            if self.data['mode'] == 'demo':
                await self.async_set_unique_id('demo')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='FindMy Live Demo', data=safe_entry_data(self.data))
            return await self.async_step_login()
        return self.async_show_form(step_id='user', data_schema=vol.Schema({vol.Required('mode'): choice([
            {'value':'cloud','label':'Apple – alle Geräte'},
            {'value':'demo','label':'Demo (ohne Apple-Anmeldung)'}])}))

    async def async_step_login(self, user_input=None):
        errors = {}
        if user_input:
            if getattr(self, 'reauth', False) and user_input['email'].strip().lower() != self.data['email']:
                return self.async_abort(reason='wrong_account')
            self.data.update(user_input)
            if self.data['mode']=='cloud':
                self.data.setdefault('family',True)
            email = self.data['email'].strip().lower()
            self.data['email'] = email
            if not getattr(self, 'reauth', False):
                await self.async_set_unique_id(f"{self.data['mode']}:{email}")
                self._abort_if_unique_id_configured()
            try:
                if self.client:
                    await self.client.close()
                self.client = provider(self.hass, self.data)
                needs_code = await self.client.open()
                if needs_code:
                    if self.data['mode'] == 'airtag':
                        self.methods = await self.client.methods()
                        return await self.async_step_method()
                    await self.client.challenge()
                    return await self.async_step_code()
                return await self._authenticated()
            except AuthRequired:
                errors['base'] = 'unsupported_auth'
            except Exception as exc:
                errors['base'] = error_key(exc, 'cannot_connect')
                if isinstance(exc, CodeDeliveryFailed):
                    return self._code_form(errors)
        fields = {vol.Required('email', default=self.data.get('email','')): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL)),
                  vol.Required('password'): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}
        return self.async_show_form(step_id='login', data_schema=vol.Schema(fields), errors=errors)

    async def async_step_method(self, user_input=None):
        errors = {}
        if user_input:
            try:
                self.method = self.methods[int(user_input['method'])]
                await self.method.request()
                return await self.async_step_code()
            except Exception:
                errors['base'] = 'cannot_connect'
        options = [{'value':str(i),'label':str(getattr(m,'phone_number',None) or 'Trusted Apple device')} for i,m in enumerate(self.methods)]
        if not options:
            return self.async_abort(reason='unsupported_auth')
        return self.async_show_form(step_id='method', data_schema=vol.Schema({vol.Required('method'):choice(options)}), errors=errors)

    def _code_form(self, errors=None):
        fields = {vol.Optional('code', default=''): str}
        if self.data['mode'] == 'cloud':
            fields[vol.Optional('resend', default=False)] = bool
        return self.async_show_form(step_id='code', data_schema=vol.Schema(fields), errors=errors or {})

    async def async_step_code(self, user_input=None):
        errors = {}
        if user_input:
            if user_input.get('resend') and self.data['mode'] == 'cloud':
                try:
                    if not await self.client.restart_challenge():
                        return await self._authenticated()
                    return self._code_form()
                except Exception as exc:
                    return self._code_form({'base': error_key(exc, 'code_delivery')})
            code = user_input.get('code','').strip()
            try:
                if len(code) != 6 or not code.isdigit():
                    raise ValueError()
                if self.data['mode'] == 'cloud':
                    ok = await self.client.verify(code)
                else:
                    from findmy import LoginState
                    await self.method.submit(code)
                    ok = self.client.account.login_state == LoginState.LOGGED_IN
            except ValueError:
                return self._code_form({'base': 'invalid_code'})
            except Exception as exc:
                return self._code_form({'base': error_key(exc, 'verification_failed')})
            if not ok:
                return self._code_form({'base': 'invalid_code'})
            try:
                return await self._authenticated()
            except Exception as exc:
                return self.async_abort(reason=error_key(exc, 'device_load_failed'))
        return self._code_form(errors)

    async def _authenticated(self):
        if self.data['mode'] == 'airtag':
            self.data['session'] = without_passwords(self.client.account.to_json())
            self.data.pop('password', None)
            if getattr(self,'reauth',False):
                await self.client.close()
                return self.async_update_reload_and_abort(self._get_reauth_entry(), data=safe_entry_data(self.data))
            return await self.async_step_accessory()
        self.devices = await self.client.read()
        if not self.devices:
            await self.client.close()
            return self.async_abort(reason='no_devices')
        if getattr(self,'reauth',False) and self.data.get('selected') and set(self.data['selected'])<=set(self.devices):
            return await self._finish_devices()
        return await self.async_step_devices()

    async def async_step_devices(self, user_input=None):
        errors={}
        if user_input:
            selected=list(user_input['devices'])
            if selected and set(selected)<=set(self.devices):
                self.data['selected']=selected
                self.data.setdefault('interval',30)
                return await self.async_step_device_name() if user_input.get('rename') else await self._finish_devices()
            errors['base']='invalid_sources'
        options=[{'value':key,'label':f'{p.name} · {p.kind}'} for key,p in self.devices.items()]
        default=[key for key in self.data.get('selected',self.devices) if key in self.devices]
        return self.async_show_form(step_id='devices',data_schema=vol.Schema({
            vol.Required('devices',default=default):vol.All(choice(options,True),vol.Length(min=1)),
            vol.Optional('rename',default=False):bool}),errors=errors)

    async def async_step_device_name(self,user_input=None):
        keys=self.data['selected']
        names=self.data.setdefault('device_names',{})
        labels={key:f"{index+1}. {str(self.devices[key].name)[:80]}" for index,key in enumerate(keys)}
        errors={}
        if user_input is not None:
            proposed={key:user_input[labels[key]].strip() for key in keys}
            if all(0<len(value)<=100 for value in proposed.values()):
                names.update(proposed)
                return await self._finish_devices()
            errors['base']='invalid_name'
        return self.async_show_form(step_id='device_name',data_schema=vol.Schema({
            vol.Required(labels[key],default=(user_input or {}).get(labels[key],names.get(key,self.devices[key].name)[:100])):str for key in keys}),errors=errors)

    async def _finish_devices(self):
        names=self.data.get('device_names',{})
        self.data['device_names']={key:names[key] for key in self.data['selected'] if names.get(key)}
        # Hand off the already authenticated client in memory, not its password.
        cache=pending_clients(self.hass)
        storage_id=self.data['storage_id']
        previous=cache.pop(storage_id,None)
        if previous is not None and previous is not self.client:
            await previous.close()
        cache[storage_id]=self.client
        self.client=None
        self.data=safe_entry_data(self.data)
        if getattr(self,'reauth',False):
            return self.async_update_reload_and_abort(self._get_reauth_entry(),data=safe_entry_data(self.data))
        return self.async_create_entry(title='FindMy Live – Apple',data=safe_entry_data(self.data))

    async def async_step_accessory(self, user_input=None):
        errors = {}
        if user_input:
            try:
                if not user_input['authorized']:
                    raise ValueError()
                obj = json.loads(user_input['accessory'])
                key, original = self.client.import_tag(obj)
                name=user_input.get('name','').strip() or original
                if len(name)>100:
                    raise ValueError()
                self.data.setdefault('device_names',{})[key]=name
                self.data.setdefault('accessories', []).append(obj)
                if user_input.get('another'):
                    return await self.async_step_accessory()
                self.data['interval'] = 300
                await self.client.close()
                return self.async_create_entry(title='FindMy Live – AirTags', data=safe_entry_data(self.data))
            except Exception:
                errors['base'] = 'invalid_accessory'
        return self.async_show_form(step_id='accessory', data_schema=vol.Schema({
            vol.Optional('name',default=''):str,
            vol.Required('accessory'):selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Required('authorized', default=False):bool,
            vol.Optional('another', default=False):bool}), errors=errors)

    async def async_step_reauth(self, entry_data):
        self.reauth = True
        self.data = safe_entry_data(entry_data)
        self.data.pop('session', None)
        return await self.async_step_login()

    @staticmethod
    def async_get_options_flow(config_entry):
        return FindMyOptions()


class FindMyOptions(config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        return self.async_show_menu(step_id='init',menu_options={'interval':'GPS- und Akku-Abfrageintervalle','geofences':'Radius-Sensoren verwalten'})

    async def async_step_geofences(self,user_input=None):
        entry=self.config_entry
        fences=entry.options.get('geofences',{})
        if user_input is not None:
            action=user_input['Auswahl']
            if action=='new' or action in fences:
                self.fence_id=uuid4().hex if action=='new' else action
                return await self.async_step_geofence_edit()
        choices=[{'value':'new','label':'+ Radius-Sensor erstellen'}]+[
            {'value':key,'label':f"{fence['name']} · {fence.get('device_name','')}"} for key,fence in fences.items()]
        if not choices:
            return self.async_abort(reason='no_fence_devices')
        return self.async_show_form(step_id='geofences',data_schema=vol.Schema({
            vol.Required('Auswahl',default=choices[0]['value']):choice(choices)}))

    async def async_step_geofence_edit(self,user_input=None):
        entry=self.config_entry
        fences=dict(entry.options.get('geofences',{}))
        old=fences.get(self.fence_id,{})
        coordinator=getattr(entry,'runtime_data',None)
        points=getattr(coordinator,'data',None) or {}
        if entry.data['mode']=='geofences':
            devices={s.attributes['findmy_live_id']: s.attributes.get('findmy_live_name') or s.name
                for s in self.hass.states.async_all('device_tracker')
                if isinstance(s.attributes.get('findmy_live_id'),str)}
        else:
            devices={key:p.name for key,p in points.items()}
        # Permit editing a configured fence even when its device is temporarily absent.
        if old.get('device'):
            devices.setdefault(old['device'],old.get('device_name',old['device']))
        if not devices:
            return self.async_abort(reason='no_fence_devices')
        errors={}
        if user_input is not None:
            if user_input.get('Sensor löschen') and self.fence_id in fences:
                fences.pop(self.fence_id)
                return self.async_create_entry(title='',data={**entry.options,'geofences':fences})
            name=user_input['Sensorname'].strip()
            chosen=[user_input['Gerät']] if old else list(dict.fromkeys(user_input.get('Geräte',[])))
            location=user_input['Standort und Radius']
            radius=location.get('radius')
            if not name or len(name)>100 or not chosen or not set(chosen)<=set(devices) or not valid_location(location) or not valid_number(radius,1,100000):
                errors['base']='invalid_fence'
            else:
                for index,device in enumerate(chosen):
                    key=self.fence_id if index==0 else uuid4().hex
                    label=name if len(chosen)==1 else f'{name} – {devices[device]}'[:100]
                    fences[key]={'name':label,'device':device,'device_name':devices[device],
                        'latitude':location['latitude'],'longitude':location['longitude'],'radius':radius}
                return self.async_create_entry(title='',data={**entry.options,'geofences':fences})
        first=next(iter(devices))
        center={'latitude':old.get('latitude',self.hass.config.latitude),
                'longitude':old.get('longitude',self.hass.config.longitude),
                'radius':old.get('radius',200)}
        fields={
            vol.Required('Sensorname',default=old.get('name','Radius')):str,
            vol.Required('Standort und Radius',default=center):selector.LocationSelector(selector.LocationSelectorConfig(radius=True))}
        device_choices=[{'value':key,'label':name} for key,name in devices.items()]
        if old:
            fields[vol.Required('Gerät',default=old.get('device',first))]=choice(device_choices)
            fields[vol.Optional('Sensor löschen',default=False)]=bool
        else:
            fields[vol.Required('Geräte',default=[first])]=vol.All(choice(device_choices,True),vol.Length(min=1))
        return self.async_show_form(step_id='geofence_edit',data_schema=vol.Schema(fields),errors=errors)

    async def async_step_interval(self,user_input=None):
        """Configure independent GPS and battery publication intervals."""
        entry = self.config_entry
        if user_input is not None:
            return self.async_create_entry(title='', data={
                **entry.options,
                'gps_interval': user_input['GPS-Abfrageintervall (Sekunden)'],
                'battery_interval': user_input['Akku-Abfrageintervall (Sekunden)'],
            })
        previous = entry.options.get('interval', entry.data.get('interval', 30))
        return self.async_show_form(step_id='interval', data_schema=vol.Schema({
            vol.Required('GPS-Abfrageintervall (Sekunden)',
                         default=entry.options.get('gps_interval', previous)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=7200)),
            vol.Required('Akku-Abfrageintervall (Sekunden)',
                         default=entry.options.get('battery_interval', previous)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=7200)),
        }))
