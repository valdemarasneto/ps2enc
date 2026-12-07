#!/usr/bin/env python3
"""
license.py — resolve a "license" de um jogo no modo FAKE / CFW.

No fake/CFW a license NÃO é por jogo. O PS2 Classics usa um *klicensee
padrão* (16 bytes, o mesmo pra todos os jogos feitos com o toolchain) e um
CONTENT_ID padrão. No PS3 você instala UMA vez o RAP padrão correspondente e
ele cobre todos os ISO.BIN.ENC gerados assim.

Então o trabalho deste módulo é simples e honesto:
  - carregar o klicensee padrão (arquivo de 16 bytes)
  - devolver o CONTENT_ID (padrão, ou um derivado do serial se você quiser)
  - devolver o "nome real" que vai dentro do ISO.BIN.ENC

O klicensee padrão vem do engine ps2classic / do seu RAP padrão — a gente
preenche keys/standard.klic no passo do encryptor. Enquanto ele não existir,
este módulo AVISA em vez de gerar algo que daria tela preta.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, "data", "fake_cfw.json")


class LicenseError(Exception):
    """Falha ao montar a license (klic ausente, CID inválido, etc.)."""


@dataclass
class License:
    content_id: str   # 36 chars, ex.: UP0001-PS2U10000_00-0000000000000000
    klic: bytes       # 16 bytes — o klicensee padrão
    real_name: str    # nome amigável embutido no ISO.BIN.ENC
    mode: str = "fake-cfw"

    @property
    def klic_hex(self) -> str:
        return self.klic.hex().upper()


def _load_profile() -> dict:
    if not os.path.isfile(PROFILE):
        raise LicenseError(f"perfil não encontrado: {PROFILE}")
    with open(PROFILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _validate_cid(cid: str) -> str:
    # AAAABB-TTTTTTTTT_NN-XXXXXXXXXXXXXXXX  (36 chars)
    if not re.fullmatch(r"[A-Z0-9]{6}-[A-Z0-9]{9}_\d{2}-[A-Za-z0-9]{16}", cid):
        raise LicenseError(f"CONTENT_ID fora do formato (36 chars): {cid!r}")
    return cid


def resolve_license(serial: str, title: str = "", unique_cid: bool = False) -> License:
    """Monta a License pra um jogo a partir do serial (ex.: 'SLUS-20347')."""
    prof = _load_profile()

    # klicensee padrão (16 bytes), sempre de um arquivo — nunca inventado aqui
    klic_file = os.path.join(HERE, prof["klic_file"])
    if not os.path.isfile(klic_file):
        raise LicenseError(
            f"klicensee padrão ausente em '{prof['klic_file']}'.\n"
            "Ele é preenchido no passo do encryptor (a partir do engine "
            "ps2classic / do seu RAP padrão). Sem ele, o jogo daria tela preta."
        )
    with open(klic_file, "rb") as f:
        klic = f.read()
    if len(klic) != 16:
        raise LicenseError(f"klicensee precisa ter 16 bytes, tem {len(klic)}")

    cid = prof["content_id"]
    if unique_cid:
        # Mantém o label e o title-id padrão (pra o RAP padrão continuar valendo)
        # e só troca o sufixo de 16 chars por algo derivado do serial.
        suffix = re.sub(r"[^A-Za-z0-9]", "", serial).ljust(16, "0")[:16]
        head = cid.rsplit("-", 1)[0]
        cid = f"{head}-{suffix}"
    cid = _validate_cid(cid)

    real_name = (title or serial or "PS2 GAME").strip()[:0x80]
    return License(content_id=cid, klic=klic, real_name=real_name)


def main(argv) -> int:
    serial = next((a for a in argv[1:] if not a.startswith("-")), "SLUS-20347")
    unique = "--unique" in argv
    try:
        lic = resolve_license(serial, unique_cid=unique)
    except LicenseError as e:
        print(f"[esperado neste estágio — ainda sem o klic padrão]\n{e}")
        return 0
    print(f"mode       : {lic.mode}")
    print(f"content_id : {lic.content_id}")
    print(f"klic       : {lic.klic_hex}")
    print(f"real_name  : {lic.real_name}")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv))
