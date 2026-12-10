import hashlib
import hmac
import re
import secrets

def digest(value, salt):
    return hashlib.scrypt(" ".join(value.casefold().split()).encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def seal(value):
    salt = secrets.token_hex(16)
    return [salt,digest(value,salt)]

def verify(value, record):
    return bool(record and hmac.compare_digest(digest(value,record[0]),record[1]))

def redact(value):
    value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[redacted]",value)
    return re.sub(r"(?<!\w)(?:\+?\d[\s().-]*){7,}(?!\w)", "[redacted]",value)
