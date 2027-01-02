# Informe de tests unitarios del simulador DES (OMNeT++)

- **Fecha de ejecución:** 2027-01-02 17:21:38
- **Configuración origen:** `omnetpp/tests.ini` (`FirewallSim`, `Cmdenv`, `repeat = 5` por escenario)
- **Referencia analítica:** `results/informes/tests_analitico.md`
- **Parámetros base (SI):** `K = 512`, `1/mu = 2.65 us`, `1/r = 0.05 us`
- **Veredicto global:** **PASS**

## Resumen PASS/FAIL

| Prueba | Escenario | Estado |
| --- | --- | :---: |
| T1: Cola M/M/1/K | M=0, K=10, rho in {0.5, 0.9, 1.2} | **PASS** |
| T2: Límite M/G/1 P-K | K=512, M=100, rho=0.6 | **PASS** |
| T3: Saturación profunda | K=512, M=5000, lambda=20 Kpps | **PASS** |
| T4: Erlang vs. Bucle | K=512, M=10, rho=0.85 | **PASS** |

*(Criterio T1–T3: referencia analítica dentro del IC 95 % simulado, o error relativo < 1.5 %, o error absoluto < 0.05 pp en `pLossPct`. Criterio T4: `|m1 - m2| <= sqrt(IC1^2 + IC2^2)` y solapamiento de IC 95 % o diferencia < 1.5 %.)*

## T1 — Cola M/M/1/K (M = 0, K = 10)

| rho | Métrica | OMNeT++ (media ± IC 95 %) | Ref. analítica | errRel | En IC 95 % | Estado |
| :---: | --- | :---: | :---: | :---: | :---: | :---: |
| 0.5 | gamma (Kpps) | 188.770 ± 0.628 | 188.587 | 0.097% | Sí | PASS |
| 0.5 | pLoss (%) | 0.0535 ± 0.0118 | 0.0489 | 9.370% | Sí | PASS |
| 0.5 | Uutil (%) | 50.08 ± 0.14 | 49.98 | 0.203% | Sí | PASS |
| 0.5 | W (ms) | 0.005287 ± 0.000055 | 0.005274 | 0.251% | Sí | PASS |
| 0.5 | Kbar (paq.) | 0.9981 ± 0.0103 | 0.9946 | 0.349% | Sí | PASS |
| 0.5 | Ley de Little (`Kbar` vs `gamma*W`) | 0.9981 | — | 0.0002% | — | INFO |
| 0.9 | gamma (Kpps) | 322.491 ± 0.430 | 322.365 | 0.039% | Sí | PASS |
| 0.9 | pLoss (%) | 5.0925 ± 0.2059 | 5.0814 | 0.218% | Sí | PASS |
| 0.9 | Uutil (%) | 85.40 ± 0.18 | 85.43 | 0.029% | Sí | PASS |
| 0.9 | W (ms) | 0.012316 ± 0.000125 | 0.012313 | 0.021% | Sí | PASS |
| 0.9 | Kbar (paq.) | 3.9717 ± 0.0385 | 3.9694 | 0.057% | Sí | PASS |
| 0.9 | Ley de Little (`Kbar` vs `gamma*W`) | 3.9717 | — | 0.0007% | — | INFO |
| 1.2 | gamma (Kpps) | 365.699 ± 0.655 | 365.621 | 0.021% | Sí | PASS |
| 1.2 | pLoss (%) | 19.2753 ± 0.0983 | 19.2586 | 0.087% | Sí | PASS |
| 1.2 | Uutil (%) | 96.87 ± 0.06 | 96.89 | 0.017% | Sí | PASS |
| 1.2 | W (ms) | 0.018359 ± 0.000089 | 0.018354 | 0.026% | Sí | PASS |
| 1.2 | Kbar (paq.) | 6.7138 ± 0.0229 | 6.7107 | 0.045% | Sí | PASS |
| 1.2 | Ley de Little (`Kbar` vs `gamma*W`) | 6.7138 | — | 0.0008% | — | INFO |

## T2 — Límite M/G/1 Pollaczek-Khinchin (K = 512, M = 100, rho = 0.60)

| Métrica | OMNeT++ (media ± IC 95 %) | Ref. P-K / CTMC | errRel | En IC 95 % | Estado |
| --- | :---: | :---: | :---: | :---: | :---: |
| gamma (Kpps) | 78.473 ± 0.235 | 78.431 | 0.053% | Sí | PASS |
| pLoss (%) | 0.0000 ± 0.0000 | 0.0000 | 0.000% | Sí | PASS |
| Uutil (%) | 60.05 ± 0.21 | 60.00 | 0.079% | Sí | PASS |
| W (ms) | 0.014130 ± 0.000055 | 0.014100 | 0.212% | Sí | PASS |
| Kbar (paq.) | 1.1088 ± 0.0070 | 1.1059 | 0.264% | Sí | PASS |
| Ley de Little (`Kbar` vs `gamma*W`) | 1.1088 | — | 0.0012% | — | INFO |

## T3 — Saturación profunda (K = 512, M = 5000, lambda = 20.0 Kpps, rho = 5.053)

| Métrica | OMNeT++ (media ± IC 95 %) | Ref. CTMC | errRel | En IC 95 % | Estado |
| --- | :---: | :---: | :---: | :---: | :---: |
| gamma (Kpps) | 3.958 ± 0.000 | 3.958 | 0.005% | No | PASS |
| pLoss (%) | 80.2056 ± 0.0697 | 80.2098 | 0.005% | Sí | PASS |
| Uutil (%) | 100.00 ± 0.00 | 100.00 | 0.000% | Sí | PASS |
| W (ms) | 129.315163 ± 0.001779 | 129.306500 | 0.007% | No | PASS |
| Kbar (paq.) | 511.8009 ± 0.0007 | 511.8008 | 0.000% | Sí | PASS |
| Ley de Little (`Kbar` vs `gamma*W`) | 511.8009 | — | 0.0017% | — | INFO |

## T4 — Equivalencia Erlang O(1) vs. Bucle de M = 10 auto-mensajes (K = 512, rho = 0.85)

| Métrica | Erlang `true` (media ± IC 95 %) | Bucle `false` (media ± IC 95 %) | `|m1 - m2|` | `sqrt(IC1^2+IC2^2)` | diffRel | Solapan IC | Estado |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gamma (Kpps) | 269.647 ± 0.651 | 269.710 ± 0.856 | 0.063 | 1.075 | 0.023% | Sí | PASS |
| Uutil (%) | 84.921 ± 0.092 | 84.804 ± 0.200 | 0.117 | 0.220 | 0.138% | Sí | PASS |
| W (ms) | 0.018208 ± 0.000660 | 0.017899 ± 0.000652 | 0.000309 | 0.000928 | 1.697% | Sí | PASS |
| Kbar (paq.) | 4.9100 ± 0.1754 | 4.8277 ± 0.1731 | 0.0823 | 0.2464 | 1.676% | Sí | PASS |

