import marshal, types, json, sys, os

with open('keypair.json') as f:
    keys = json.load(f)

YOUR_PUBKEY = keys['public']
OLD_PUBKEY  = 'fe35fcdc66f57341421967b50964c439f7a59556e4ff8719cf45c68ff4995177'

print(f"[*] Old pubkey: {OLD_PUBKEY[:20]}...")
print(f"[*] New pubkey: {YOUR_PUBKEY[:20]}...")

def patch_constants(code_obj, old_val, new_val, depth=0):
    new_consts = []
    replaced = 0
    for const in code_obj.co_consts:
        if isinstance(const, types.CodeType):
            patched_inner, n = patch_constants(const, old_val, new_val, depth+1)
            new_consts.append(patched_inner)
            replaced += n
        elif const == old_val:
            new_consts.append(new_val)
            replaced += 1
            print(f"{'  '*depth}[+] Replaced di fungsi: {code_obj.co_name}")
        else:
            new_consts.append(const)
    return code_obj.replace(co_consts=tuple(new_consts)), replaced

# Sesuaikan path ini dengan hasil dir di Step 1
pyc_path = os.path.join(
    'ClaoClan.exe_extracted',
    'PYZ.pyz_extracted',   # <-- ganti dengan nama folder UUID lo
    'clashbot.pyc'
)

if not os.path.exists(pyc_path):
    print(f"[!] File tidak ditemukan: {pyc_path}")
    sys.exit(1)

with open(pyc_path, 'rb') as f:
    header = f.read(16)
    code = marshal.loads(f.read())

print(f"[*] Loaded: {pyc_path}")

patched_code, n = patch_constants(code, OLD_PUBKEY, YOUR_PUBKEY)

if n == 0:
    print("[!] WARNING: Tidak ada yang ke-replace!")
    sys.exit(1)

print(f"[+] Total replaced: {n}")

with open('clashbot_patched.pyc', 'wb') as f:
    f.write(header)
    f.write(marshal.dumps(patched_code))

print("[+] Saved: clashbot_patched.pyc")