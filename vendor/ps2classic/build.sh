#!/bin/bash
# Compila o engine ps2classic (fonte GPLv3 do flatz / +ps3dev-net) nativo no Mac.
# Gera o binário em ../../bin/ps2classic
set -e
cd "$(dirname "$0")"
OUT="../../bin/ps2classic"
echo "Compilando ps2classic (clang, arm64/x86_64 conforme o Mac)..."
clang -O2 -w -D_FILE_OFFSET_BITS=64 \
  aes.c sha1.c tools.c iso.c ps2classic.c \
  -o "$OUT"
echo "OK -> $OUT"
file "$OUT"
