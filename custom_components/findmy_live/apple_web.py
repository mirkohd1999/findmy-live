"""Experimental, account-owner-only iCloud web client. All state in RAM.
No third-party Apple packages; no disk cookies; no login bypass or remote erase.
Protocol is unofficial and has not been validated against a live Apple account.
"""
import json
import ssl
import uuid
from http.cookiejar import CookieJar
from urllib.parse import urlsplit, urlencode
from urllib.request import build_opener, HTTPSHandler, HTTPCookieProcessor, HTTPRedirectHandler, ProxyHandler, Request
from urllib.error import HTTPError, URLError
from .apple_srp import Challenge
from time import monotonic

AUTH='https://idmsa.apple.com/appleauth/auth'
SETUP='https://setup.icloud.com/setup/ws/1'
ORIGIN='https://www.icloud.com'
WIDGET='d39ba9916b7251055b22c7f910e2ea796ee65e98b2ddecea8f5dde8d9d1a815d'
MAX_BODY=4*1024*1024

class AppleError(Exception):
    def __init__(self,phase,status=0):
        self.phase,self.status=phase,status
        super().__init__(f'Apple request failed ({phase}, HTTP {status})')

class SessionExpired(AppleError):
    pass

def allowed(url):
    p=urlsplit(url)
    return (p.scheme=='https' and p.port in (None,443) and not p.username and not p.password
            and (p.hostname in ('idmsa.apple.com','setup.icloud.com','www.icloud.com')
                 or bool(p.hostname and p.hostname.endswith('.icloud.com'))))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

class WebSession:
    def __init__(self):
        self.cookies=CookieJar()
        self.http=build_opener(ProxyHandler({}),HTTPSHandler(context=ssl.create_default_context()),HTTPCookieProcessor(self.cookies),NoRedirect())
        self.frame='auth-'+str(uuid.uuid4())
        self.tokens={}
        self.needs_code=False
        self.service=None
        self.dsid=None
        self.context=None
        self.device_ids=set()
        self.family=False
        self.last_recovery=None

    def close(self):
        self.cookies.clear()
        self.tokens.clear()
        self.context=None
        self.device_ids.clear()
        self.service=self.dsid=None
        self.needs_code=False
        self.last_recovery=None

    def request(self,phase,url,method='GET',body=None,accept=(200,),auth=False,parse=True):
        if not allowed(url):
            raise AppleError('unsafe_endpoint')
        headers={'Accept':'application/json, text/plain, */*','User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36','Origin':ORIGIN,'Referer':ORIGIN+'/'}
        if auth:
            headers.update({'X-Apple-Widget-Key':WIDGET,'X-Apple-OAuth-Client-Id':WIDGET,'X-Apple-OAuth-Client-Type':'firstPartyAuth','X-Apple-OAuth-Redirect-URI':ORIGIN,'X-Apple-OAuth-Response-Mode':'web_message','X-Apple-OAuth-Response-Type':'code','X-Apple-OAuth-Require-Grant-Code':'true','X-Apple-OAuth-State':self.frame,'X-Apple-Frame-Id':self.frame,'X-Requested-With':'XMLHttpRequest'})
            for name in ('scnt','X-Apple-ID-Session-Id','X-Apple-Auth-Attributes'):
                if name in self.tokens:
                    headers[name]=self.tokens[name]
        data=None
        if body is not None:
            headers['Content-Type']='application/json'
            data=json.dumps(body).encode()
        req=Request(url,data=data,headers=headers,method=method)
        try:
            response=self.http.open(req,timeout=25)
        except HTTPError as exc:
            response=exc
        except (URLError,TimeoutError,OSError) as exc:
            raise AppleError(phase) from None
        with response:
            status=response.code
            if auth:
                for name in ('scnt','X-Apple-ID-Session-Id','X-Apple-Session-Token','X-Apple-TwoSV-Trust-Token','X-Apple-ID-Account-Country','X-Apple-Auth-Attributes'):
                    value=response.headers.get(name)
                    if value:
                        self.tokens[name]=value
            if status not in accept:
                if phase in ('locations','sound') and status in (401,403,421,450):
                    raise SessionExpired(phase,status)
                raise AppleError(phase,status)
            raw=response.read(MAX_BODY+1)
        if len(raw)>MAX_BODY:
            raise AppleError('response_too_large')
        if not parse or not raw:
            return status,{}
        try:
            result=json.loads(raw)
        except (ValueError,UnicodeError):
            raise AppleError(phase,status) from None
        if not isinstance(result,dict):
            raise AppleError(phase,status)
        return status,result

    def sign_in(self,email,password,family=False):
        self.close()
        self.family=bool(family)
        query=urlencode({'frame_id':self.frame,'iframeId':self.frame,'client_id':WIDGET,'redirect_uri':ORIGIN,'response_type':'code','response_mode':'web_message','state':self.frame,'authVersion':'latest'})
        self.request('authorize',AUTH+'/authorize/signin?'+query,auth=True,parse=False)
        self.request('federate',AUTH+'/federate?isRememberMeEnabled=false','POST',{'accountName':email,'rememberMe':False},auth=True)
        proof=Challenge()
        _,challenge=self.request('srp_init',AUTH+'/signin/init','POST',proof.start(email),auth=True)
        response=proof.complete(email,password,challenge)
        status,_=self.request('srp_complete',AUTH+'/signin/complete?isRememberMeEnabled=false','POST',response,accept=(200,409),auth=True,parse=False)
        self.needs_code=status==409
        if self.needs_code:
            self.request_code()
        else:
            self.account_login()
        return self.needs_code

    def request_code(self):
        if not self.needs_code:
            raise AppleError('no_challenge')
        self.request('send_code',AUTH+'/verify/trusteddevice/securitycode','PUT',auth=True,accept=(200,204),parse=False)

    def verify(self,code):
        if not self.needs_code or len(code)!=6 or not code.isascii() or not code.isdigit():
            raise AppleError('invalid_code')
        self.request('verify_code',AUTH+'/verify/trusteddevice/securitycode','POST',{'securityCode':{'code':code}},auth=True,accept=(200,204),parse=False)
        self.request('trust',AUTH+'/2sv/trust',auth=True,accept=(200,204),parse=False)
        self.needs_code=False
        self.account_login()

    def account_login(self):
        token=self.tokens.get('X-Apple-Session-Token')
        if not token:
            raise AppleError('missing_session_token')
        body={'dsWebAuthToken':token,'accountCountryCode':self.tokens.get('X-Apple-ID-Account-Country',''),'extended_login':True,'trustToken':self.tokens.get('X-Apple-TwoSV-Trust-Token','')}
        _,account=self.request('account_login',SETUP+'/accountLogin','POST',body)
        if account.get('hsaChallengeRequired'):
            raise AppleError('additional_verification_required')
        service=account.get('webservices',{}).get('findme',{}).get('url')
        dsid=account.get('dsInfo',{}).get('dsid')
        if not isinstance(service,str) or not allowed(service) or not dsid:
            raise AppleError('findmy_unavailable')
        self.service=service.rstrip('/')
        self.dsid=str(dsid)
        self.context=None
        self.device_ids.clear()

    def fmip(self,operation,body):
        if not self.service or not self.dsid:
            raise SessionExpired('locations')
        url=self.service+'/fmipservice/client/web/'+operation+'?'+urlencode({'dsid':self.dsid,'clientId':self.frame})
        _,result=self.request('sound' if operation=='playSound' else 'locations',url,'POST',body)
        if result.get('statusCode') not in (None,200,'200'):
            code=result.get('statusCode')
            try:
                code=int(code)
            except (TypeError,ValueError):
                code=0
            raise AppleError('device_service',code)
        return result

    def validate_session(self):
        """Check the existing cookie session without sending a password."""
        if not self.service or not self.dsid or self.needs_code:
            raise SessionExpired('validate')
        _,account=self.request('validate',SETUP+'/validate','POST')
        if account.get('hsaChallengeRequired') or account.get('hsaTrustedBrowser') is False:
            raise SessionExpired('validate')
        dsid=account.get('dsInfo',{}).get('dsid')
        if not dsid or str(dsid)!=self.dsid:
            raise SessionExpired('validate')
        return True

    def locations(self, locate=True):
        # Recover only a missing/invalid Find My context with a still-valid
        # account session. Never retry authentication/security/rate-limit errors.
        try:
            return self._locations(locate)
        except AppleError as exc:
            if exc.phase!='device_service' or exc.status not in (400,409):
                raise
            if self.context is None:
                raise
            now=monotonic()
            if self.last_recovery is not None and now-self.last_recovery<3600:
                raise
            self.last_recovery=now
            self.validate_session()
            self.context=None
            return self._locations(locate)

    def _locations(self, locate=True):
        body={'clientContext':{'appName':'iCloud Find (Web)','appVersion':'2.0','apiVersion':'3.0','deviceListVersion':1,'fmly':self.family,'timezone':'UTC','inactiveTime':0,'shouldLocate':locate,'selectedDevice':'all'}}
        if self.context is not None:
            body['serverContext']=self.context
            body['isUpdatingAllLocations']=locate
        data=self.fmip('refreshClient' if self.context else 'initClient',body)
        self.context=data.get('serverContext',self.context)
        content=data.get('content')
        if not isinstance(content,list):
            raise AppleError('invalid_device_list')
        devices=[item for item in content if isinstance(item,dict) and isinstance(item.get('id'),str)]
        self.device_ids={item['id'] for item in devices}
        return devices

    def ring(self,key):
        if key not in self.device_ids:
            raise AppleError('unknown_device')
        self.fmip('playSound',{'device':key,'subject':'FindMy Live','clientContext':{'fmly':self.family}})
