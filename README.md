# ps2enc

Ferramenta em Python (macOS, Linux e Windows) para encriptar **ISOs de PS2** no formato
**PS2 Classics** do **PlayStation 3** (`ISO.BIN.ENC`), em lote, apontando apenas
uma pasta de ISOs.

A ferramenta lê o serial do jogo direto da ISO, resolve a *license* (klic + content id)
no modo "fake/CFW" e chama a engine `ps2classic` para gerar o `ISO.BIN.ENC` pronto
para ir ao `/dev_hdd0/PS2ISO/` do PS3.

> **Uso legítimo:** destinada a fazer *backup* de jogos que você possui e a homebrew.
> Não distribua ISOs nem arquivos `ISO.BIN.ENC` de jogos com copyright.

## Requisitos

- Python 3.10+
- Um compilador C (clang/gcc) para gerar a engine na primeira vez — **no Windows
  não precisa**: o `ps2classic.exe` já vem pré-compilado no repositório (`bin/`)
- Um PS3 com CFW ou HEN (2.0.2+), console **ativado** (`act.dat`) e o
  **PS2 Classics Launcher** instalado

## Instalação

### 1. Pré-requisitos

- **Python 3.10+** — usa só a biblioteca padrão, **não precisa de `pip install`**.
- **Compilador C** (clang ou gcc), só pra gerar a engine na primeira vez:
  - **macOS:** `xcode-select --install` (instala o Command Line Tools, que traz o clang)
  - **Debian/Ubuntu:** `sudo apt install build-essential`
  - **Fedora:** `sudo dnf install clang` &nbsp;·&nbsp; **Arch:** `sudo pacman -S clang`
  - **Windows 10/11:** **não precisa** — o `bin\ps2classic.exe` já vem pronto e
    roda sem DLLs extras (usa a UCRT nativa do Windows). (Pra recompilar:
    [MSYS2](https://www.msys2.org/) + `pacman -S mingw-w64-x86_64-gcc`.)

### 2. Clonar

```bash
git clone https://github.com/valdemarasneto/ps2enc.git
cd ps2enc
```

### 3. Compilar a engine

```bash
bash vendor/ps2classic/build.sh
```

Isso gera `bin/ps2classic` **nativo** da sua máquina (Apple Silicon `arm64`,
Intel `x86_64` ou Linux `x86_64`, conforme o caso).

> **Windows:** pule este passo — o `bin\ps2classic.exe` já vem no repositório.
> Só instale o Python e vá direto pro uso. Pra recompilar o `.exe` (opcional):
> instale o [MSYS2](https://www.msys2.org/), rode `pacman -S mingw-w64-x86_64-gcc`
> e execute `vendor\ps2classic\build.bat` num terminal **MSYS2 MinGW64**.

<details>
<summary>Build manual (equivalente, se preferir não usar o script)</summary>

```bash
cd vendor/ps2classic
clang -O2 -w -D_FILE_OFFSET_BITS=64 \
  aes.c sha1.c tools.c iso.c ps2classic.c \
  -o ../../bin/ps2classic
```

- Com **gcc**: troque `clang` por `gcc` (as flags são iguais).
- Em sistema **32-bit**: adicione `-D_LARGEFILE64_SOURCE` (necessário pra ISOs > 2 GB).
- `mingw_mmap.c` **só** entra em builds Windows/MinGW — no macOS/Linux é ignorado.
</details>

### 4. Verificar

```bash
file bin/ps2classic                         # deve mostrar um executável nativo
python3 ps2enc.py --dry-run "/caminho/Jogo.iso"   # lê o serial, sem encriptar
```

<details>
<summary>Problemas comuns</summary>

- **`permission denied`** ao rodar a engine → `chmod +x bin/ps2classic`
- **`command not found: clang`** → instale o compilador (passo 1)
- **macOS: "cannot be opened because the developer cannot be verified"** (se usou um
  binário pronto em vez de compilar) → compile localmente, ou libere com
  `xattr -d com.apple.quarantine bin/ps2classic`
- **ISO não reconhecida / serial vazio** → confirme que é uma ISO de PS2 válida
  (a ferramenta lê `SYSTEM.CNF` → `BOOT2` dentro da ISO)
- **Windows: SmartScreen/antivírus barra o `ps2classic.exe`** → é binário
  open-source sem assinatura; libere manualmente ou recompile com o `build.bat`
</details>

## Uso

```bash
# Ver o que faria, sem encriptar (lê serial + license)
python3 ps2enc.py "/caminho/Jogo (USA).iso" --dry-run

# Encriptar uma ISO
python3 ps2enc.py "/caminho/Jogo (USA).iso"

# Encriptar uma pasta inteira de ISOs
python3 ps2enc.py /caminho/da/pasta
```

A saída vai para `out/PS2ISO/<JOGO>/ISO.BIN.ENC`.

No **Windows** use `python` no lugar de `python3` (e caminhos com `\`):

```bat
python ps2enc.py "C:\Users\voce\Downloads\Jogo (USA).iso"
```

### No PS3

1. Copie a pasta `out/PS2ISO/` para `/dev_hdd0/PS2ISO/` (junta com o que já existe).
2. Instale **uma vez** o RAP padrão no `exdata` (no HEN: `usb000/exdata/`). Um único
   RAP cobre **todos** os jogos gerados assim, porque o klic é compartilhado.
3. Abra pelo **PS2 Classics Launcher**.

## Como funciona

| Módulo          | Papel                                                                 |
|-----------------|-----------------------------------------------------------------------|
| `iso_reader.py` | Lê o serial do jogo da ISO (ISO9660 → `SYSTEM.CNF` → `BOOT2`)          |
| `license.py`    | Resolve klic + content id padrão (modo fake/CFW), nunca inventa klic   |
| `encryptor.py`  | Orquestra a engine `ps2classic` e grava o `ISO.BIN.ENC`               |
| `ps2enc.py`     | CLI em lote                                                            |

O trio padrão documentado (content id + klic + rap) fica em `data/fake_cfw.json`.

## Licença

**GPLv3** (veja [`LICENSE`](LICENSE)).

A engine em `vendor/ps2classic/` é código de terceiros sob GPLv3
(algoritmos de decrypt por **flatz**; port C baseado em
[PS2Classics-for-Linux](https://github.com/alex-dev404/PS2Classics-for-Linux)).
Por usar esse código, o projeto inteiro é distribuído sob GPLv3.
