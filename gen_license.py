import json, time, binascii, secrets, random, string
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

with open('keypair.json') as f:
    keys = json.load(f)

priv_key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(keys['private']))

charset = string.ascii_uppercase + string.digits
parts = [''.join(random.choices(charset, k=4)) for _ in range(4)]
license_key = 'CLAO-' + '-'.join(parts)

nonce = secrets.token_hex(16)
t_ms = int(time.time() * 1000)

firmado = {
    "ok": True,
    "license": license_key,
    "nonce": nonce,
    "t": t_ms,
    "expira": -1,
    "discord": None,
    "secreto": None
}

datos_str = json.dumps(firmado, separators=(',', ':'))
firma = priv_key.sign(datos_str.encode('utf-8'))
firma_hex = binascii.hexlify(firma).decode()

licencia = {
    "license": license_key,
    "respuesta": {
        "datos": datos_str,
        "firma": firma_hex
    },
    "secreto": None,
    "visto": t_ms
}

with open('licencia.json', 'w') as f:
    json.dump(licencia, f, indent=4)

print(f"[+] License key: {license_key}")
print(f"[+] Saved: licencia.json")
print(f"[+] Expires: never")