#!/usr/bin/env python3
"""scribd2pdf CLI (Ubuntu) — download com etapa e progresso em tempo real + lista de baixados.

Uso:
    uv run cli.py <url-do-scribd> [pasta-destino] [opções]
    uv run cli.py --list [pasta]      # só lista os arquivos já baixados
"""
import argparse
import shutil
import sys
from pathlib import Path

import scribd2pdf


def human(n):
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{n / 1024:.0f} KB"


def list_downloads(folder: Path):
    files = sorted(folder.glob("*.pdf*"), key=lambda p: p.stat().st_mtime, reverse=True) \
        if folder.is_dir() else []
    if not files:
        print(f"(nenhum PDF em {folder})")
        return
    for p in files:
        print(f"{p.name}\t{human(p.stat().st_size)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url", nargs="?", help="URL do documento no scribd.com")
    ap.add_argument("destino", nargs="?", default=".",
                    help="pasta de destino (ou arquivo .pdf); default: pasta atual")
    ap.add_argument("--lang", default="por+eng")
    ap.add_argument("--max-pages", type=int, default=0)
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--list", action="store_true", help="listar baixados e sair")
    args = ap.parse_args()

    if args.list:
        list_downloads(Path(args.url or args.destino).expanduser())
        return
    if not args.url:
        ap.error("informe a URL (ou use --list [pasta])")

    width = shutil.get_terminal_size((100, 20)).columns
    bar_w = max(20, width - 30)

    def report(msg, frac=None):
        if frac is None:
            print(f"  {msg}", flush=True)
        else:
            filled = round(frac * bar_w)
            print(f"\r[{'#' * filled}{'-' * (bar_w - filled)}] {frac * 100:3.0f}%  {msg}"
                  f"{' ' * 4}"[:width], end="", flush=True)
            if frac >= 1:
                print()

    scribd2pdf.report = report
    try:
        dest = scribd2pdf.download(args.url, args.destino, args.lang,
                                   args.max_pages, args.no_ocr)
        print(f"OK: {dest} ({human(dest.stat().st_size)})")
    except (ValueError, scribd2pdf.MissingDependency, RuntimeError) as exc:
        print(f"\nERRO: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
