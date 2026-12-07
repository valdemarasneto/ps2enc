#!/usr/bin/env python3
"""
iso_reader.py — lê metadados de uma ISO de PS2 sem montar o disco.

Faz um parse mínimo do sistema de arquivos ISO9660 (só o diretório raiz)
pra achar o SYSTEM.CNF e de lá extrair o serial do jogo (ex.: SLUS-20062).
O serial é a chave que o resto da ferramenta usa pra resolver a license
(klic + CONTENT_ID) e pra nomear a pasta de saída.

Uso avulso (teste):
    python3 iso_reader.py /caminho/jogo.iso
"""

from __future__ import annotations

import os
import re
import struct
import sys
from dataclasses import dataclass

SECTOR = 2048   # bytes por setor numa ISO "user-data" de PS2 (modo padrão)
PVD_LBA = 16    # o Primary Volume Descriptor fica no setor 16


class IsoError(Exception):
    """Falha ao ler ou interpretar a ISO."""


@dataclass
class IsoInfo:
    serial: str       # normalizado, ex.: "SLUS-20062"
    serial_raw: str   # como aparece no BOOT2, ex.: "SLUS_200.62"
    volume_id: str    # rótulo do volume ISO9660
    boot2: str        # linha BOOT2 crua do SYSTEM.CNF
    system_cnf: str   # conteúdo inteiro do SYSTEM.CNF

    @property
    def safe_name(self) -> str:
        """Nome de pasta seguro pra saída (prefere o rótulo do volume)."""
        base = self.volume_id or self.serial
        return re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("_") or self.serial


def _read(f, lba: int, count: int = 1) -> bytes:
    f.seek(lba * SECTOR)
    data = f.read(SECTOR * count)
    if len(data) < SECTOR * count:
        raise IsoError(f"leitura curta no LBA {lba} (arquivo truncado?)")
    return data


def _dir_record(rec: bytes):
    """(nome, lba, tamanho, rec_len) de um registro de diretório ISO9660, ou None."""
    if len(rec) < 33 or rec[0] == 0:
        return None
    ext_lba = struct.unpack_from("<I", rec, 2)[0]    # extent, little-endian
    data_len = struct.unpack_from("<I", rec, 10)[0]
    name_len = rec[32]
    name = rec[33:33 + name_len].decode("ascii", "replace")
    name = name.split(";", 1)[0].upper()             # "SYSTEM.CNF;1" -> "SYSTEM.CNF"
    return name, ext_lba, data_len


def _find_in_root(f, root_lba: int, root_size: int, target: str):
    target = target.upper()
    sectors = (root_size + SECTOR - 1) // SECTOR
    raw = _read(f, root_lba, sectors)
    off = 0
    while off < root_size:
        rec_len = raw[off]
        if rec_len == 0:
            # fim dos registros neste setor: pula o padding até o próximo setor
            off = ((off // SECTOR) + 1) * SECTOR
            continue
        parsed = _dir_record(raw[off:off + rec_len])
        if parsed and parsed[0] == target:
            return parsed[1], parsed[2]   # (lba, tamanho)
        off += rec_len
    return None


def read_iso_info(path: str) -> IsoInfo:
    if not os.path.isfile(path):
        raise IsoError(f"arquivo não encontrado: {path}")

    with open(path, "rb") as f:
        pvd = _read(f, PVD_LBA)
        if pvd[1:6] != b"CD001":
            raise IsoError(
                "não parece ISO9660 em setores de 2048 bytes. "
                "Dumps raw (2352 b/setor) ainda não são suportados."
            )
        if pvd[0] != 1:
            raise IsoError("o descritor no setor 16 não é o Primary Volume Descriptor")

        volume_id = pvd[40:72].decode("ascii", "replace").rstrip(" \x00").strip()

        # registro do diretório raiz: 34 bytes a partir do offset 156 do PVD
        root = pvd[156:156 + 34]
        root_lba = struct.unpack_from("<I", root, 2)[0]
        root_size = struct.unpack_from("<I", root, 10)[0]

        found = _find_in_root(f, root_lba, root_size, "SYSTEM.CNF")
        if not found:
            raise IsoError("SYSTEM.CNF não encontrado na raiz — é uma ISO de PS2?")

        cnf_lba, cnf_size = found
        sectors = (cnf_size + SECTOR - 1) // SECTOR
        system_cnf = _read(f, cnf_lba, sectors)[:cnf_size].decode("ascii", "replace")

    boot2 = ""
    for line in system_cnf.splitlines():
        if line.strip().upper().startswith("BOOT2"):
            boot2 = line.strip()
            break
    if not boot2:
        raise IsoError("sem linha BOOT2 no SYSTEM.CNF")

    # BOOT2 = cdrom0:\SLUS_200.62;1
    m = re.search(r"([A-Za-z]{4}_\d{3}\.\d{2})", boot2)
    serial_raw = m.group(1) if m else ""
    serial = _normalize_serial(serial_raw)

    return IsoInfo(
        serial=serial,
        serial_raw=serial_raw,
        volume_id=volume_id,
        boot2=boot2,
        system_cnf=system_cnf,
    )


def _normalize_serial(raw: str) -> str:
    """SLUS_200.62 -> SLUS-20062"""
    if not raw:
        return ""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw)        # SLUS20062
    m = re.match(r"([A-Za-z]{4})(\d+)", cleaned)
    return f"{m.group(1).upper()}-{m.group(2)}" if m else cleaned


def main(argv) -> int:
    if len(argv) != 2:
        print("uso: python3 iso_reader.py <jogo.iso>", file=sys.stderr)
        return 2
    try:
        info = read_iso_info(argv[1])
    except IsoError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    print(f"Volume : {info.volume_id}")
    print(f"BOOT2  : {info.boot2}")
    print(f"Serial : {info.serial}  (cru: {info.serial_raw})")
    print(f"Pasta  : {info.safe_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
