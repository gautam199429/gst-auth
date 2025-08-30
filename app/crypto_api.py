import requests

ENC_URL = "http://localhost:4000/v1/encryption"
DEC_URL = "http://localhost:4000/v1/decryption"

def encrypt_api(raw: str) -> str | None:
    try:
        r = requests.post(ENC_URL, data={"raw": raw}, timeout=5)
        r.raise_for_status()
        return r.text
    except Exception:
        return None

def decrypt_api(raw: str) -> str | None:
    try:
        r = requests.post(DEC_URL, data={"raw": raw}, timeout=5)
        r.raise_for_status()
        return r.text
    except Exception:
        return None