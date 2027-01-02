#!/usr/bin/env python3
"""Consolida escalares exportados por opp_scavetool (CSV-R) a tablas limpias e informes.

Uso:
  python3 consolidar_csv.py --mode sweep --input raw.csv --output ../results/datos/sim_fig6_r5000.csv
  python3 consolidar_csv.py --mode tests --input raw_tests.csv --output ../results/datos/sim_tests_t1_t4.csv --report ../results/informes/tests_omnetpp.md
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

csv.field_size_limit(min(sys.maxsize, 200_000_000))

# Cuantiles bilaterales t_{0.975, df} de la distribucion t de Student (IC 95 %)
T_CRIT_95: dict[int, float] = {
    1: 12.706205,
    2: 4.302653,
    3: 3.182446,
    4: 2.776445,
    5: 2.570582,
    6: 2.446912,
    7: 2.364624,
    8: 2.306004,
    9: 2.262157,
    10: 2.228139,
    11: 2.200985,
    12: 2.178813,
    13: 2.160369,
    14: 2.144787,
    15: 2.131450,
    16: 2.119905,
    17: 2.109816,
    18: 2.100922,
    19: 2.093024,
    20: 2.085963,
    21: 2.079614,
    22: 2.073873,
    23: 2.068658,
    24: 2.063899,
    25: 2.059539,
    26: 2.055529,
    27: 2.051831,
    28: 2.048407,
    29: 2.045230,
    30: 2.042272,
}

# Tiempos base exactos (SI) para el calculo de utilizacion fisica por flujo
MEAN_KERNEL_TIME_S = 2.65e-6
MEAN_RULE_TIME_S = 0.05e-6

REQUIRED_SCALARS = (
    "dropRate:mean",
    "cpuUtil:timeavg",
    "systemOccupancy:timeavg",
    "endToEndDelay:mean",
    "endToEndDelay:count",
    "normalPackets:count",
    "measurementDuration",
)

# Referencias analiticas exactas de results/informes/tests_analitico.md
T1_REFS: list[tuple[float, float, dict[str, float]]] = [
    (
        0.5,
        188.679245283,
        {
            "gammaKpps": 188.587,
            "pLossPct": 0.0489,
            "uUtilPct": 49.98,
            "wMs": 0.005274,
            "kBar": 0.9946,
        },
    ),
    (
        0.9,
        339.622641509,
        {
            "gammaKpps": 322.365,
            "pLossPct": 5.0814,
            "uUtilPct": 85.43,
            "wMs": 0.012313,
            "kBar": 3.9694,
        },
    ),
    (
        1.2,
        452.830188679,
        {
            "gammaKpps": 365.621,
            "pLossPct": 19.2586,
            "uUtilPct": 96.89,
            "wMs": 0.018354,
            "kBar": 6.7107,
        },
    ),
]

T2_REF: dict[str, float] = {
    "gammaKpps": 78.431,
    "pLossPct": 0.0,
    "uUtilPct": 60.00,
    "wMs": 0.014100,
    "kBar": 1.1059,
}

T3_REF: dict[str, float] = {
    "gammaKpps": 3.9580,
    "pLossPct": 80.2098,
    "uUtilPct": 100.00,
    "wMs": 129.3065,
    "kBar": 511.8008,
}


def t_critical_95(df: int) -> float:
    if df <= 0:
        return 0.0
    return T_CRIT_95.get(df, 1.959964)


def mean_and_ic95(values: list[float]) -> tuple[float, float]:
    n = len(values)
    if n == 0:
        return (math.nan, math.nan)
    mean_val = statistics.fmean(values)
    if n < 2:
        return (mean_val, 0.0)
    stdev_val = statistics.stdev(values)
    ic_val = t_critical_95(n - 1) * stdev_val / math.sqrt(n)
    return (mean_val, ic_val)


def parse_float(val: str | None, default: float | None = None) -> float | None:
    if val is None:
        return default
    s = val.strip()
    if not s:
        return default
    return float(s)


def parse_int(val: str | None, default: int | None = None) -> int | None:
    f = parse_float(val, None)
    if f is None:
        return default
    return int(round(f))


def parse_bool_str(val: str | None) -> bool | None:
    if val is None:
        return None
    s = val.strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    return None


def parse_scavetool_csvr(input_paths: list[Path]) -> list[dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "runattr": {},
            "itervar": {},
            "config": {},
            "scalars": {},
        }
    )

    for path in input_paths:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            expected = {"run", "type", "module", "name", "attrname", "attrvalue", "value"}
            if reader.fieldnames is None or not expected.issubset(set(reader.fieldnames)):
                raise ValueError(
                    f"Formato CSV-R inesperado en {path}: cabeceras={reader.fieldnames}"
                )
            for row in reader:
                run_id = row["run"]
                rtype = row["type"]
                entry = runs[run_id]
                if rtype == "runattr":
                    entry["runattr"][row["attrname"]] = row["attrvalue"]
                elif rtype == "itervar":
                    entry["itervar"][row["attrname"]] = row["attrvalue"]
                elif rtype == "config":
                    entry["config"][row["attrname"]] = row["attrvalue"]
                elif rtype == "scalar":
                    sname = row["name"]
                    val_str = row["value"]
                    if val_str != "":
                        entry["scalars"][sname] = float(val_str)

    records: list[dict[str, Any]] = []
    for run_id, data in runs.items():
        scalars = data["scalars"]
        if not scalars:
            continue
        missing = [s for s in REQUIRED_SCALARS if s not in scalars]
        if missing:
            raise ValueError(f"Run '{run_id}' incompleto; faltan escalares: {missing}")

        t_meas = scalars["measurementDuration"]
        if t_meas <= 0.0:
            raise ValueError(f"Run '{run_id}' tiene measurementDuration={t_meas} <= 0")

        runattr = data["runattr"]
        itervar = data["itervar"]
        cfg = data["config"]

        configname = runattr.get("configname", "")
        repetition = parse_int(runattr.get("repetition"), 0) or 0
        num_flows = parse_int(cfg.get("*.numFlows"), 1) or 1
        k_cap = parse_int(cfg.get("*.firewall.K"), 512) or 512

        total_pkts = scalars["endToEndDelay:count"]
        normal_pkts = scalars["normalPackets:count"]
        dos_pkts = max(0.0, total_pkts - normal_pkts)
        w_s = scalars["endToEndDelay:mean"]
        k_bar = scalars["systemOccupancy:timeavg"]
        p_loss_pct = scalars["dropRate:mean"] * 100.0
        u_util_pct = scalars["cpuUtil:timeavg"] * 100.0

        gamma_total_kpps = total_pkts / (1000.0 * t_meas)
        gamma_normal_kpps = normal_pkts / (1000.0 * t_meas)
        gamma_dos_kpps = dos_pkts / (1000.0 * t_meas)
        w_ms = w_s * 1000.0

        little_k = gamma_total_kpps * 1000.0 * w_s
        little_diff_rel = abs(k_bar - little_k) / k_bar if k_bar > 0.0 else 0.0

        # Parametros por flujo (cuando existen)
        lam0 = parse_float(cfg.get("*.generador[0].lambdaKpps"), 0.0) or 0.0
        lam1 = parse_float(cfg.get("*.generador[1].lambdaKpps"), 0.0) or 0.0
        m0 = parse_int(cfg.get("*.generador[0].targetRule"), 0) or 0
        m1 = parse_int(cfg.get("*.generador[1].targetRule"), 0) or 0

        if num_flows >= 2:
            lam_hat = lam0 + lam1
            u_norm_fis = gamma_normal_kpps * 1000.0 * (MEAN_KERNEL_TIME_S + m0 * MEAN_RULE_TIME_S) * 100.0
            u_dos_fis = gamma_dos_kpps * 1000.0 * (MEAN_KERNEL_TIME_S + m1 * MEAN_RULE_TIME_S) * 100.0
            u_norm_salah = u_util_pct * (lam0 / lam_hat) if lam_hat > 0.0 else 0.0
            u_dos_salah = u_util_pct * (lam1 / lam_hat) if lam_hat > 0.0 else 0.0
        else:
            u_norm_fis = math.nan
            u_dos_fis = math.nan
            u_norm_salah = math.nan
            u_dos_salah = math.nan

        records.append(
            {
                "run_id": run_id,
                "config": configname,
                "repetition": repetition,
                "numFlows": num_flows,
                "K": k_cap,
                "itervar": itervar,
                "lam0": lam0,
                "lam1": lam1,
                "m0": m0,
                "m1": m1,
                "measurementDuration": t_meas,
                "gammaTotalKpps": gamma_total_kpps,
                "gammaNormalKpps": gamma_normal_kpps,
                "gammaDosKpps": gamma_dos_kpps,
                "pLossPct": p_loss_pct,
                "uUtilPct": u_util_pct,
                "wMs": w_ms,
                "kBar": k_bar,
                "littleK": little_k,
                "littleDiffRel": little_diff_rel,
                "uNormalFisicaPct": u_norm_fis,
                "uDosFisicaPct": u_dos_fis,
                "uNormalSalahPct": u_norm_salah,
                "uDosSalahPct": u_dos_salah,
            }
        )

    if not records:
        raise ValueError(f"No se encontraron runs con escalares en {[str(p) for p in input_paths]}")
    return records


def fmt_num(val: float, digits: int = 6) -> str:
    if val is None or math.isnan(val):
        return ""
    return f"{val:.{digits}f}"


def fmt_opt_float(val: float | None, digits: int = 4) -> str:
    if val is None or math.isnan(val):
        return ""
    return f"{val:.{digits}f}"


def run_mode_sweep(input_paths: list[Path], output_path: Path) -> None:
    records = parse_scavetool_csvr(input_paths)
    groups: dict[tuple[str, int, float], dict[str, Any]] = {}

    for rec in records:
        cfg_name = rec["config"]
        iv = rec["itervar"]
        if cfg_name.startswith("Verif_CTMC_R"):
            regla_obj = int(cfg_name.split("Verif_CTMC_R", 1)[1])
            lam_hat = parse_float(iv.get("lambdaHat"), rec["lam0"])
            m_bar = parse_int(iv.get("Mbar"), rec["m0"])
            lam_ataque = (lam_hat - 10.0) if lam_hat is not None else 0.0
        elif rec["numFlows"] >= 2:
            regla_obj = rec["m1"]
            lam_ataque = parse_float(iv.get("lambdaAtaque"), rec["lam1"]) or 0.0
            lam_hat = 10.0 + lam_ataque
            m_bar = None
        else:
            regla_obj = rec["m0"]
            lam_ataque = parse_float(iv.get("lambda"), rec["lam0"]) or 0.0
            lam_hat = lam_ataque
            m_bar = rec["m0"]

        key = (cfg_name, regla_obj, round(lam_ataque, 6))
        if key not in groups:
            groups[key] = {
                "config": cfg_name,
                "reglaObjetivo": regla_obj,
                "lambdaAtaqueKpps": lam_ataque,
                "lambdaHatKpps": lam_hat,
                "Mbar": m_bar,
                "rows": [],
            }
        groups[key]["rows"].append(rec)

    ordered_keys = sorted(groups.keys(), key=lambda k: (k[0], k[1], k[2]))
    fieldnames = [
        "config",
        "reglaObjetivo",
        "lambdaAtaqueKpps",
        "lambdaHatKpps",
        "Mbar",
        "nReplicas",
        "gammaMediaKpps",
        "gammaIC95Kpps",
        "gammaNormalMediaKpps",
        "gammaNormalIC95Kpps",
        "gammaDosMediaKpps",
        "gammaDosIC95Kpps",
        "pLossMediaPct",
        "pLossIC95Pct",
        "wMediaMs",
        "wIC95Ms",
        "cpuMediaPct",
        "cpuIC95Pct",
        "uNormalFisicaMediaPct",
        "uDosFisicaMediaPct",
        "uNormalSalahMediaPct",
        "uDosSalahMediaPct",
        "kBarMedia",
        "kBarIC95",
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for key in ordered_keys:
            g = groups[key]
            rows = g["rows"]
            g_tot_m, g_tot_ic = mean_and_ic95([r["gammaTotalKpps"] for r in rows])
            g_n_m, g_n_ic = mean_and_ic95([r["gammaNormalKpps"] for r in rows])
            g_d_m, g_d_ic = mean_and_ic95([r["gammaDosKpps"] for r in rows])
            pl_m, pl_ic = mean_and_ic95([r["pLossPct"] for r in rows])
            w_m, w_ic = mean_and_ic95([r["wMs"] for r in rows])
            u_m, u_ic = mean_and_ic95([r["uUtilPct"] for r in rows])
            k_m, k_ic = mean_and_ic95([r["kBar"] for r in rows])

            un_fis = [r["uNormalFisicaPct"] for r in rows if not math.isnan(r["uNormalFisicaPct"])]
            ud_fis = [r["uDosFisicaPct"] for r in rows if not math.isnan(r["uDosFisicaPct"])]
            un_sal = [r["uNormalSalahPct"] for r in rows if not math.isnan(r["uNormalSalahPct"])]
            ud_sal = [r["uDosSalahPct"] for r in rows if not math.isnan(r["uDosSalahPct"])]

            writer.writerow(
                {
                    "config": g["config"],
                    "reglaObjetivo": g["reglaObjetivo"],
                    "lambdaAtaqueKpps": fmt_num(g["lambdaAtaqueKpps"], 4),
                    "lambdaHatKpps": fmt_opt_float(g["lambdaHatKpps"], 4),
                    "Mbar": "" if g["Mbar"] is None else str(g["Mbar"]),
                    "nReplicas": len(rows),
                    "gammaMediaKpps": fmt_num(g_tot_m, 6),
                    "gammaIC95Kpps": fmt_num(g_tot_ic, 6),
                    "gammaNormalMediaKpps": fmt_num(g_n_m, 6),
                    "gammaNormalIC95Kpps": fmt_num(g_n_ic, 6),
                    "gammaDosMediaKpps": fmt_num(g_d_m, 6),
                    "gammaDosIC95Kpps": fmt_num(g_d_ic, 6),
                    "pLossMediaPct": fmt_num(pl_m, 6),
                    "pLossIC95Pct": fmt_num(pl_ic, 6),
                    "wMediaMs": fmt_num(w_m, 6),
                    "wIC95Ms": fmt_num(w_ic, 6),
                    "cpuMediaPct": fmt_num(u_m, 6),
                    "cpuIC95Pct": fmt_num(u_ic, 6),
                    "uNormalFisicaMediaPct": fmt_num(statistics.fmean(un_fis), 6) if un_fis else "",
                    "uDosFisicaMediaPct": fmt_num(statistics.fmean(ud_fis), 6) if ud_fis else "",
                    "uNormalSalahMediaPct": fmt_num(statistics.fmean(un_sal), 6) if un_sal else "",
                    "uDosSalahMediaPct": fmt_num(statistics.fmean(ud_sal), 6) if ud_sal else "",
                    "kBarMedia": fmt_num(k_m, 6),
                    "kBarIC95": fmt_num(k_ic, 6),
                }
            )


def check_metric_vs_ref(
    mean_val: float, ic95: float, ref_val: float, is_pct: bool = False
) -> dict[str, Any]:
    abs_err = abs(mean_val - ref_val)
    in_ci = abs_err <= ic95
    if abs(ref_val) < 1e-12:
        rel_err_pct = 0.0 if abs_err < 1e-12 else math.inf
        ok = in_ci or (abs_err < 0.05 if is_pct else abs_err < 1e-6)
    else:
        rel_err_pct = (abs_err / abs(ref_val)) * 100.0
        ok = in_ci or (rel_err_pct < 1.5) or (is_pct and abs_err < 0.05)
    return {
        "mean": mean_val,
        "ic95": ic95,
        "ref": ref_val,
        "absErr": abs_err,
        "relErrPct": rel_err_pct,
        "inCI": in_ci,
        "ok": ok,
    }


def fmt_rel_err(val: float) -> str:
    if math.isinf(val) or math.isnan(val):
        return "—"
    return f"{val:.3f}%"


def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"nReplicas": len(rows)}
    for key, src in (
        ("gammaKpps", "gammaTotalKpps"),
        ("pLossPct", "pLossPct"),
        ("uUtilPct", "uUtilPct"),
        ("wMs", "wMs"),
        ("kBar", "kBar"),
        ("littleDiffRel", "littleDiffRel"),
    ):
        m, ic = mean_and_ic95([r[src] for r in rows])
        out[f"{key}_mean"] = m
        out[f"{key}_ic95"] = ic
    return out


def match_t1_ref(lam: float) -> tuple[float, float, dict[str, float]]:
    return min(T1_REFS, key=lambda item: abs(item[1] - lam))


def run_mode_tests(input_paths: list[Path], output_path: Path, report_path: Path) -> None:
    records = parse_scavetool_csvr(input_paths)
    by_cfg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_cfg[rec["config"]].append(rec)

    csv_rows: list[dict[str, Any]] = []
    t1_results: list[dict[str, Any]] = []
    t2_result: dict[str, Any] | None = None
    t3_result: dict[str, Any] | None = None
    t4_results: dict[bool, dict[str, Any]] = {}

    # T1: Test_T1_MM1K
    t1_groups: dict[float, list[dict[str, Any]]] = defaultdict(list)
    for rec in by_cfg.get("Test_T1_MM1K", []):
        lam = parse_float(rec["itervar"].get("lambda"), rec["lam0"]) or rec["lam0"]
        t1_groups[round(lam, 6)].append(rec)

    for lam in sorted(t1_groups.keys()):
        rho, _, refs = match_t1_ref(lam)
        stats = summarize_group(t1_groups[lam])
        checks = {
            "gammaKpps": check_metric_vs_ref(stats["gammaKpps_mean"], stats["gammaKpps_ic95"], refs["gammaKpps"]),
            "pLossPct": check_metric_vs_ref(stats["pLossPct_mean"], stats["pLossPct_ic95"], refs["pLossPct"], is_pct=True),
            "uUtilPct": check_metric_vs_ref(stats["uUtilPct_mean"], stats["uUtilPct_ic95"], refs["uUtilPct"], is_pct=True),
            "wMs": check_metric_vs_ref(stats["wMs_mean"], stats["wMs_ic95"], refs["wMs"]),
            "kBar": check_metric_vs_ref(stats["kBar_mean"], stats["kBar_ic95"], refs["kBar"]),
        }
        passed = all(c["ok"] for c in checks.values())
        t1_results.append(
            {
                "rho": rho,
                "lambdaKpps": lam,
                "stats": stats,
                "checks": checks,
                "passed": passed,
            }
        )
        csv_rows.append(
            {
                "test": "T1_MM1K",
                "escenario": f"rho={rho:.1f}",
                "K": 10,
                "M": 0,
                "lambdaKpps": fmt_num(lam, 6),
                "erlang": "true",
                "nReplicas": stats["nReplicas"],
                "gammaMediaKpps": fmt_num(stats["gammaKpps_mean"], 6),
                "gammaIC95Kpps": fmt_num(stats["gammaKpps_ic95"], 6),
                "pLossMediaPct": fmt_num(stats["pLossPct_mean"], 6),
                "pLossIC95Pct": fmt_num(stats["pLossPct_ic95"], 6),
                "uUtilMediaPct": fmt_num(stats["uUtilPct_mean"], 6),
                "uUtilIC95Pct": fmt_num(stats["uUtilPct_ic95"], 6),
                "wMediaMs": fmt_num(stats["wMs_mean"], 6),
                "wIC95Ms": fmt_num(stats["wMs_ic95"], 6),
                "kBarMedia": fmt_num(stats["kBar_mean"], 6),
                "kBarIC95": fmt_num(stats["kBar_ic95"], 6),
                "littleDiffRelPct": fmt_num(stats["littleDiffRel_mean"] * 100.0, 4),
                "estado": "PASS" if passed else "FAIL",
            }
        )

    # T2: Test_T2_MG1
    if by_cfg.get("Test_T2_MG1"):
        rows = by_cfg["Test_T2_MG1"]
        lam = rows[0]["lam0"]
        stats = summarize_group(rows)
        checks = {
            "gammaKpps": check_metric_vs_ref(stats["gammaKpps_mean"], stats["gammaKpps_ic95"], T2_REF["gammaKpps"]),
            "pLossPct": check_metric_vs_ref(stats["pLossPct_mean"], stats["pLossPct_ic95"], T2_REF["pLossPct"], is_pct=True),
            "uUtilPct": check_metric_vs_ref(stats["uUtilPct_mean"], stats["uUtilPct_ic95"], T2_REF["uUtilPct"], is_pct=True),
            "wMs": check_metric_vs_ref(stats["wMs_mean"], stats["wMs_ic95"], T2_REF["wMs"]),
            "kBar": check_metric_vs_ref(stats["kBar_mean"], stats["kBar_ic95"], T2_REF["kBar"]),
        }
        passed = all(c["ok"] for c in checks.values())
        t2_result = {"lambdaKpps": lam, "stats": stats, "checks": checks, "passed": passed}
        csv_rows.append(
            {
                "test": "T2_MG1",
                "escenario": "rho=0.6",
                "K": 512,
                "M": 100,
                "lambdaKpps": fmt_num(lam, 6),
                "erlang": "true",
                "nReplicas": stats["nReplicas"],
                "gammaMediaKpps": fmt_num(stats["gammaKpps_mean"], 6),
                "gammaIC95Kpps": fmt_num(stats["gammaKpps_ic95"], 6),
                "pLossMediaPct": fmt_num(stats["pLossPct_mean"], 6),
                "pLossIC95Pct": fmt_num(stats["pLossPct_ic95"], 6),
                "uUtilMediaPct": fmt_num(stats["uUtilPct_mean"], 6),
                "uUtilIC95Pct": fmt_num(stats["uUtilPct_ic95"], 6),
                "wMediaMs": fmt_num(stats["wMs_mean"], 6),
                "wIC95Ms": fmt_num(stats["wMs_ic95"], 6),
                "kBarMedia": fmt_num(stats["kBar_mean"], 6),
                "kBarIC95": fmt_num(stats["kBar_ic95"], 6),
                "littleDiffRelPct": fmt_num(stats["littleDiffRel_mean"] * 100.0, 4),
                "estado": "PASS" if passed else "FAIL",
            }
        )

    # T3: Test_T3_Saturacion
    if by_cfg.get("Test_T3_Saturacion"):
        rows = by_cfg["Test_T3_Saturacion"]
        lam = rows[0]["lam0"]
        stats = summarize_group(rows)
        checks = {
            "gammaKpps": check_metric_vs_ref(stats["gammaKpps_mean"], stats["gammaKpps_ic95"], T3_REF["gammaKpps"]),
            "pLossPct": check_metric_vs_ref(stats["pLossPct_mean"], stats["pLossPct_ic95"], T3_REF["pLossPct"], is_pct=True),
            "uUtilPct": check_metric_vs_ref(stats["uUtilPct_mean"], stats["uUtilPct_ic95"], T3_REF["uUtilPct"], is_pct=True),
            "wMs": check_metric_vs_ref(stats["wMs_mean"], stats["wMs_ic95"], T3_REF["wMs"]),
            "kBar": check_metric_vs_ref(stats["kBar_mean"], stats["kBar_ic95"], T3_REF["kBar"]),
        }
        passed = all(c["ok"] for c in checks.values())
        t3_result = {"lambdaKpps": lam, "stats": stats, "checks": checks, "passed": passed}
        csv_rows.append(
            {
                "test": "T3_Saturacion",
                "escenario": "lambda=20_Kpps",
                "K": 512,
                "M": 5000,
                "lambdaKpps": fmt_num(lam, 6),
                "erlang": "true",
                "nReplicas": stats["nReplicas"],
                "gammaMediaKpps": fmt_num(stats["gammaKpps_mean"], 6),
                "gammaIC95Kpps": fmt_num(stats["gammaKpps_ic95"], 6),
                "pLossMediaPct": fmt_num(stats["pLossPct_mean"], 6),
                "pLossIC95Pct": fmt_num(stats["pLossPct_ic95"], 6),
                "uUtilMediaPct": fmt_num(stats["uUtilPct_mean"], 6),
                "uUtilIC95Pct": fmt_num(stats["uUtilPct_ic95"], 6),
                "wMediaMs": fmt_num(stats["wMs_mean"], 6),
                "wIC95Ms": fmt_num(stats["wMs_ic95"], 6),
                "kBarMedia": fmt_num(stats["kBar_mean"], 6),
                "kBarIC95": fmt_num(stats["kBar_ic95"], 6),
                "littleDiffRelPct": fmt_num(stats["littleDiffRel_mean"] * 100.0, 4),
                "estado": "PASS" if passed else "FAIL",
            }
        )

    # T4: Test_T4_ErlangVsBucle
    t4_groups: dict[bool, list[dict[str, Any]]] = defaultdict(list)
    for rec in by_cfg.get("Test_T4_ErlangVsBucle", []):
        flag = parse_bool_str(rec["itervar"].get("erlang"))
        if flag is None:
            raise ValueError(f"Run {rec['run_id']} sin itervar erlang valida")
        t4_groups[flag].append(rec)

    t4_comparisons: dict[str, dict[str, Any]] = {}
    t4_passed = False
    if True in t4_groups and False in t4_groups:
        s_true = summarize_group(t4_groups[True])
        s_false = summarize_group(t4_groups[False])
        t4_results[True] = s_true
        t4_results[False] = s_false

        for key in ("gammaKpps", "uUtilPct", "wMs", "kBar"):
            m1, ic1 = s_true[f"{key}_mean"], s_true[f"{key}_ic95"]
            m2, ic2 = s_false[f"{key}_mean"], s_false[f"{key}_ic95"]
            diff = abs(m1 - m2)
            rel_pct = (diff / max(abs(m1), abs(m2))) * 100.0 if max(abs(m1), abs(m2)) > 0 else 0.0
            ci_overlap = diff <= (ic1 + ic2)
            welch_bound = math.sqrt(ic1 * ic1 + ic2 * ic2)
            welch_ok = diff <= welch_bound
            ok = welch_ok and (ci_overlap or rel_pct < 1.5)
            t4_comparisons[key] = {
                "m_erlang": m1,
                "ic_erlang": ic1,
                "m_bucle": m2,
                "ic_bucle": ic2,
                "diff": diff,
                "relPct": rel_pct,
                "ciOverlap": ci_overlap,
                "welchBound": welch_bound,
                "welchOk": welch_ok,
                "ok": ok,
            }
        t4_passed = all(c["ok"] for c in t4_comparisons.values())

        for flag in (True, False):
            st = t4_results[flag]
            lam = t4_groups[flag][0]["lam0"]
            csv_rows.append(
                {
                    "test": "T4_ErlangVsBucle",
                    "escenario": "erlang" if flag else "bucle",
                    "K": 512,
                    "M": 10,
                    "lambdaKpps": fmt_num(lam, 6),
                    "erlang": "true" if flag else "false",
                    "nReplicas": st["nReplicas"],
                    "gammaMediaKpps": fmt_num(st["gammaKpps_mean"], 6),
                    "gammaIC95Kpps": fmt_num(st["gammaKpps_ic95"], 6),
                    "pLossMediaPct": fmt_num(st["pLossPct_mean"], 6),
                    "pLossIC95Pct": fmt_num(st["pLossPct_ic95"], 6),
                    "uUtilMediaPct": fmt_num(st["uUtilPct_mean"], 6),
                    "uUtilIC95Pct": fmt_num(st["uUtilPct_ic95"], 6),
                    "wMediaMs": fmt_num(st["wMs_mean"], 6),
                    "wIC95Ms": fmt_num(st["wMs_ic95"], 6),
                    "kBarMedia": fmt_num(st["kBar_mean"], 6),
                    "kBarIC95": fmt_num(st["kBar_ic95"], 6),
                    "littleDiffRelPct": fmt_num(st["littleDiffRel_mean"] * 100.0, 4),
                    "estado": "PASS" if t4_passed else "FAIL",
                }
            )

    # Guardar CSV limpio de tests
    output_path.parent.mkdir(parents=True, exist_ok=True)
    csv_fields = [
        "test",
        "escenario",
        "K",
        "M",
        "lambdaKpps",
        "erlang",
        "nReplicas",
        "gammaMediaKpps",
        "gammaIC95Kpps",
        "pLossMediaPct",
        "pLossIC95Pct",
        "uUtilMediaPct",
        "uUtilIC95Pct",
        "wMediaMs",
        "wIC95Ms",
        "kBarMedia",
        "kBarIC95",
        "littleDiffRelPct",
        "estado",
    ]
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    # Veredictos globales
    t1_ok = len(t1_results) == len(T1_REFS) and all(r["passed"] for r in t1_results)
    t2_ok = t2_result is not None and t2_result["passed"]
    t3_ok = t3_result is not None and t3_result["passed"]
    t4_ok = bool(t4_comparisons) and t4_passed
    global_ok = t1_ok and t2_ok and t3_ok and t4_ok

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = [
        "# Informe de tests unitarios del simulador DES (OMNeT++)",
        "",
        f"- **Fecha de ejecución:** {now_str}",
        "- **Configuración origen:** `omnetpp/tests.ini` (`FirewallSim`, `Cmdenv`, `repeat = 5` por escenario)",
        "- **Referencia analítica:** `results/informes/tests_analitico.md`",
        "- **Parámetros base (SI):** `K = 512`, `1/mu = 2.65 us`, `1/r = 0.05 us`",
        f"- **Veredicto global:** **{'PASS' if global_ok else 'FAIL'}**",
        "",
        "## Resumen PASS/FAIL",
        "",
        "| Prueba | Escenario | Estado |",
        "| --- | --- | :---: |",
        f"| T1: Cola M/M/1/K | M=0, K=10, rho in {{0.5, 0.9, 1.2}} | **{'PASS' if t1_ok else 'FAIL'}** |",
        f"| T2: Límite M/G/1 P-K | K=512, M=100, rho=0.6 | **{'PASS' if t2_ok else 'FAIL'}** |",
        f"| T3: Saturación profunda | K=512, M=5000, lambda=20 Kpps | **{'PASS' if t3_ok else 'FAIL'}** |",
        f"| T4: Erlang vs. Bucle | K=512, M=10, rho=0.85 | **{'PASS' if t4_ok else 'FAIL'}** |",
        "",
        "*(Criterio T1–T3: referencia analítica dentro del IC 95 % simulado, o error relativo < 1.5 %, o error absoluto < 0.05 pp en `pLossPct`. Criterio T4: `|m1 - m2| <= sqrt(IC1^2 + IC2^2)` y solapamiento de IC 95 % o diferencia < 1.5 %.)*",
        "",
    ]

    # Seccion T1
    lines.extend(
        [
            "## T1 — Cola M/M/1/K (M = 0, K = 10)",
            "",
            "| rho | Métrica | OMNeT++ (media ± IC 95 %) | Ref. analítica | errRel | En IC 95 % | Estado |",
            "| :---: | --- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    metric_labels = [
        ("gammaKpps", "gamma (Kpps)", 3),
        ("pLossPct", "pLoss (%)", 4),
        ("uUtilPct", "Uutil (%)", 2),
        ("wMs", "W (ms)", 6),
        ("kBar", "Kbar (paq.)", 4),
    ]
    for r in t1_results:
        for mkey, mlabel, dec in metric_labels:
            c = r["checks"][mkey]
            lines.append(
                f"| {r['rho']:.1f} | {mlabel} | {c['mean']:.{dec}f} ± {c['ic95']:.{dec}f} "
                f"| {c['ref']:.{dec}f} | {fmt_rel_err(c['relErrPct'])} "
                f"| {'Sí' if c['inCI'] else 'No'} | {'PASS' if c['ok'] else 'FAIL'} |"
            )
        lines.append(
            f"| {r['rho']:.1f} | Ley de Little (`Kbar` vs `gamma*W`) "
            f"| {r['stats']['kBar_mean']:.4f} | — | {r['stats']['littleDiffRel_mean']*100:.4f}% | — | INFO |"
        )
    lines.append("")

    # Seccion T2
    if t2_result is not None:
        lines.extend(
            [
                "## T2 — Límite M/G/1 Pollaczek-Khinchin (K = 512, M = 100, rho = 0.60)",
                "",
                "| Métrica | OMNeT++ (media ± IC 95 %) | Ref. P-K / CTMC | errRel | En IC 95 % | Estado |",
                "| --- | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for mkey, mlabel, dec in metric_labels:
            c = t2_result["checks"][mkey]
            lines.append(
                f"| {mlabel} | {c['mean']:.{dec}f} ± {c['ic95']:.{dec}f} "
                f"| {c['ref']:.{dec}f} | {fmt_rel_err(c['relErrPct'])} "
                f"| {'Sí' if c['inCI'] else 'No'} | {'PASS' if c['ok'] else 'FAIL'} |"
            )
        lines.append(
            f"| Ley de Little (`Kbar` vs `gamma*W`) | {t2_result['stats']['kBar_mean']:.4f} "
            f"| — | {t2_result['stats']['littleDiffRel_mean']*100:.4f}% | — | INFO |"
        )
        lines.append("")

    # Seccion T3
    if t3_result is not None:
        lines.extend(
            [
                "## T3 — Saturación profunda (K = 512, M = 5000, lambda = 20.0 Kpps, rho = 5.053)",
                "",
                "| Métrica | OMNeT++ (media ± IC 95 %) | Ref. CTMC | errRel | En IC 95 % | Estado |",
                "| --- | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for mkey, mlabel, dec in metric_labels:
            c = t3_result["checks"][mkey]
            lines.append(
                f"| {mlabel} | {c['mean']:.{dec}f} ± {c['ic95']:.{dec}f} "
                f"| {c['ref']:.{dec}f} | {fmt_rel_err(c['relErrPct'])} "
                f"| {'Sí' if c['inCI'] else 'No'} | {'PASS' if c['ok'] else 'FAIL'} |"
            )
        lines.append(
            f"| Ley de Little (`Kbar` vs `gamma*W`) | {t3_result['stats']['kBar_mean']:.4f} "
            f"| — | {t3_result['stats']['littleDiffRel_mean']*100:.4f}% | — | INFO |"
        )
        lines.append("")

    # Seccion T4
    if t4_comparisons:
        lines.extend(
            [
                "## T4 — Equivalencia Erlang O(1) vs. Bucle de M = 10 auto-mensajes (K = 512, rho = 0.85)",
                "",
                "| Métrica | Erlang `true` (media ± IC 95 %) | Bucle `false` (media ± IC 95 %) | `|m1 - m2|` | `sqrt(IC1^2+IC2^2)` | diffRel | Solapan IC | Estado |",
                "| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for mkey, mlabel, dec in (
            ("gammaKpps", "gamma (Kpps)", 3),
            ("uUtilPct", "Uutil (%)", 3),
            ("wMs", "W (ms)", 6),
            ("kBar", "Kbar (paq.)", 4),
        ):
            c = t4_comparisons[mkey]
            lines.append(
                f"| {mlabel} | {c['m_erlang']:.{dec}f} ± {c['ic_erlang']:.{dec}f} "
                f"| {c['m_bucle']:.{dec}f} ± {c['ic_bucle']:.{dec}f} "
                f"| {c['diff']:.{dec}f} | {c['welchBound']:.{dec}f} "
                f"| {c['relPct']:.3f}% | {'Sí' if c['ciOverlap'] else 'No'} "
                f"| {'PASS' if c['ok'] else 'FAIL'} |"
            )
        lines.append("")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print(f"Resumen T1-T4: T1={'PASS' if t1_ok else 'FAIL'}, T2={'PASS' if t2_ok else 'FAIL'}, T3={'PASS' if t3_ok else 'FAIL'}, T4={'PASS' if t4_ok else 'FAIL'} -> GLOBAL={'PASS' if global_ok else 'FAIL'}")


def run_mode_warmup(
    input_paths: list[Path], output_path: Path, bin_size: float = 0.1
) -> None:
    if bin_size <= 0.0:
        raise ValueError(f"bin_size debe ser > 0 (recibido: {bin_size})")

    run_lambda: dict[str, float] = {}
    vectors: list[tuple[str, float, list[float], list[float]]] = []

    for path in input_paths:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            expected = {"run", "type", "module", "name", "attrname", "attrvalue", "vectime", "vecvalue"}
            if reader.fieldnames is None or not expected.issubset(set(reader.fieldnames)):
                raise ValueError(
                    f"Formato CSV-R de vectores inesperado en {path}: cabeceras={reader.fieldnames}"
                )
            raw_vecs: list[tuple[str, str, str]] = []
            for row in reader:
                rtype = row["type"]
                if rtype == "itervar" and row["attrname"] == "lambdaAtaque":
                    val = parse_float(row["attrvalue"])
                    if val is not None:
                        run_lambda[row["run"]] = val
                elif rtype == "config" and row["attrname"] == "*.generador[1].lambdaKpps":
                    val = parse_float(row["attrvalue"])
                    if val is not None and row["run"] not in run_lambda:
                        run_lambda[row["run"]] = val
                elif rtype == "vector" and row["name"] == "systemOccupancy:vector":
                    raw_vecs.append((row["run"], row["vectime"], row["vecvalue"]))

            for run_id, vt_str, vv_str in raw_vecs:
                lam = run_lambda.get(run_id, math.nan)
                times = [float(x) for x in vt_str.split()]
                vals = [float(x) for x in vv_str.split()]
                if len(times) != len(vals) or not times:
                    raise ValueError(f"Vector systemOccupancy vacio o desalineado en {run_id}")
                vectors.append((run_id, lam, times, vals))

    if not vectors:
        raise ValueError(
            f"No se encontro ningun vector systemOccupancy:vector en {[str(p) for p in input_paths]}"
        )

    # Ordenar por lambdaAtaque
    vectors.sort(key=lambda item: (math.isnan(item[1]), item[1]))
    out_rows: list[dict[str, Any]] = []

    print("Resumen de estabilizacion (Pilot_Warmup, systemOccupancy sample-hold):")
    for run_id, lam, times, vals in vectors:
        t_end = times[-1]
        n_bins = max(1, int(math.ceil(t_end / bin_size)))
        area = [0.0] * n_bins
        dur = [0.0] * n_bins
        vmax = [0.0] * n_bins
        has_val = [False] * n_bins

        # Integracion exacta sample-hold por ventana [b*bin_size, (b+1)*bin_size)
        n = len(times)
        for i in range(n - 1):
            t0 = times[i]
            t1 = times[i + 1]
            v = vals[i]
            if t1 <= t0:
                b = min(n_bins - 1, max(0, int(t0 / bin_size)))
                if not has_val[b] or v > vmax[b]:
                    vmax[b] = v
                    has_val[b] = True
                continue
            b_start = min(n_bins - 1, max(0, int(t0 / bin_size)))
            b_end = min(n_bins - 1, max(0, int((t1 - 1e-15) / bin_size)))
            for b in range(b_start, b_end + 1):
                w0 = max(t0, b * bin_size)
                w1 = min(t1, (b + 1) * bin_size)
                if w1 > w0:
                    dt = w1 - w0
                    area[b] += v * dt
                    dur[b] += dt
                if not has_val[b] or v > vmax[b]:
                    vmax[b] = v
                    has_val[b] = True

        # Considerar la ultima muestra para el maximo del ultimo bin
        last_b = min(n_bins - 1, max(0, int(times[-1] / bin_size)))
        if not has_val[last_b] or vals[-1] > vmax[last_b]:
            vmax[last_b] = vals[-1]
            has_val[last_b] = True

        # Si un bin quedo sin muestra de transicion, arrastrar ultimo valor previo
        last_mean = vals[0]
        bin_means: list[float] = []
        for b in range(n_bins):
            t_center = (b + 0.5) * bin_size
            if dur[b] > 0.0:
                m = area[b] / dur[b]
                last_mean = m
            else:
                m = last_mean
            mx = vmax[b] if has_val[b] else last_mean
            bin_means.append(m)
            out_rows.append(
                {
                    "lambdaAtaqueKpps": fmt_num(lam, 4),
                    "tiempoS": fmt_num(t_center, 4),
                    "ocupacionMedia": fmt_num(m, 6),
                    "ocupacionMax": fmt_num(mx, 6),
                }
            )

        # Estadisticas exactas [0, 3s) y [3s, t_end]
        area_pre = 0.0
        dur_pre = 0.0
        area_post = 0.0
        dur_post = 0.0
        split_t = 3.0
        for i in range(n - 1):
            t0, t1, v = times[i], times[i + 1], vals[i]
            if t1 <= t0:
                continue
            if t0 < split_t:
                dt = min(t1, split_t) - t0
                area_pre += v * dt
                dur_pre += dt
            if t1 > split_t:
                dt = t1 - max(t0, split_t)
                area_post += v * dt
                dur_post += dt

        mean_pre = area_pre / dur_pre if dur_pre > 0 else math.nan
        mean_post = area_post / dur_post if dur_post > 0 else math.nan
        t_90 = math.nan
        if not math.isnan(mean_post) and mean_post > 0:
            threshold = 0.90 * mean_post
            for b, m in enumerate(bin_means):
                if m >= threshold:
                    t_90 = (b + 0.5) * bin_size
                    break
        print(
            f"  lambdaAtaque={lam:.2f} Kpps | media[0,3s]={mean_pre:.2f} | "
            f"media[3,{t_end:.1f}s]={mean_post:.2f} | t_90%={t_90:.2f} s"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["lambdaAtaqueKpps", "tiempoS", "ocupacionMedia", "ocupacionMax"]
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Consolida resultados CSV-R de opp_scavetool.")
    parser.add_argument("--mode", choices=("sweep", "tests", "warmup"), required=True)
    parser.add_argument("--input", nargs="+", required=True, help="Uno o varios CSV-R crudos.")
    parser.add_argument("--output", required=True, help="CSV limpio de salida.")
    parser.add_argument("--report", required=False, help="Informe Markdown (solo mode=tests).")
    parser.add_argument("--bin-size", type=float, default=0.1, help="Ventana en s (solo mode=warmup).")
    args = parser.parse_args()

    input_paths = [Path(p) for p in args.input]
    output_path = Path(args.output)

    if args.mode == "sweep":
        run_mode_sweep(input_paths, output_path)
    elif args.mode == "warmup":
        run_mode_warmup(input_paths, output_path, bin_size=args.bin_size)
    else:
        if not args.report:
            parser.error("--report es obligatorio en --mode tests")
        run_mode_tests(input_paths, output_path, Path(args.report))


if __name__ == "__main__":
    main()
