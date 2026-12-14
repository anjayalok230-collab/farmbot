
> **Prereq:** Python 3.11, Windows 10/11

---

## Overview

ClaoClan dikemas dengan PyInstaller. Kita akan:
1. Extract source dari exe
2. Generate Ed25519 keypair sendiri
3. Patch public key di bytecode
4. Generate `licencia.json` yang valid
5. Repack jadi exe baru

---

## Persiapan

Install semua tools yang dibutuhkan:

```bash
py -3.11 -m pip install pyinstxtractor cryptography numpy opencv-python pillow psutil pyautogui pynput requests shapely pyclipper rapidocr-onnxruntime pyinstaller
```

Semua file kerja taruh di satu folder, contoh `D:\Fun\ClasOfKlein\`.

---

## Step 1 — Extract PyInstaller Package

Wajib pakai Python 3.11, bukan versi lain:

```bash
py -3.11 pyinstxtractor.py ClaoClan.exe
```

Output sukses:
```
[+] Found 644 files in PYZ archive
[+] Successfully extracted pyinstaller archive: ClaoClan.exe
```

File `clashbot.pyc` ada di dalam subfolder PYZ yang ter-extract. Cari dengan:

```powershell
Get-ChildItem -Path ClaoClan.exe_extracted -Recurse -Filter "*.pyc" | Select-Object FullName
```

Catat path lengkap ke `clashbot.pyc` — biasanya di `ClaoClan.exe_extracted\PYZ.pyz_XXXXXXXX_extracted\clashbot.pyc`.

---

## Step 2 — Generate Ed25519 Keypair

Buat file `gen_keypair.py`:

```python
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
```

Jalankan:
```bash
py -3.11 gen_keypair.py
```

Output: file `keypair.json` berisi public dan private key milik kita sendiri.

---

## Step 3 — Patch Public Key di Bytecode

Buat file `patch_pubkey.py`:

```python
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
```

> **Penting:** Ganti `PYZ.pyz_XXXXXXXX_extracted` dengan nama folder UUID yang muncul di Step 1.

Jalankan:
```bash
py -3.11 patch_pubkey.py
```

Output sukses:
```
[+] Replaced di fungsi: <module>
[+] Total replaced: 1
[+] Saved: clashbot_patched.pyc
```

---

## Step 4 — Generate `licencia.json`

Buat file `gen_license.py`:

```python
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
```

Jalankan:
```bash
py -3.11 gen_license.py
```

---

## Step 5 — Repack ke Exe

### 5a — Copy patched bytecode

```bash
copy clashbot_patched.pyc "ClaoClan.exe_extracted\PYZ.pyz_extracted\clashbot.pyc"
copy clashbot_patched.pyc "ClaoClan.exe_extracted\clashbot.pyc"
```

### 5b — Buat `lanzador.py`

Buat file `lanzador.py` di dalam folder `ClaoClan.exe_extracted\`:

```python
"""Punto de entrada del ClaoClan.exe"""
import atexit
import os
import shutil
import sys
import tempfile
import tkinter as tk


def carpeta_programa():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def carpeta_recursos():
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))


DIR = carpeta_programa()
RES = carpeta_recursos()
CONFIG = os.path.join(DIR, 'config.json')
PLANTILLAS = os.path.join(DIR, 'plantillas')


def preparar_carpeta():
    if not os.path.exists(CONFIG):
        shutil.copy(os.path.join(RES, 'config.json'), CONFIG)
    os.makedirs(PLANTILLAS, exist_ok=True)
    for nombre in os.listdir(os.path.join(RES, 'plantillas')):
        destino = os.path.join(PLANTILLAS, nombre)
        if not os.path.exists(destino):
            shutil.copy(os.path.join(RES, 'plantillas', nombre), destino)


sin_key = getattr(sys, 'frozen', False) and not os.path.exists(os.path.join(DIR, 'licencia.json'))

if not sin_key:
    preparar_carpeta()

import clashbot as cb


def usar_carpeta_programa():
    preparar_carpeta()
    cb.BASE = DIR
    cb.CONFIG_PATH = CONFIG
    cb.PLANTILLAS = PLANTILLAS


cb.CARPETA_LICENCIA = DIR
cb.MENU_EXE = os.path.join(RES, 'menu', 'menu_bot.exe')

if sin_key:
    temporal = tempfile.mkdtemp(prefix='claoclan_')
    atexit.register(shutil.rmtree, temporal, True)
    cb.BASE = temporal
    cb.CONFIG_PATH = os.path.join(RES, 'config.json')
    cb.PLANTILLAS = os.path.join(RES, 'plantillas')
    cb.AL_ACTIVAR_LICENCIA = usar_carpeta_programa
else:
    usar_carpeta_programa()

if __name__ == '__main__':
    root = tk.Tk()
    if getattr(sys, 'frozen', False) or ('--tk' not in sys.argv and os.path.exists(cb.MENU_EXE)):
        cb.AppMenu(root)
    else:
        cb.App(root)
    root.mainloop()
```

### 5c — Build exe

Dari dalam folder `ClaoClan.exe_extracted\`:

```bash
cd ClaoClan.exe_extracted

py -3.11 -m PyInstaller --onefile --noconsole lanzador.py --distpath D:\DATA\Lacta\BOT --add-data "plantillas;plantillas" --add-data "config.json;." --add-data "menu;menu" --hidden-import clashbot --collect-data rapidocr_onnxruntime --paths "D:\DATA\Lacta\ClaoClan_1.2\ClaoClan.exe_extracted"
--

py -3.11 -m PyInstaller --onefile --noconsole lanzador.py --distpath D:\Fun\ClaoClan_1.2\Bot --add-data "plantillas;plantillas" --add-data "config.json;." --add-data "menu;menu" --hidden-import clashbot --collect-data rapidocr_onnxruntime --paths "D:\Fun\ClaoClan_1.2\ClaoClan.exe_extracted"

py -3.11 -m PyInstaller --onefile --noconsole lanzador.py ^
  --distpath D:\Fun\ClasOfKlein\dist ^
  --add-data "plantillas;plantillas" ^
  --add-data "config.json;." ^
  --add-data "menu;menu" ^
  --hidden-import clashbot ^
  --paths "D:\Fun\ClasOfKlein\ClaoClan.exe_extracted"
```

Kalau muncul `PermissionError` pada `dist\lanzador.exe`:
```bash
del D:\Fun\ClasOfKlein\dist\lanzador.exe
```
Lalu jalankan ulang perintah build di atas.

---

## Step 6 — Finalisasi

Copy `licencia.json` ke folder `dist\`:

```bash
copy D:\Fun\ClasOfKlein\licencia.json D:\Fun\ClasOfKlein\dist\
```

Struktur folder `dist\` yang benar:
```
dist\
├── lanzador.exe     ← exe hasil build (sudah ter-patch)
└── licencia.json    ← license file yang kita generate
```

Jalankan `lanzador.exe`. Bot harusnya langsung masuk tanpa minta license key.

---

## Troubleshooting

| Error | Solusi |
|---|---|
| `Skipping pyz extraction` | Pakai `py -3.11`, bukan `python` |
| `Total replaced: 0` | Path ke `clashbot.pyc` salah, cek UUID folder |
| `ModuleNotFoundError: clashbot` | Tambah flag `--hidden-import clashbot` dan `--paths` |
| `PermissionError` saat build | `del dist\lanzador.exe` lalu build ulang |
| `No module named 'cryptography'` | `py -3.11 -m pip install cryptography` |
| Muncul "Esa key no existe" | `licencia.json` belum ada di folder yang sama dengan exe |

---

## Catatan Penting

- Jangan share `keypair.json` — private key di sana bisa dipakai untuk sign license apapun
- `licencia.json` yang di-generate berlaku selamanya (`expira: -1`)
- Kalau exe di-update oleh developer, proses ini perlu diulang dari Step 1
