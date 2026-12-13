"""Conservative polling defaults and security stop classification."""
def intervals(entry):
    return tuple(max(30,min(7200,int(entry.options.get(key,default))))
                 for key,default in (('gps_interval',1200),('battery_interval',1800)))

def security_failure(exc):
    pending=[exc]
    seen=set()
    while pending and len(seen)<20:
        item=pending.pop()
        if not isinstance(item,BaseException) or id(item) in seen:
            continue
        seen.add(id(item))
        if type(item).__name__ in ('AuthRequired','ConfigEntryAuthFailed','SessionExpired',
            'PyiCloudAccountLockedException','PyiCloudAuthRequiredException',
            'PyiCloudFailedLoginException','PyiCloudPasswordException',
            'PyiCloudTrustedDeviceChallengeRequiredException','PyiCloudAcceptTermsException'):
            return True
        for status in (getattr(item,'status',None),getattr(item,'code',None),
                       getattr(getattr(item,'response',None),'status_code',None)):
            if str(status) in ('401','403','421','423','429','450','-900007'):
                return True
        pending.extend((item.__cause__,item.__context__))
        pending.extend(arg for arg in item.args if isinstance(arg,BaseException))
    return False

def pause(hass,entry):
    from homeassistant.components import persistent_notification
    # Persist across HA restarts. Only explicit successful reauthentication clears it.
    if not entry.data.get('security_paused'):
        hass.config_entries.async_update_entry(entry,data={**entry.data,'security_paused':True})
    persistent_notification.async_create(hass,
        'Apple-Anmeldung abgelaufen, Sicherheitsfehler oder Abfragelimit erkannt. '
        'Automatische Abfragen wurden gestoppt. Prüfe dein Apple-Konto und melde dich erst danach manuell erneut an.',
        title='FindMy Live – Apple-Abfragen pausiert',
        notification_id='findmy_live_security_'+entry.entry_id)
