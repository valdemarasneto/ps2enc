# ps2enc

Ferramenta em Python (macOS/Linux) para encriptar **ISOs de PS2** no formato
**PS2 Classics** do **PlayStation 3** (`ISO.BIN.ENC`), em lote, apontando apenas
uma pasta de ISOs.

A ferramenta lê o serial do jogo direto da ISO, resolve a *license* (klic + content id)
no modo "fake/CFW" e chama a engine `ps2classic` para gerar o `ISO.BIN.ENC` pronto
para ir ao `/dev_hdd0/PS2ISO/` do PS3.

> **Uso legítimo:** destinada a fazer *backup* de jogos que você possui e a homebrew.
> Não distribua ISOs nem arquivos `ISO.BIN.ENC` de jogos com copyright.

## Requisitos

- Python 3.10+
- Um compilador C (clang/gcc) para gerar a engine na primeira vez
- Um PS3 com CFW ou HEN (2.0.2+), console **ativado** (`act.dat`) e o
  **PS2 Classics Launcher** instalado

## Instalação

```bash
git clone <este-repo>
cd ps2enc
bash vendor/ps2classic/build.sh   # compila bin/ps2classic nativo
```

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
