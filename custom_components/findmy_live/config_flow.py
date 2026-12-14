"""Native experimental GUI; Apple credentials are never included in an entry."""
from uuid import uuid4
from hashlib import sha256
import logging
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
from .polling_safety import intervals
from .providers import eligible, Apple, ImportedAirTag, runtime_clients
from .airtag_report import import_export, ReportError
from .apple_web import AppleError
from .device_selection import add_devices, device_inventory, saved_inventory, available_inventory, selected_devices
from .airtag_runtime import reports
from .geofence import valid_location, valid_number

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
            if mode=='geofences':
                await self.async_set_unique_id('native_geofences')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='FindMy Live – Radius-Sensoren',data={'mode':'geofences'})
            if mode=='demo':
                await self.async_set_unique_id('native_demo')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='FindMy Live Demo',data={'mode':'demo','storage_id':uuid4().hex,'interval':30})
            if mode=='local':
                return await self.async_step_local()
            if mode=='airtag_import':
                self.settings={'mode':'airtag_import','storage_id':uuid4().hex,'interval':30}
                return await self.async_step_airtag_import()
            if mode=='apple':
                self.settings={'mode':'apple','storage_id':uuid4().hex,'interval':30}
                return await self.async_step_login()
            return self.async_abort(reason='apple_not_implemented')
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('mode'):choice([
            {'value':'demo','label':'Demo'},
            {'value':'apple','label':'Apple'},
            {'value':'geofences','label':'Radius-Sensoren'}])}))

    async def async_step_local(self,user_input=None):
        options=[{'value':s.entity_id,'label':s.name} for s in self.hass.states.async_all('device_tracker') if eligible(s)]
        if not options:
            return self.async_abort(reason='no_sources')
        errors={}
        if user_input:
            selected=list(user_input['selected'])
            valid={o['value'] for o in options}
            if selected and set(selected)<=valid:
                self.settings={'mode':'local','storage_id':uuid4().hex,'selected':selected,'interval':user_input['interval']}
                self.original_names={key:self.hass.states.get(key).name for key in selected}
                self.name_index=0
                return await self.async_step_device_name()
            errors['base']='invalid_sources'
        return self.async_show_form(step_id='local',data_schema=vol.Schema({
            vol.Required('selected'):vol.All(choice(options,True),vol.Length(min=1)),
            vol.Required('interval',default=30):vol.All(vol.Coerce(int),vol.Range(min=30,max=1800))}),errors=errors)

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
            self.settings.setdefault('family',True)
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
            vol.Required('password'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),errors=errors)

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
        self.devices=await self.client.read(locate=True)
        if not self.devices:
            await self._discard()
            return self.async_abort(reason='no_devices')
        self.settings['device_inventory']=device_inventory(self.devices)
        if self.reauth and self.settings.get('selected') and set(self.settings['selected'])<=set(self.devices):
            return await self._finish_devices()
        return await self.async_step_devices()

    async def async_step_devices(self,user_input=None):
        options=[{'value':key,'label':point.name} for key,point in self.devices.items()]
        errors={}
        if user_input:
            selected=list(user_input['selected'])
            if selected and set(selected)<=set(self.devices):
                self.settings['selected']=selected
                self.settings.setdefault('interval',30)
                self.original_names={key:self.devices[key].name for key in selected}
                return await self.async_step_device_name() if user_input.get('rename') else await self._finish_devices()
            errors['base']='invalid_sources'
        default=[key for key in self.settings.get('selected',self.devices) if key in self.devices]
        return self.async_show_form(step_id='devices',data_schema=vol.Schema({
            vol.Required('selected',default=default):vol.All(choice(options,True),vol.Length(min=1)),
            vol.Optional('rename',default=False):bool}),errors=errors)

    async def async_step_device_name(self,user_input=None):
        keys=self.settings['selected']
        names=self.settings.setdefault('device_names',{})
        # Stable per-form labels; numbering also distinguishes identical device names.
        labels={key:f"{index+1}. {str(self.original_names[key])[:80]}" for index,key in enumerate(keys)}
        errors={}
        if user_input is not None:
            proposed={key:user_input[labels[key]].strip() for key in keys}
            if all(0<len(value)<=100 for value in proposed.values()):
                names.update(proposed)
                return await self._finish_devices()
            errors['base']='invalid_name'
        return self.async_show_form(step_id='device_name',data_schema=vol.Schema({
            vol.Required(labels[key],default=(user_input or {}).get(labels[key],names.get(key,self.original_names[key])[:100])):str for key in keys}),errors=errors)

    async def _finish_devices(self):
        keys=self.settings['selected']
        names=self.settings.get('device_names',{})
        # Persist only selected aliases and ordinary settings, not authentication.
        data={key:self.settings[key] for key in ('mode','storage_id','interval','family','selected','device_names','device_inventory') if key in self.settings}
        data['device_names']={key:names[key] for key in keys if names.get(key)}
        data['security_paused']=False
        if data['mode']=='local':
            return self.async_create_entry(title='FindMy Live – HA GPS',data=data)
        cache=runtime_clients(self.hass)
        old=cache.get(data['storage_id'])
        cache[data['storage_id']]=self.client
        self.client=None
        if old:
            await old.close()
        if self.reauth:
            entry=self._get_reauth_entry()
            data['device_inventory']={**saved_inventory(entry.data,entry.options),**data.get('device_inventory',{})}
            return self.async_update_reload_and_abort(entry,data=data)
        return self.async_create_entry(title='FindMy Live – Apple',data=data)

    async def async_step_airtag_import(self,user_input=None):
        errors={}
        if user_input:
            if not user_input['authorized']:
                errors['base']='authorization_required'
            else:
                try:
                    point=await self.hass.async_add_executor_job(import_export,user_input['name'],self.settings['storage_id'],user_input['report'])
                except ReportError:
                    errors['base']='invalid_report'
                else:
                    data={'mode':'airtag_import','storage_id':self.settings['storage_id'],'interval':30,'name':point.name}
                    runtime_clients(self.hass)[data['storage_id']]=ImportedAirTag(point)
                    if self.reauth:
                        return self.async_update_reload_and_abort(self._get_reauth_entry(),data=data)
                    return self.async_create_entry(title='FindMy Live – '+point.name,data=data)
        return self.async_show_form(step_id='airtag_import',data_schema=vol.Schema({
            vol.Required('name',default=self.settings.get('name','AirTag')):str,
            vol.Required('report'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required('authorized',default=False):bool}),errors=errors)

    async def async_step_reauth(self,entry_data):
        self.reauth=True
        if entry_data.get('mode')=='airtag_import':
            self.settings={key:entry_data[key] for key in ('mode','storage_id','name')}
            return await self.async_step_airtag_import()
        self.settings={key:entry_data[key] for key in ('mode','storage_id','interval','family','selected','device_names') if key in entry_data}
        return await self.async_step_login()

    @staticmethod
    def async_get_options_flow(config_entry):
        return FindMyOptions()

class FindMyOptions(config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        mode=self.config_entry.data['mode']
        if mode=='geofences':
            return await self.async_step_geofences(user_input)
        if mode=='airtag_import':
            menu=['airtag_update']
        elif mode=='apple':
            menu=['add_devices','import_airtag','interval']
        else:
            menu=['interval']
        menu.append('geofences')
        labels={ 'interval':'GPS- und Akku-Abfrageintervalle', 'geofences':'Radius-Sensoren verwalten', 'add_devices':'Weitere Geräte hinzufügen', 'import_airtag':'AirTag-Bericht importieren', 'airtag_update':'AirTag-Bericht aktualisieren' }
        return self.async_show_menu(step_id='init',menu_options={key:labels[key] for key in menu})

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
        gps_default, battery_default = intervals(entry)
        return self.async_show_form(step_id='interval', data_schema=vol.Schema({
            vol.Required('GPS-Abfrageintervall (Sekunden)',
                         default=gps_default):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=7200)),
            vol.Required('Akku-Abfrageintervall (Sekunden)',
                         default=battery_default):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=7200)),
        }))

    async def async_step_add_devices(self,user_input=None):
        entry=self.config_entry
        if not entry.data.get('selected'):
            return self.async_abort(reason='all_devices_selected')
        if user_input is None:
            self.inventory=saved_inventory(entry.data,entry.options)
            self.cached_only=True
            client=runtime_clients(self.hass).get(entry.data['storage_id'])
            if client is not None and not entry.data.get('security_paused'):
                try:
                    discovered=await client.read(locate=False)
                except Exception as exc:
                    from .polling_safety import security_failure, pause
                    if security_failure(exc):
                        pause(self.hass,entry)
                else:
                    self.inventory=device_inventory(discovered)
                    self.cached_only=False
        available=available_inventory(entry.data,entry.options,self.inventory)
        if not available:
            return self.async_abort(reason='no_cached_devices' if self.cached_only else 'no_new_devices')
        errors={}
        if user_input is not None:
            try:
                options=add_devices(entry.data,entry.options,user_input['devices'],self.inventory)
            except ValueError:
                errors['base']='invalid_devices'
            else:
                options['device_inventory']={**saved_inventory(entry.data,entry.options),**self.inventory}
                return self.async_create_entry(title='',data=options)
        choices=[{'value':key,'label':f"{item['name']} · {item['kind']}"} for key,item in available.items()]
        return self.async_show_form(step_id='add_cached_devices' if self.cached_only else 'add_devices',data_schema=vol.Schema({
            vol.Required('devices'):vol.All(choice(choices,True),vol.Length(min=1))}),errors=errors)

    async def async_step_add_cached_devices(self,user_input=None):
        return await self.async_step_add_devices(user_input)

    async def async_step_import_airtag(self,user_input=None):
        entry=self.config_entry
        metadata=dict(entry.options.get('imported_airtags',{}))
        options=[{'value':'new','label':'+'}]+[
            {'value':key,'label':name} for key,name in metadata.items()]
        errors={}
        if user_input is not None:
            target=user_input['target']
            name=user_input.get('name','').strip()
            if not user_input['authorized']:
                errors['base']='authorization_required'
            elif target!='new' and target not in metadata:
                errors['base']='invalid_report'
            elif target=='new' and len(metadata)>=100:
                errors['base']='too_many_tags'
            else:
                key='imported_airtag_'+uuid4().hex if target=='new' else target
                name=name or metadata.get(key,'AirTag')
                try:
                    point=await self.hass.async_add_executor_job(import_export,name,key,user_input['report'])
                except ReportError:
                    errors['base']='invalid_report'
                else:
                    cache=reports(self.hass,entry.entry_id)
                    old=cache.get(key)
                    if old is not None and old.observed>=point.observed:
                        errors['base']='older_report'
                    else:
                        metadata[key]=point.name
                        cache[key]=point
                        # Same-name report updates may not trigger an options reload.
                        if key in entry.options.get('imported_airtags',{}) and getattr(entry,'runtime_data',None) is not None:
                            await entry.runtime_data.async_request_refresh()
                        return self.async_create_entry(title='',data={
                            **entry.options,'imported_airtags':metadata})
        return self.async_show_form(step_id='import_airtag',data_schema=vol.Schema({
            vol.Required('target',default='new'):choice(options),
            vol.Optional('name',default=''):str,
            vol.Required('report'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required('authorized',default=False):bool}),errors=errors)

    async def async_step_airtag_update(self,user_input=None):
        errors={}
        data=self.config_entry.data
        if user_input:
            if not user_input['authorized']:
                errors['base']='authorization_required'
            else:
                try:
                    point=await self.hass.async_add_executor_job(import_export,data['name'],data['storage_id'],user_input['report'])
                except ReportError:
                    errors['base']='invalid_report'
                else:
                    old=runtime_clients(self.hass).get(data['storage_id'])
                    if old is not None and old.point.observed >= point.observed:
                        errors['base']='older_report'
                    else:
                        if old is not None:
                            old.point=point
                            await self.config_entry.runtime_data.async_request_refresh()
                        else:
                            runtime_clients(self.hass)[data['storage_id']]=ImportedAirTag(point)
                        # No report or key is returned in options data.
                        return self.async_create_entry(title='',data=dict(self.config_entry.options))
        return self.async_show_form(step_id='airtag_update',data_schema=vol.Schema({
            vol.Required('report'):selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required('authorized',default=False):bool}),errors=errors)
