"""Password hashing (scrypt) and API-key encryption (Fernet = AES-128-CBC + HMAC)."""
import hashlib, hmac, os, base64
from cryptography.fernet import Fernet
def _fernet(): return Fernet(base64.urlsafe_b64encode(hashlib.sha256(('cred:' + os.environ['SESSION_SECRET_KEY']).encode()).digest()))
def encrypt(t): return _fernet().encrypt(t.encode()).decode()
def decrypt(s): return _fernet().decrypt(s.encode()).decode()
def hash_pw(pw):
    s = os.urandom(16); return s.hex() + ':' + hashlib.scrypt(pw.encode(), salt=s, n=16384, r=8, p=1, dklen=64).hex()
def verify_pw(pw, h):
    s, x = h.split(':'); return hmac.compare_digest(bytes.fromhex(x), hashlib.scrypt(pw.encode(), salt=bytes.fromhex(s), n=16384, r=8, p=1, dklen=64))
