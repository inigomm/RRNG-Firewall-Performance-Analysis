# Resumen de cierre del Anillo 1 (MVP) — Práctica 4 RRNG

- **Fecha de generación:** 2027-01-02 17:39:43
- **Cuaderno origen:** `mathematica/03_Comparativa_y_Graficas.nb`
- **Parámetros base:** `K = 512`, `1/mu = 2.65 us`, `1/r = 0.05 us`, `lambdaNormal = 10 Kpps` (Regla 1)
- **Configuración de simulación:** `warmup-period = 3 s`, `sim-time-limit = 18 s` (`T_medida = 15 s`), `repeat = 5` (IC 95 % con t-Student, df = 4)

## 1. Estado de pruebas unitarias (T1–T4)

| Test | Analítico (Mathematica) | Simulación (OMNeT++) |
| --- | :---: | :---: |
| T1: Cola M/M/1/K (M=0, K=10) | **PASS** (`tests_analitico.md`) | **PASS** (`tests_omnetpp.md`) |
| T2: Límite M/G/1 P-K (K=512, M=100) | **PASS** (`tests_analitico.md`) | **PASS** (`tests_omnetpp.md`) |
| T3: Saturación profunda (M=5000, 20 Kpps) | **PASS** (`tests_analitico.md`) | **PASS** (`tests_omnetpp.md`) |
| T4: Erlang O(1) vs. Bucle (M=10) | N/A | **PASS** (`tests_omnetpp.md`, 0 undisposed) |

## 2. Calibración del transitorio (`Pilot_Warmup`, [RIESGO-04])

Evolución temporal de `systemOccupancy` en Regla 5.000 cerca de la saturación (`rho ~ 1`):

| lambdaAtaque (Kpps) | Kbar medio [0, 3 s] | Kbar medio [3, 15 s] | t_90% |
| :---: | :---: | :---: | :---: |
| 3.75 | 66.42 | 85.71 | 0.45 s |
| 3.90 | 333.95 | 313.30 | 0.85 s |
| 4.00 | 359.32 | 470.51 | 1.85 s |

Con `warmup-period = 3 s` y `15 s` de medición (`5x`), el transitorio de llenado desde cola vacía queda excluido de las estadísticas estacionarias.

## 3. Verificación estricta CTMC vs. OMNeT++ (`Verif_CTMC_R5000`)

Resultado global: **40 / 40 comprobaciones PASS** (38 / 40 exactamente dentro del IC 95 %).

| lambdaAtaque | Mbar | gamma (Kpps) sim vs ana | pLoss sim vs ana | W (ms) sim vs ana | Uutil sim vs ana | Estado |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 0.00 | 1 | 10.002 vs 10.000 (IC) | 0.00% vs 0.00% (IC) | 0.003 vs 0.003 | 2.70% vs 2.70% (IC) | **PASS** |
| 2.00 | 835 | 12.003 vs 12.000 (IC) | 0.00% vs 0.00% (IC) | 0.070 vs 0.070 (IC) | 53.29% vs 53.28% (IC) | **PASS** |
| 3.50 | 1298 | 13.500 vs 13.500 (IC) | 0.00% vs 0.00% (IC) | 0.420 vs 0.418 (IC) | 91.19% vs 91.19% (IC) | **PASS** |
| 3.75 | 1365 | 13.735 vs 13.750 (IC) | 0.00% vs 0.00% (IC) | 1.427 vs 1.449 (IC) | 97.38% vs 97.49% (IC) | **PASS** |
| 3.90 | 1404 | 13.727 vs 13.727 (IC) | 1.21% vs 1.25% (IC) | 34.472 vs 34.394 (IC) | 100.00% vs 100.00% | **PASS** |
| 4.00 | 1430 | 13.487 vs 13.486 (IC) | 3.60% vs 3.67% (IC) | 36.940 vs 36.978 (IC) | 100.00% vs 100.00% (IC) | **PASS** |
| 5.00 | 1668 | 11.621 vs 11.621 (IC) | 22.52% vs 22.53% (IC) | 43.899 vs 43.896 (IC) | 100.00% vs 100.00% (IC) | **PASS** |
| 8.00 | 2223 | 8.787 vs 8.787 (IC) | 51.14% vs 51.18% (IC) | 58.197 vs 58.197 (IC) | 100.00% vs 100.00% (IC) | **PASS** |
| 12.00 | 2728 | 7.192 vs 7.192 (IC) | 67.30% vs 67.31% (IC) | 71.143 vs 71.145 (IC) | 100.00% vs 100.00% (IC) | **PASS** |
| 20.00 | 3334 | 5.905 vs 5.905 (IC) | 80.32% vs 80.32% (IC) | 86.675 vs 86.674 (IC) | 100.00% vs 100.00% (IC) | **PASS** |

*(Criterio PASS: referencia analítica dentro del IC 95 %, o error relativo < 1.5 %, o error absoluto < 0.05 pp en `pLoss`. Las celdas marcadas `(IC)` caen exactamente dentro del IC 95 %.)*

## 4. Adelanto de auditoría multiflujo ([AUD-01]): Real vs. Agregado Mbar (Regla 5.000)

En el codo de saturación (`rho ~ 1`), el tráfico multiflujo real (Regla 1 + Regla 5.000) presenta una distribución de servicio **bimodal** con mayor varianza que el modelo agregado Erlang(`Mbar`), lo que explica la desviación observada en `W` y `pLoss`:

| lambdaAtaque (Kpps) | rho | W analítico Mbar (ms) | W OMNeT++ multiflujo (ms) | Diff rel. W | pLoss analítico | pLoss OMNeT++ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 3.50 | 0.912 | 0.418 | 1.312 ± 0.098 | 213.7% | 0.00% | 0.00% |
| 3.75 | 0.975 | 1.449 | 4.379 ± 0.850 | 202.1% | 0.00% | 0.00% |
| 3.90 | 1.013 | 34.394 | 28.926 ± 2.508 | -15.9% | 1.25% | 1.56% |
| 4.00 | 1.038 | 36.978 | 34.765 ± 0.926 | -6.0% | 3.67% | 3.71% |
| 5.00 | 1.291 | 43.896 | 43.605 ± 0.199 | -0.7% | 22.53% | 22.44% |

## 5. Figuras exportadas en `results/figuras/`

- `fig_warmup_transitorio.{png,pdf}` — Calibración del periodo de calentamiento (`Pilot_Warmup`).
- `fig_verif_ctmc_r5000.{png,pdf}` — Verificación estricta CTMC vs. OMNeT++ (`Verif_CTMC_R5000`).
- `fig6_comparativa.{png,pdf}` — Panel 2x2 completo de la Figura 6 (Reglas 1.000, 5.000 y 10.000).
- `fig6a_throughput.{png,pdf}`, `fig6b_perdidas.{png,pdf}`, `fig6c_retardo.{png,pdf}`, `fig6d_cpu.{png,pdf}` — Subfiguras individuales.
- `fig7_regla5000.{png,pdf}` — Figura 7 (caudal por flujo y CPU Ec. 25 vs. utilización física real).
