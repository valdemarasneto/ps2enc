@echo off
REM Compila o engine ps2classic no Windows (MinGW-w64 / MSYS2).
REM Gera o binario em ..\..\bin\ps2classic.exe
REM Requer gcc do MinGW-w64 no PATH (ex.: via MSYS2: pacman -S mingw-w64-x86_64-gcc).
setlocal
cd /d "%~dp0"
set OUT=..\..\bin\ps2classic.exe
echo Compilando ps2classic (gcc / MinGW-w64)...
if not exist ..\..\bin mkdir ..\..\bin
gcc -O2 -w -D_FILE_OFFSET_BITS=64 -DWIN32 ^
  aes.c sha1.c tools.c iso.c ps2classic.c mingw_mmap.c ^
  -o "%OUT%"
if errorlevel 1 (
  echo FALHOU. Confira se o gcc do MinGW-w64 esta no PATH.
  exit /b 1
)
echo OK -^> %OUT%
endlocal
