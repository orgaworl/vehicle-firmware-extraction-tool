# ecux

> 中文文档：[README_ZH.md](README_ZH.md)

An automotive ECU firmware container extraction and analysis tool that converts complex firmware formats into Intel HEX `.hex`, Motorola S-record `.s19`, or raw binary `.bin`.

Input types are detected from file headers and content signatures first, falling back to file extensions when needed.

## Supported Formats

| Format | Extensions | Header / Tag | Processing |
| --- | --- | --- | --- |
| VAG/Bosch SGO | `.sgo` | `SGML Object File` | Parse metadata & flash blocks; auto BCB Type1 decode |
| TI MATT / RPRC | `.matt`, `.bin` | `MATT` + `MSTR@0x400` | Parse `MSTR` table & `RPRC` child sections |
| SGM | `.sgm` | `DATENBLOCK` | Strip MIME headers; Base64-decode addressed blocks |
| ODX | `.odx`, `.odx-f` | `FLASHDATA` | Decode `DATA` hex into contiguous layout |
| FRF | `.frf`, `.frf-f` | Decrypted ZIP | Decrypt & unpack ZIP; parse nested ODX/SGM |
| Archives | `.zip`, `.tar`, `.tgz`, `.tar.gz`, `.tbz`, `.tbz2`, `.tar.bz2`, `.txz`, `.tar.xz`, `.7z`, `.rar` | Archive magic | Unpack members; parse nested `.odx`, `.odx-f`, `.sgm` |
| Motorola S-record | `.mot`, `.s19`, `.srec` | `S1`/`S2`/`S3` records | Validate count & checksum; normalize segments |
| Intel HEX | `.hex`, `.ihex` | `:LLAAAATT...` records | Validate checksum; support `02`/`04` extended addresses |
| Raw binary | `.bin`, `.sox`, `.stt`, `.iso`, `.zzz`, `.xsl`, `.txt` | Fallback by suffix | Load raw bytes at base address & convert |

## Installation

- [`uv`](https://github.com/astral-sh/uv)
- Optional: `7z` / `7zz` / `7za`, only required for `.7z` and `.rar` archives

Install globally with `uv tool install`:

```bash
# Install from GitHub
uv tool install git+https://github.com/orgaworl/vehicle-firmware-extraction-tool.git

# Or install from a local clone
uv tool install .
```

For local development:

```bash
uv sync
uv run ecux --help
```

## Usage

```bash
# Extract SGO, defaulting to Intel HEX
ecux firmware/VW/example.sgo

# Specify S19 or BIN output format
ecux firmware/VW/example.sgo --output-format s19
ecux firmware/VW/example.sgo --output-format bin

# Extract SGM
ecux firmware/VW/example.sgm

# Extract ODX with a custom output directory and minimum payload size
ecux firmware/AUDI/example.odx -o extracted/audi_odx
ecux firmware/AUDI/example.odx --odx-min-data-size 0x10

# Extract a TI MATT/RPRC multicore image, auto-detected from .bin header
ecux firmware/TI/LRR2_TI_ARM_0x00000000.bin --output-format hex

# Convert a raw binary image with required --base
ecux firmware/ECU/raw.bin --base 0x00158000 --output-format hex

# Show version or full CLI help
ecux --version
ecux --help
```

## Acknowledgements & License

- `src/ecux/data/frf.key` is sourced from [`VW_Flash`](https://github.com/bri3d/VW_Flash) and used for FRF container decryption.
- Released under the [MIT License](LICENSE).
