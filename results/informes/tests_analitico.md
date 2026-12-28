# Informe de tests unitarios del modelo analítico (CTMC)

- **Fecha de ejecución:** 2026-12-28 21:30:11
- **Cuaderno origen:** `mathematica/02_TestsUnitarios.nb` (cargando `SolverCTMC` de `01_ModeloAnalitico_CTMC.nb`)
- **Parámetros base (SI):** `K = 512`, `1/mu = 2.65 us`, `1/r = 0.05 us`
- **Veredicto global:** **PASS**

## Resumen PASS/FAIL

| Prueba | Estado |
| --- | :---: |
| Carga selectiva SolverCTMC | **PASS** |
| T1: Cola M/M/1/K (M=0, K=10) | **PASS** |
| T2: Limite M/G/1 P-K (K=512, M=100) | **PASS** |
| T3: Saturacion profunda (M=5000, 20 Kpps) | **PASS** |
| Stress test (K=512, M=10000, 5.12M estados) | **PASS** |

## T1 — Cola M/M/1/K (M = 0, K = 10)

Métricas evaluadas: gamma, pLoss, Kbar, W, Wq, Uutil y p0. Tolerancia relativa: `1.00e-10`.

| rho | gamma (Kpps) | gammaRef (Kpps) | pLoss (%) | Uutil (%) | W (ms) | Kbar | errMaxRel | Estado |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 0.5 | 188.587 | 188.587 | 0.0489 | 49.98 | 0.005274 | 0.9946 | 0 (< 1e-12) | PASS |
| 0.9 | 322.365 | 322.365 | 5.0814 | 85.43 | 0.012313 | 3.9694 | 0 (< 1e-12) | PASS |
| 1.2 | 365.621 | 365.621 | 19.2586 | 96.89 | 0.018354 | 6.7107 | 0 (< 1e-12) | PASS |

## T2 — Límite M/G/1 Pollaczek-Khinchin (K = 512, M = 100, rho = 0.60)

Se emplea `Var(X) = 1/mu^2 + M/r^2` (corrigiendo la errata tipográfica de etiqueta `Xbar` en la Sección III del artículo), con `Cs^2 = 0.1243`, `pLoss = 9.00e-189`, `precP0 = 401.1` y tolerancia relativa `1.00e-10`.

| Métrica | CTMC | P-K (M/G/1) |
| --- | :---: | :---: |
| Kbar (paquetes) | 1.1059 | 1.1059 |
| W (ms) | 0.014100 | 0.014100 |
| Wq (ms) | 0.006450 | 0.006450 |
| errMaxRel (5 métricas) | 0 (< 1e-12) | — |

## T3 — Saturación profunda (K = 512, M = 5000, lambda = 20.0 Kpps, rho = 5.053)

`tReal = 3.5922 s`, `precP0 = 280.3`, `minVal = 1.05e-3`, `errPLossInv = 0 (< 1e-280)`.

| Métrica | CTMC | Límite / Ref | errRel | tol |
| --- | :---: | :---: | :---: | :---: |
| gamma (Kpps) | 3.9580 | 3.9580 | 0 (< 1e-11) | 1.00e-10 |
| Uutil (%) | 100.0000 | 100.0000 | 0 (< 1e-11) | 1.00e-10 |
| pLoss (%) | 80.2098 | 80.2098 | 0 (< 1e-12) | 1.00e-10 |
| Kbar (paquetes) | 511.8008 | 512.0 | 3.89e-4 | 1.00e-3 |
| W (ms) | 129.3065 | 129.3568 | 3.89e-4 | 1.00e-3 |
| Ley de Little (`W` vs `Kbar/gamma`) | 129.3065 | — | 0 (< 1e-11) | 1.00e-10 |

## Stress test — Peor caso (K = 512, M = 10000, N = 10001, 5120513 estados)

Criterios de invariantes: `valido == True`, `precP0 >= 25`, `minVal >= 0` y `errPLossInv < 1e-8`. Tiempo total: `23.6849 s`.

| Escenario | lambda (Kpps) | rho | tReal (s) | precUsada | precP0 | minVal | errPLossInv | Estado |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Subcritico (rho=0.5) | 0.9947 | 0.500 | 7.8652 | 586 | 418.0 | 1.29e-287 | 0 (< 1e-417) | PASS |
| Critico (rho=1.0) | 1.9895 | 1.000 | 8.7737 | 586 | 300.7 | 1.98e-8 | 0 (< 1e-300) | PASS |
| Saturacion max (20 Kpps) | 20.0000 | 10.053 | 7.0460 | 300 | 292.8 | 1.05e-3 | 0 (< 1e-292) | PASS |

*(El Test T4 de equivalencia Erlang frente a bucle para M = 10 se verifica en OMNeT++.)*
