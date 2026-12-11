"""Extract only numeric HTTP/service codes; never log response bodies or credentials."""
def classify(exc, fallback):
    name = type(exc).__name__
    statuses, codes = set(), set()
    seen = set()
    pending = [exc]
    while pending and len(seen) < 12:
        item = pending.pop()
        if not isinstance(item, BaseException) or id(item) in seen:
            continue
        seen.add(id(item))
        status = getattr(getattr(item, 'response', None), 'status_code', None)
        if type(status) is int and 100 <= status <= 599:
            statuses.add(status)
        code = getattr(item, 'code', None)
        if type(code) is int and -99999999 <= code <= 99999999:
            codes.add(code)
        elif isinstance(code, str) and len(code) <= 9 and code.lstrip('-').isascii() and code.lstrip('-').isdigit():
            codes.add(int(code))
        pending.extend([item.__cause__, item.__context__])
        pending.extend(arg for arg in item.args if isinstance(arg, BaseException))
    special = {
        'PyiCloudAccountLockedException': 'account_locked',
        'PyiCloudAcceptTermsException': 'accept_terms',
        'PyiCloudTrustedDeviceChallengeRequiredException': 'fresh_code',
        'PyiCloudTrustedDevicePromptException': 'code_delivery',
        'PyiCloudNoTrustedNumberAvailable': 'code_delivery',
        'CodeDeliveryFailed': 'code_delivery',
        'PyiCloudConnectionException': 'cannot_connect',
        'PyiCloudEndpointGoneException': 'service_error',
    }
    key = special.get(name)
    if not key:
        if 429 in statuses or -900007 in codes or any(s >= 500 for s in statuses):
            key = 'service_error'
        elif name == 'PyiCloudPasswordException':
            key = 'invalid_auth'
        elif name == 'PyiCloudFailedLoginException':
            key = 'login_unconfirmed'
        else:
            key = fallback
    return key, name, sorted(statuses), sorted(codes)
