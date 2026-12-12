"""Manage additions without losing configured, temporarily unavailable devices."""
def selected_devices(data, options):
    return list(dict.fromkeys([*data.get('selected', []), *options.get('added_devices', [])]))

def available_additions(data, options, discovered):
    selected = set(selected_devices(data, options))
    return {key:point for key,point in discovered.items() if key not in selected}

def add_devices(data, options, requested, discovered):
    allowed = available_additions(data, options, discovered)
    if not requested or not set(requested) <= set(allowed):
        raise ValueError('Choose available, not already configured devices')
    result = dict(options)
    result['added_devices'] = list(dict.fromkeys([*options.get('added_devices', []), *requested]))
    return result

def device_inventory(discovered):
    """Only device metadata; never positions, credentials or session tokens."""
    return {key: {'name': str(point.name)[:100], 'kind': str(point.kind)[:100]}
            for key, point in discovered.items()}

def saved_inventory(data, options):
    return {**data.get('device_inventory', {}), **options.get('device_inventory', {})}

def available_inventory(data, options, inventory):
    selected = set(selected_devices(data, options))
    return {key: item for key, item in inventory.items() if key not in selected}
