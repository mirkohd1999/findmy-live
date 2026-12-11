"""Experimental SRP-6a for the Apple web protocol. Protocol facts: RFC 5054
Appendix A and public Apple-web protocol descriptions; independently written.
Not an audited cryptographic implementation. No production security claim.
"""
from base64 import b64encode, b64decode
from hashlib import sha256, pbkdf2_hmac
from secrets import randbits

N=int('''
AC6BDB41 324A9A9B F166DE5E 1389582F AF72B665 1987EE07 FC319294
3DB56050 A37329CB B4A099ED 8193E075 7767A13D D52312AB 4B03310D
CD7F48A9 DA04FD50 E8083969 EDB767B0 CF609517 9A163AB3 661A05FB
D5FAAAE8 2918A996 2F0B93B8 55F97993 EC975EEA A80D740A DBF4FF74
7359D041 D5C33EA7 1D281E44 6B14773B CA97B43A 23FB8016 76BD207A
436C6481 F1D2B907 8717461A 5B9D32E6 88F87748 544523B5 24B0D57D
5EA77A27 75D2ECFA 032CFBDB F52FB378 61602790 04E57AE6 AF874E73
03CE5329 9CCC041C 7BC308D8 2A5698F3 A8D0C382 71AE35F8 E9DBFBB6
94B5C803 D89F7AE4 35DE236D 525F5475 9B65E372 FCD68EF2 0FA7111F
9E4AFF73
'''.replace(' ','').replace('\n',''),16)
G=2
WIDTH=256

def raw(n):
    return n.to_bytes(max(1,(n.bit_length()+7)//8),'big')

def pad(n):
    return n.to_bytes(WIDTH,'big')

def digest(*parts):
    h=sha256()
    for part in parts:
        h.update(part)
    return h.digest()

def integer(value):
    return int.from_bytes(value,'big')

def encoded(data):
    return b64encode(data).decode('ascii')

def decode(value, limit):
    if not isinstance(value,str) or len(value)>limit*2:
        raise ValueError('Invalid challenge length')
    data=b64decode(value,validate=True)
    if not data or len(data)>limit:
        raise ValueError('Invalid challenge field')
    return data

def password_key(password,salt,rounds,protocol):
    if type(rounds) is not int or not 1<=rounds<=1_000_000:
        raise ValueError('Invalid KDF iteration count')
    if protocol not in ('s2k','s2k_fo'):
        raise ValueError('Unsupported KDF')
    hashed=digest(password.encode('utf-8'))
    material=hashed if protocol=='s2k' else hashed.hex().encode('ascii')
    return pbkdf2_hmac('sha256',material,salt,rounds,dklen=32)

class Challenge:
    def __init__(self):
        self._secret=randbits(256) or 1
        self.public=pow(G,self._secret,N)

    def start(self,email):
        return {'accountName':email,'a':encoded(raw(self.public)),'protocols':['s2k','s2k_fo']}

    def complete(self,email,password,challenge):
        secret,self._secret=self._secret,None
        if secret is None:
            raise ValueError('Challenge already consumed')
        salt=decode(challenge['salt'],128)
        B=integer(decode(challenge['b'],WIDTH))
        if not 0<B<N:
            raise ValueError('Invalid SRP public value')
        k=integer(digest(pad(N),pad(G)))
        u=integer(digest(pad(self.public),pad(B)))
        if not u:
            raise ValueError('Invalid SRP scrambling parameter')
        key=password_key(password,salt,challenge['iteration'],challenge['protocol'])
        x=integer(digest(salt,digest(b':',key)))
        base=(B-k*pow(G,x,N))%N
        if not base:
            raise ValueError('Invalid SRP shared base')
        S=pow(base,secret+u*x,N)
        K=digest(raw(S))
        xor=bytes(a^b for a,b in zip(digest(raw(N)),digest(pad(G))))
        m1=digest(xor,digest(email.encode('utf-8')),salt,raw(self.public),raw(B),K)
        m2=digest(raw(self.public),m1,K)
        continuation=challenge['c']
        if not isinstance(continuation,str) or len(continuation)>4096:
            raise ValueError('Invalid challenge token')
        return {'accountName':email,'c':continuation,'m1':encoded(m1),'m2':encoded(m2),'rememberMe':False,'trustTokens':[]}
