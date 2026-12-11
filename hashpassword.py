import hashlib

def hash(upass):
    return hashlib.sha256(upass.encode()).hexdigest()