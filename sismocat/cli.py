"""CLI de sismocat: consolidación + eliminación de duplicados de catálogos sísmicos.

Subcomandos:
    consolidate CARPETA -o OUT.csv      ingesta multi-catálogo + homogeneización Mw
    dedup INPUT.csv -o OUT.csv          paso 2.1 (eliminación de duplicados)
    pipeline CARPETA -o OUT.csv         end-to-end: consolidate + dedup

`consolidate` lee todos los CSV crudos por agencia de una carpeta, homogeneiza las
magnitudes a Mw (Scordilis 2006) y filtra (coords/fecha + MW_HOM >= umbral).
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from .duplicates import DedupConfig
from .io import load_catalog
from .pipeline import consolidate, run_dedup


def _report(df, res) -> None:
    n = len(res)
    dup = int(res["g_es_duplica"].sum())
    print(f"Eventos totales : {n}")
    print(f"Duplicados      : {dup}  ({dup/n*100:.1f}%)")
    print(f"Conservados     : {n - dup}  ({(n-dup)/n*100:.1f}%)")
    print(f"Grupos          : {res['g_grupo'].nunique()}")
    if "ES_DUPLICA" in df.columns:
        ref = df["ES_DUPLICA"].astype(bool).to_numpy()
        mine = res["g_es_duplica"].to_numpy()
        agree = float(np.mean(ref == mine)) * 100
        print("\nReferencia (columna ES_DUPLICA del CSV; el CSV es data bruta):")
        print(f"  concordancia evento-a-evento : {agree:.2f}%")
        print(f"  ref duplicados={int(ref.sum())}  míos={int(mine.sum())}")


def _add_dedup_opts(parser) -> None:
    parser.add_argument("--time-window", type=float, default=90.0,
                        help="ventana temporal en s para duplicados (def. 90)")
    parser.add_argument("--space-window", type=float, default=100.0,
                        help="ventana espacial en km (def. 100)")
    parser.add_argument("--mag-window", type=float, default=1.0,
                        help="diferencia máxima de magnitud (def. 1.0)")


def _consolidate_report(raw) -> None:
    print(f"Eventos consolidados : {len(raw)}")
    print(f"Catálogos            : {raw['CAT'].nunique()}")
    src = raw["MW_HOM_SOURCE"].value_counts()
    print("Homogeneización MW_HOM por fuente:")
    for k, v in src.items():
        print(f"  {k:<28} {v}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="sismocat", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("consolidate", help="ingesta multi-catálogo + homogeneización Mw")
    c.add_argument("folder", help="carpeta con los CSV crudos por agencia")
    c.add_argument("-o", "--output", help="CSV consolidado de salida")
    c.add_argument("--mw-min", type=float, default=4.0, help="MW_HOM mínimo (def. 4.0)")
    c.add_argument("--report", action="store_true", help="imprimir resumen")

    d = sub.add_parser("dedup", help="eliminar eventos duplicados (paso 2.1)")
    d.add_argument("input", help="CSV de entrada (catálogo consolidado)")
    d.add_argument("-o", "--output", help="CSV de salida")
    d.add_argument("--keep-all", action="store_true",
                   help="escribir todos los eventos con columnas de diagnóstico")
    d.add_argument("--report", action="store_true", help="imprimir resumen")
    _add_dedup_opts(d)

    pp = sub.add_parser("pipeline", help="end-to-end: consolidate + dedup")
    pp.add_argument("folder", help="carpeta con los CSV crudos por agencia")
    pp.add_argument("-o", "--output", help="CSV final sin duplicados")
    pp.add_argument("--keep-all", action="store_true", help="todos los eventos + columnas g_*")
    pp.add_argument("--mw-min", type=float, default=4.0, help="MW_HOM mínimo (def. 4.0)")
    pp.add_argument("--report", action="store_true", help="imprimir resumen")
    _add_dedup_opts(pp)

    args = p.parse_args(argv)

    if args.cmd == "consolidate":
        raw = consolidate(args.folder, args.mw_min)
        if args.report:
            _consolidate_report(raw)
        if args.output:
            raw.to_csv(args.output, index=False, encoding="utf-8-sig")
            print(f"\nEscrito: {args.output}  ({len(raw)} filas)")

    elif args.cmd == "dedup":
        df = load_catalog(args.input)
        cfg = DedupConfig(time_window_s=args.time_window,
                          space_window_km=args.space_window, mag_window=args.mag_window)
        res = run_dedup(df, cfg)
        if args.report:
            _report(df, res)
        if args.output:
            out = res if args.keep_all else res[~res["g_es_duplica"]]
            out.to_csv(args.output, index=False, encoding="utf-8-sig")
            print(f"\nEscrito: {args.output}  ({len(out)} filas)")

    elif args.cmd == "pipeline":
        raw = consolidate(args.folder, args.mw_min)
        if args.report:
            _consolidate_report(raw)
        cfg = DedupConfig(time_window_s=args.time_window,
                          space_window_km=args.space_window, mag_window=args.mag_window)
        res = run_dedup(raw, cfg)
        if args.report:
            print()
            _report(raw, res)
        if args.output:
            out = res if args.keep_all else res[~res["g_es_duplica"]]
            out.to_csv(args.output, index=False, encoding="utf-8-sig")
            print(f"\nEscrito: {args.output}  ({len(out)} filas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
