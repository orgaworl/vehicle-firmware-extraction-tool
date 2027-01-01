#!/usr/bin/env python3
"""Extract vehicle firmware containers for analysis.

Format-specific extraction code lives in sibling modules:
- frf_extract.py
- zip_extract.py
- odx_extract.py
- sgm_extract.py
- raw_extract.py

Shared helpers live in utils.py.
"""
from __future__ import annotations

import logging
from pathlib import Path

import click

from . import __version__
from .frf_extract import extract_frf
from .hex_extract import extract_hex
from .matt_extract import extract_matt
from .mot_extract import extract_mot
from .odx_extract import extract_odx
from .raw_extract import COPY_SUFFIXES, extract_raw
from .sgm_extract import extract_sgm
from .sgo_extract import DEFAULT_BCB_TYPE1_KEYS, extract as extract_sgo
from .utils import detect_firmware_type, safe
from .zip_extract import ARCHIVE_SUFFIXES, extract_zip

LOG = logging.getLogger('ecux')
DEFAULT_FRF_KEY = Path(__file__).resolve().parent / 'data' / 'frf.key'


class ColorFormatter(logging.Formatter):
    COLORS = {
        logging.DEBUG: '\033[37m',
        logging.INFO: '\033[37m',
        logging.WARNING: '\033[33m',
        logging.ERROR: '\033[31m',
        logging.CRITICAL: '\033[31m',
    }
    RESET = '\033[0m'

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        color = self.COLORS.get(record.levelno, self.COLORS[logging.INFO])
        return f'{color}{message}{self.RESET}'


def setup_logging(verbose: bool = False) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(ColorFormatter('%(levelname)s: %(message)s'))
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.DEBUG if verbose else logging.INFO)


def extract_one(path: Path, outdir: Path | None, frf_key: Path, payload_mode: str, bcb_keys: tuple[bytes, ...], odx_min_data_size: int, output_format: str, base_address: int | None) -> Path:
    detected_type = detect_firmware_type(path, frf_key)
    outdir = outdir or Path('extracted') / safe(path.stem)
    outdir.mkdir(parents=True, exist_ok=True)

    if detected_type == '.sgo':
        return extract_sgo(path, outdir, payload_mode, bcb_keys, output_format)
    if detected_type == '.matt':
        extract_matt(path, outdir, output_format)
        return outdir
    if detected_type == '.frf':
        extract_frf(path, outdir, frf_key, odx_min_data_size, output_format)
        return outdir
    if detected_type in ARCHIVE_SUFFIXES:
        extract_zip(path, outdir, odx_min_data_size, output_format)
        return outdir
    if detected_type == '.mot':
        extract_mot(path, outdir, output_format)
        return outdir
    if detected_type == '.hex':
        extract_hex(path, outdir, output_format)
        return outdir
    if detected_type == '.odx':
        extract_odx(path, outdir, odx_min_data_size, output_format)
        return outdir
    if detected_type == '.sgm':
        extract_sgm(path, outdir, output_format)
        return outdir
    if detected_type in COPY_SUFFIXES:
        if base_address is None:
            raise click.ClickException(f'--base is required for raw binary-like input: {path}')
        extract_raw(path, outdir, output_format, base_address)
        return outdir
    raise ValueError(f'unsupported file type {detected_type or path.suffix}')


EPILOG = "\b\n" + r"""Supported input types:
  .sgo                  Split SGO into flash blocks and build a combined image.
  MATT/RPRC             Parse TI multicore MATT containers and RPRC load sections.
  .frf                  Decrypt VAG FRF, unpack ZIP contents, then process nested ODX/SGM.
  .zip/.tar/.7z/.rar    Unpack archive contents, then process nested ODX/SGM.
  .odx/.odx-f           Extract FLASHDATA <DATA> hex payloads to .bin; small DATA entries are skipped by default.
  .mot/.s19/.srec        Parse Motorola S-record text through addressed memory, then write selected output format.
  .hex/.ihex             Parse Intel HEX text through addressed memory, then write selected output format.
  .sgm                  Decode DATENBLOCK base64 segments and build combined image.
  .bin/.sox/.stt/...    Treat raw bytes as --base and write selected output format. --base is required.

""" + "\b\n" + r"""Examples:
  ecux firmware/VW/example.sgo
  ecux firmware/VW/example.sgo --output-format s19
  ecux firmware/ECU/raw.bin --base 0x00158000 --output-format hex
  ecux firmware/VW/example.sgm
  ecux firmware/AUDI/example.odx -o extracted/audi_odx
"""


def parse_int(value: str) -> int:
    try:
        return int(value, 0)
    except ValueError as exc:
        raise click.BadParameter('must be a decimal or 0x-prefixed integer') from exc


def normalize_output_format(value: str) -> str:
    if value == 'mot':
        return 's19'
    return value


@click.command(
    context_settings={'help_option_names': ['-h', '--help']},
    epilog=EPILOG,
)
@click.version_option(version=__version__, prog_name='ecux')
@click.argument('file', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('-o', '--outdir', type=click.Path(file_okay=False, path_type=Path), help='Output directory. Default: extracted/<file_stem>.')
@click.option('--frf-key', type=click.Path(dir_okay=False, path_type=Path), default=DEFAULT_FRF_KEY, show_default='bundled frf.key', help='FRF decryption key file.')
@click.option('--odx-min-data-size', callback=lambda _ctx, _param, value: parse_int(value), default='0x100', show_default=True, metavar='N', help='ODX only. Skip FLASHDATA <DATA> payloads smaller than N bytes.')
@click.option('--payload-mode', type=click.Choice(('auto', 'decoded', 'encoded')), default='auto', show_default=True, help='SGO payload mode.')
@click.option('--bcb-key', default=','.join(key.decode('ascii') for key in DEFAULT_BCB_TYPE1_KEYS), show_default=True, help='Comma-separated BCB Type1 XOR keys to try in order.')
@click.option('--output-format', type=click.Choice(('bin', 'hex', 's19', 'mot')), default='hex', show_default=True, help='Output file format. mot is accepted as an alias of s19.')
@click.option('--base', 'base_address', callback=lambda _ctx, _param, value: parse_int(value) if value is not None else None, metavar='ADDR', help='Required base address for raw binary-like inputs. HEX/S19/MOT inputs keep their embedded addresses.')
@click.option('-v', '--verbose', is_flag=True, help='Enable debug logging.')
def main(file: Path, outdir: Path | None, frf_key: Path, odx_min_data_size: int, payload_mode: str, bcb_key: str, output_format: str, base_address: int | None, verbose: bool) -> None:
    """Extract vehicle ECU firmware containers/artifacts."""
    setup_logging(verbose)
    bcb_keys = tuple(item.encode('latin1') for item in bcb_key.split(',') if item)
    output_format = normalize_output_format(output_format)

    try:
        LOG.info('Extracting %s', file)
        out = extract_one(file, outdir, frf_key, payload_mode, bcb_keys, odx_min_data_size, output_format, base_address)
        LOG.info('Extracted to: %s', out)
    except KeyboardInterrupt:
        LOG.warning('Interrupted by user, stopping now.')
        raise click.exceptions.Exit(130)


if __name__ == '__main__':
    main()
