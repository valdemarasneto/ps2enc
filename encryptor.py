#!/usr/bin/env python3
"""
encryptor.py — orquestra o engine ps2classic pra gerar o ISO.BIN.ENC.

Junta iso_reader (serial) + license (klic padrão + CID) e chama o binário
nativo bin/ps2classic:

    ps2classic e cex <klic_file> <input.iso> <ISO.BIN.ENC> <nome_real> <CID>

Saída: out/<pasta>/ISO.BIN.ENC — pronta pra ir pro /dev_hdd0/PS2ISO/ do PS3.

Uso avulso:
    python3 encryptor.py <jogo.iso> [--unique-cid]
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass

from iso_reader import read_iso_info, IsoError
from license import resolve_license, LicenseError

HERE = os.path.dirname(os.path.abspath(__file__))
# No Windows a engine é ps2classic.exe; no Mac/Linux é ps2classic
_ENGINE_NAME = "ps2classic.exe" if os.name == "nt" else "ps2classic"
PS2CLASSIC = os.path.join(HERE, "bin", _ENGINE_NAME)
_BUILD_HINT = ("build.bat" if os.name == "nt"
               else "bash vendor/ps2classic/build.sh")
OUT_DIR = os.path.join(HERE, "out", "PS2ISO")   # espelha /dev_hdd0/PS2ISO do PS3


class EncryptError(Exception):
    """Falha na encriptação (engine ausente, ps2classic retornou erro, etc.)."""


@dataclass
class EncryptResult:
    iso: str
    serial: str
    content_id: str
    out_enc: str      # caminho do ISO.BIN.ENC
    out_dir: str      # pasta do jogo (nome pra copiar pro PS3)


def encrypt_iso(iso_path: str, mode: str = "cex", unique_cid: bool = False,
                out_root: str = OUT_DIR) -> EncryptResult:
    if not os.path.isfile(PS2CLASSIC):
        raise EncryptError(
            f"engine não encontrado em {PS2CLASSIC}.\n"
            f"Compile com: {_BUILD_HINT}"
        )
    if not os.access(PS2CLASSIC, os.X_OK):
        raise EncryptError(f"engine sem permissão de execução — rode: chmod +x {PS2CLASSIC}")

    # 1) lê o serial da ISO  2) resolve klic padrão + CID
    info = read_iso_info(iso_path)                      # pode levantar IsoError
    lic = resolve_license(info.serial, title=info.safe_name, unique_cid=unique_cid)

    game_dir = os.path.join(out_root, info.safe_name)
    os.makedirs(game_dir, exist_ok=True)
    out_enc = os.path.join(game_dir, "ISO.BIN.ENC")

    # o ps2classic lê o klic de um ARQUIVO; gravo num temporário com 0600
    kf = tempfile.NamedTemporaryFile(prefix="klic_", delete=False)
    try:
        kf.write(lic.klic)
        kf.flush()
        kf.close()
        os.chmod(kf.name, 0o600)
        cmd = [PS2CLASSIC, "e", mode, kf.name, iso_path, out_enc,
               lic.real_name, lic.content_id]
        proc = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        try:
            os.unlink(kf.name)
        except OSError:
            pass

    if proc.returncode != 0:
        raise EncryptError(
            f"ps2classic falhou (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
        )
    if not os.path.isfile(out_enc) or os.path.getsize(out_enc) == 0:
        raise EncryptError("ps2classic rodou mas não gerou um ISO.BIN.ENC válido")

    return EncryptResult(
        iso=iso_path,
        serial=info.serial,
        content_id=lic.content_id,
        out_enc=out_enc,
        out_dir=game_dir,
    )


def main(argv) -> int:
    if len(argv) < 2:
        print("uso: python3 encryptor.py <jogo.iso> [--unique-cid]", file=sys.stderr)
        return 2
    try:
        res = encrypt_iso(argv[1], unique_cid="--unique-cid" in argv)
    except (IsoError, LicenseError, EncryptError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    print(f"✅ {res.serial}")
    print(f"   CID : {res.content_id}")
    print(f"   ENC : {res.out_enc}")
    print(f"   ->  copie a pasta '{os.path.basename(res.out_dir)}/' para /dev_hdd0/PS2ISO/ no PS3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
