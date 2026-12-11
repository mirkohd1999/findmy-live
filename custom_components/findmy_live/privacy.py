"""Do not persist Apple passwords or verification codes in HA config entries."""
from copy import deepcopy

def without_passwords(value):
    """Keep the serialized account schema but clear password fields, even nested ones."""
    if isinstance(value, dict):
        return {key: (None if str(key).lower().replace('_','') in {'password','passwordraw','applepassword','passcode','verificationcode','2facode'} else without_passwords(item)) for key,item in value.items()}
    if isinstance(value, list):
        return [without_passwords(item) for item in value]
    return deepcopy(value)

def safe_entry_data(data):
    clean = without_passwords(dict(data))
    for key in ('password','code','verification_code'):
        clean.pop(key,None)
    return clean
