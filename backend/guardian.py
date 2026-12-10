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

def password_hash(value, salt):
    return hashlib.scrypt(value.encode("utf-8"), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64*1024*1024).hex()

def seal_password(value):
    salt = secrets.token_hex(16)
    return [salt, password_hash(value, salt)]

def verify_password(value, record):
    salt, expected = record or ("0"*32, "0"*128)
    actual = password_hash(value, salt)
    return hmac.compare_digest(expected, actual) and record is not None
