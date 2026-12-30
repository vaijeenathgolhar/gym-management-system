import os, base64, hashlib, hmac, struct, time
from cryptography.fernet import Fernet, MultiFernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models

def cipher():
    keys = [k.strip() for k in os.getenv('FIELD_ENCRYPTION_KEYS','').split(',') if k.strip()]
    if not keys and settings.DEBUG:
        keys = [base64.urlsafe_b64encode(hashlib.sha256(('dev-field:'+settings.SECRET_KEY).encode()).digest())]
    if not keys:
        raise ImproperlyConfigured('FIELD_ENCRYPTION_KEYS required')
    return MultiFernet([Fernet(k) for k in keys])

class EncryptedTextField(models.TextField):
    def from_db_value(self, value, expression, connection):
        return cipher().decrypt(value.encode()).decode() if value else value
    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return cipher().encrypt(value.encode()).decode() if value else value

def totp(secret, counter):
    digest = hmac.new(base64.b32decode(secret), struct.pack('>Q',counter), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return str((struct.unpack('>I',digest[offset:offset+4])[0] & 0x7fffffff)%1000000).zfill(6)

def matching_counter(secret, code, now=None):
    if not isinstance(code,str) or len(code)!=6 or not code.isascii() or not code.isdigit(): return None
    counter = int(time.time() if now is None else now)//30
    return next((c for c in range(max(0,counter-1),counter+2) if hmac.compare_digest(totp(secret,c),code)),None)
