#!/usr/bin/env python3
"""
ps2enc.py — CLI: encripta ISOs de PS2 pro formato PS2 Classics (PS3), em lote.

Uso:
    python3 ps2enc.py <pasta_ou_iso> [opções]

Opções:
    --dry-run       só mostra o que faria (lê serial + license), SEM encriptar
    --unique-cid    gera um CID único por jogo (padrão: CID padrão compartilhado)

Saída: out/PS2ISO/<JOGO>/ISO.BIN.ENC
Depois copie a pasta 'out/PS2ISO' para /dev_hdd0/PS2ISO/ no PS3.
"""

from __future__ import annotations

import os
import sys

from iso_reader import read_iso_info, IsoError
from license import resolve_license, LicenseError
from encryptor import encrypt_iso, EncryptError

HERE = os.path.dirname(os.path.abspath(__file__))


def find_isos(path: str) -> list[str]:
    if os.path.isfile(path) and path.lower().endswith(".iso"):
        return [path]
    if os.path.isdir(path):
        return [os.path.join(path, n) for n in sorted(os.listdir(path))
                if n.lower().endswith(".iso")]
    return []


def _dry_run(iso: str) -> None:
    info = read_iso_info(iso)
    lic = resolve_license(info.serial, title=info.safe_name)
    print(f"  {os.path.basename(iso)}")
    print(f"      serial : {info.serial}")
    print(f"      CID    : {lic.content_id}")
    print(f"      klic   : {lic.klic_hex}")
    print(f"      saída  : out/PS2ISO/{info.safe_name}/ISO.BIN.ENC")


def main(argv) -> int:
    pos = [a for a in argv[1:] if not a.startswith("-")]
    opts = [a for a in argv[1:] if a.startswith("-")]
    if not pos:
        print(__doc__)
        return 2

    target = pos[0]
    isos = find_isos(target)
    if not isos:
        print(f"nenhuma .iso encontrada em: {target}", file=sys.stderr)
        return 1

    dry = "--dry-run" in opts
    unique = "--unique-cid" in opts

    print(f"{'[DRY-RUN] ' if dry else ''}{len(isos)} ISO(s) em '{target}':\n")
    ok = fail = 0
    for iso in isos:
        try:
            if dry:
                _dry_run(iso)
            else:
                res = encrypt_iso(iso, unique_cid=unique)
                print(f"  ✅ {res.serial}  ->  {os.path.relpath(res.out_enc, HERE)}")
            ok += 1
        except (IsoError, LicenseError, EncryptError) as e:
            print(f"  ❌ {os.path.basename(iso)}: {e}")
            fail += 1

    print(f"\n{ok} ok, {fail} falha(s).")
    if not dry and ok:
        print("\nPróximo passo no PS3:")
        print("  1) copie a pasta  out/PS2ISO  ->  /dev_hdd0/PS2ISO/  (junta com o que já tem)")
        print("  2) abra pelo PS2 Classics Launcher")
        print("  (o RAP padrão que você já tem no exdata cobre esses jogos)")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
