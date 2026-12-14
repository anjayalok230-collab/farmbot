from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import binascii, json

private_key = Ed25519PrivateKey.generate()
public_key = private_key.public_key()

pub_hex = binascii.hexlify(public_key.public_bytes_raw()).decode()
priv_hex = binascii.hexlify(private_key.private_bytes_raw()).decode()

print(f"PUBLIC:  {pub_hex}")
print(f"PRIVATE: {priv_hex}")

with open('keypair.json', 'w') as f:
    json.dump({'public': pub_hex, 'private': priv_hex}, f, indent=2)

print("[+] Saved: keypair.json")