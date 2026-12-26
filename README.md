# 🛡️ Modelado Analítico y Simulación de Cortafuegos bajo Ataques DoS

![Asignatura](https://img.shields.io/badge/Asignatura-RRNG-1e3a5f?style=flat-square)
![Analítico](https://img.shields.io/badge/Anal%C3%ADtico-Wolfram%20Mathematica-dd1100?style=flat-square)
![Simulación](https://img.shields.io/badge/Simulaci%C3%B3n-OMNeT%2B%2B%20(C%2B%2B%2FNED)-0f766e?style=flat-square)
![Base Científica](https://img.shields.io/badge/Paper-Salah%20et%20al.%20(IEEE%202011)-475569?style=flat-square)

> **Práctica 4 de Laboratorio — Rendimiento en Redes de Nueva Generación (RRNG)**  
> Banco de pruebas dual (modelo analítico + simulación por eventos discretos) para analizar el rendimiento de cortafuegos basados en listas de reglas frente a ataques de denegación de servicio de complejidad algorítmica (*Low-Rate DoS*).
>
>Autores: Iñigo Martin-Marquina, Iñigo Rey, Xabier Vallejo

---

## 📌 Sobre el proyecto

Los cortafuegos basados en listas secuenciales de reglas (como *Linux Netfilter/iptables*) inspeccionan cada paquete entrante desde la **Regla 1** hasta encontrar la primera coincidencia en la posición $M$. Un atacante puede explotar esta búsqueda lineal $O(M)$ enviando tráfico dirigido a reglas profundas ($M \in \{1\,000, 5\,000, 10\,000\}$), saturando la CPU del cortafuegos incluso con tasas de tráfico relativamente bajas.

Basándonos en el artículo científico *«Performance Modeling and Analysis of Network Firewalls»* (K. Salah, K. Elbadawi y R. Boutaba, IEEE, 2011), este proyecto combina dos herramientas complementarias para reproducir, verificar y extender el estudio original:

1. **Resolución Analítica (Wolfram Mathematica):** Implementación numéricamente estable de la Cadena de Markov de Tiempo Continuo (CTMC) de cola finita multietapa ($K \times (1 + M)$ estados) y cálculo exacto de métricas.
2. **Simulación por Eventos Discretos — DES (OMNeT++):** Desarrollo de un simulador modular propio en C++/NED para verificar el modelo matemático con intervalos de confianza del $95\,\%$, auditar sus hipótesis (como la aproximación multiflujo $\bar{M}$) y explorar escenarios realistas no tratables analíticamente.

---

## 🎯 Objetivos y métricas evaluadas

El sistema se abstrae como una **cola FIFO finita de capacidad $K$** (anillo DMA Rx) atendida por un **servidor único con exclusión mutua** dividido en $N = 1 + M$ etapas exponenciales ($1$ etapa de procesamiento de red/kernel a tasa $\mu$ y $M$ etapas de evaluación de reglas a tasa $r$).

Para cada escenario se evalúan y contrastan cuatro métricas fundamentales:

| Métrica | Símbolo | Significado físico |
| :--- | :---: | :--- |
| **Caudal efectivo (*Throughput*)** | $\gamma$ | Tasa real de paquetes/s procesados con éxito por el cortafuegos. |
| **Probabilidad de pérdida** | $P_{\text{loss}}$ | Fracción de paquetes descartados al llegar con el anillo DMA lleno ($k = K$). |
| **Retardo medio en el sistema** | $W$ | Tiempo medio total (espera en cola + servicio en CPU), obtenido por Ley de Little. |
| **Utilización de CPU** | $U_{\text{util}}$ | Fracción de tiempo en que el procesador está ocupado atendiendo tareas de red. |

### Parámetros de referencia (Línea base del artículo)
* **Anillo DMA Rx:** $K = 512\text{ paquetes}$
* **Procesamiento de kernel:** $1/\mu = 2.65\,\mu\text{s}$ ($\mu \approx 377.36\text{ Kpps}$)
* **Evaluación por regla:** $1/r = 0.05\,\mu\text{s}$ ($r = 20\,000\text{ Kpps}$)
* **Tráfico normal:** $\lambda_{\text{normal}} = 10\text{ Kpps}$ coincidiendo en la **Regla 1**
* **Tráfico de ataque DoS:** Barrido $\lambda_{\text{ataque}} \in [0, 20]\text{ Kpps}$ sobre las **Reglas 1.000, 5.000 y 10.000** (saturación teórica en Regla 5.000: $1/\bar{X} \approx 3.958\text{ Kpps}$)

---

## 🏗️ Arquitectura del software

```text
+-------------------------------------------------------------------------------+
|                            FirewallNetwork (.ned)                             |
|                                                                               |
|  +-----------------------+                                                    |
|  | GeneradorTrafico[0]   | (Flujo Normal: lambda_1, M_1 = 1)                  |
|  +-----------+-----------+                                                    |
|              |              +--------------------------------+   +----------+ |
|              +------------->| FirewallEngine (cSimpleModule) |-->| Sumidero | |
|              |              | - cQueue FIFO (capacidad K-1)  |   | Metricas | |
|  +-----------+-----------+  | - Exclusión mutua (CPU busy)   |   | (@signal | |
|  | GeneradorTrafico[1]   |  | - Servicio: exp(1/mu) +        |   |  @stat)  | |
|  | (Flujo DoS: lambda_2, |  |             gamma_d(M, 1/r)    |   +----------+ |
|  |  M_2 = 1k / 5k / 10k) |  +--------------------------------+                |
|  +-----------------------+                                                    |
+-------------------------------------------------------------------------------+
```

### Estructura del repositorio

```text
.
├── docs/
│   ├── 01_fundamentos_y_decisiones.md   # Análisis técnico, ecuaciones, auditoría y riesgos
│   └── 02_plan_de_trabajo_operativo.md  # Hoja de ruta, tests unitarios (T1-T4) y entregables
├── mathematica/                         # Scripts .wl del solver CTMC y generación de gráficas
├── omnetpp/                             # Proyecto OMNeT++ (.ned, .msg, .cc/.h, omnetpp.ini)
├── scripts/                             # Scripts de exportación de .sca a .csv (opp_scavetool)
├── results/                             # Datos .csv procesados y resultados de simulación
└── README.md                            # Este documento
```

---

## 🚀 Hoja de ruta del desarrollo

El proyecto sigue una estrategia incremental por **anillos cerrados**:

- [ ] **Anillo 1 (MVP):** Implementación estable del Algoritmo 1 en Mathematica, simulador DES en OMNeT++ verificado con tests límite ($M/M/1/K$, $M/G/1$ y equivalencia Erlang) y replicación exacta de las Figuras 6 y 7 del artículo.
- [ ] **Anillo 2 (Diferenciación analítica):** Estudio de sensibilidad ($K, \mu, r$) y auditoría experimental del error de varianza en la aproximación multiflujo $\bar{M}$.
- [ ] **Anillo 3 (Extensión):** Análisis de tráfico a ráfagas (*bursty*) no markoviano o evaluación de mitigación mediante reordenamiento dinámico de reglas.

---

## 📖 Documentación detallada

* 📘 **[Fundamentos, Análisis Técnico y Toma de Decisiones](docs/01_fundamentos_y_decisiones.md):** Contexto, decisiones de diseño (`FirewallEngine`, distribución Erlang), formulación matemática completa, auditoría crítica de hipótesis y gestión de riesgos.
* 📗 **[Plan de Trabajo Operativo](docs/02_plan_de_trabajo_operativo.md):** Arquitectura detallada, contrato de exportación `.csv`, batería de pruebas unitarias obligatorias y criterios de aceptación por fase.

---

## 📚 Referencia principal

> K. Salah, K. Elbadawi, and R. Boutaba, *"Performance Modeling and Analysis of Network Firewalls,"* IEEE Transactions on Network and Service Management, vol. 9, no. 1, pp. 12–21, Mar. 2012 (DOI: `10.1109/TNSM.2011.122011.110151`).