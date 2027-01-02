#!/usr/bin/env bash
# Pipeline reproducible de ejecucion y exportacion OMNeT++ -> CSV limpio / Markdown ([DEC-04])
# Uso:
#   ./export_results.sh [-j N] [--no-run] tests
#   ./export_results.sh [-j N] [--no-run] warmup
#   ./export_results.sh [-j N] [--no-run] Fig6_R1000|Fig6_R5000|Fig6_R10000|Verif_CTMC_R5000
#   ./export_results.sh [-j N] [--no-run] all_fig6

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

JOBS=4
NO_RUN=0
TARGET=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -j)
      JOBS="$2"
      shift 2
      ;;
    --no-run)
      NO_RUN=1
      shift
      ;;
    -h|--help)
      echo "Uso: ./export_results.sh [-j N] [--no-run] <tests|warmup|Fig6_R1000|Fig6_R5000|Fig6_R10000|Verif_CTMC_R5000|all_fig6>"
      exit 0
      ;;
    *)
      if [[ -z "$TARGET" ]]; then
        TARGET="$1"
      else
        echo "ERROR: Argumento inesperado '$1'" >&2
        exit 1
      fi
      shift
      ;;
  esac
done

if [[ -z "$TARGET" ]]; then
  echo "ERROR: Debes indicar un objetivo (tests, warmup, Fig6_R1000, Fig6_R5000, Fig6_R10000, Verif_CTMC_R5000 o all_fig6)." >&2
  exit 1
fi

# Cargar entorno OMNeT++ si no esta activo
if ! command -v opp_scavetool >/dev/null 2>&1; then
  if [[ -f /home/opp_env/omnetpp-6.5.0/setenv ]]; then
    # shellcheck disable=SC1091
    set +u
    source /home/opp_env/omnetpp-6.5.0/setenv -q
    set -u
  else
    echo "ERROR: opp_scavetool no esta en PATH y no se encontro /home/opp_env/omnetpp-6.5.0/setenv." >&2
    exit 1
  fi
fi

mkdir -p results ../results/datos ../results/informes

ensure_binary() {
  if [[ ! -x ./FirewallSim ]]; then
    echo "[build] Compilando FirewallSim (MODE=release, -j${JOBS})..."
    opp_makemake -f --deep -O out -I. -o FirewallSim
    make MODE=release -j"$JOBS"
  fi
}

check_no_undisposed() {
  local logfile="$1"
  if grep -qiE "undisposed object|undisposed:" "$logfile"; then
    echo "ERROR: Se detectaron objetos sin liberar (undisposed objects) en $logfile" >&2
    grep -niE "undisposed" "$logfile" >&2
    exit 1
  fi
}

run_config() {
  local inifile="$1"
  local cfg="$2"
  local logfile="results/_run_${cfg}.log"
  echo "[run] ${cfg} (${inifile}, -j${JOBS})..."
  rm -f "results/${cfg}-"*.sca "results/${cfg}-"*.vec "results/${cfg}-"*.vci "$logfile"
  opp_runall -j"$JOBS" ./FirewallSim -u Cmdenv -f "$inifile" -c "$cfg" 2>&1 | tee "$logfile"
  check_no_undisposed "$logfile"
}

export_and_consolidate_sweep() {
  local cfg="$1"
  local lower
  lower="$(echo "$cfg" | tr '[:upper:]' '[:lower:]')"
  local raw="results/_raw_${cfg}.csv"
  local out="../results/datos/sim_${lower}.csv"

  shopt -s nullglob
  local sca_files=(results/"${cfg}"-*.sca)
  shopt -u nullglob
  if [[ ${#sca_files[@]} -eq 0 ]]; then
    echo "ERROR: No se encontraron archivos results/${cfg}-*.sca" >&2
    exit 1
  fi

  echo "[export] opp_scavetool -> ${raw} (${#sca_files[@]} ficheros .sca)..."
  opp_scavetool export -T s -F CSV-R -o "$raw" "${sca_files[@]}"
  echo "[consolidar] python3 -> ${out}..."
  python3 consolidar_csv.py --mode sweep --input "$raw" --output "$out"
}

case "$TARGET" in
  tests)
    if [[ $NO_RUN -eq 0 ]]; then
      ensure_binary
      rm -f results/Test_T*.sca results/Test_T*.vec results/Test_T*.vci results/_raw_tests.csv results/_run_Test_T*.log
      for cfg in Test_T1_MM1K Test_T2_MG1 Test_T3_Saturacion Test_T4_ErlangVsBucle; do
        run_config tests.ini "$cfg"
      done
    fi

    shopt -s nullglob
    test_scas=(results/Test_T*.sca)
    shopt -u nullglob
    if [[ ${#test_scas[@]} -eq 0 ]]; then
      echo "ERROR: No se encontraron archivos results/Test_T*.sca" >&2
      exit 1
    fi

    echo "[export] opp_scavetool -> results/_raw_tests.csv (${#test_scas[@]} ficheros .sca)..."
    opp_scavetool export -T s -F CSV-R -o results/_raw_tests.csv "${test_scas[@]}"
    echo "[consolidar] python3 -> ../results/datos/sim_tests_t1_t4.csv y ../results/informes/tests_omnetpp.md..."
    python3 consolidar_csv.py \
      --mode tests \
      --input results/_raw_tests.csv \
      --output ../results/datos/sim_tests_t1_t4.csv \
      --report ../results/informes/tests_omnetpp.md
    echo "[ok] Generados:"
    echo "  - ../results/datos/sim_tests_t1_t4.csv"
    echo "  - ../results/informes/tests_omnetpp.md"
    ;;

  warmup)
    if [[ $NO_RUN -eq 0 ]]; then
      ensure_binary
      rm -f results/Pilot_Warmup-*.sca results/Pilot_Warmup-*.vec results/Pilot_Warmup-*.vci results/_raw_warmup.csv results/_run_Pilot_Warmup.log
      run_config omnetpp.ini Pilot_Warmup
    fi

    shopt -s nullglob
    warmup_vecs=(results/Pilot_Warmup-*.vec)
    shopt -u nullglob
    if [[ ${#warmup_vecs[@]} -eq 0 ]]; then
      echo "ERROR: No se encontraron archivos results/Pilot_Warmup-*.vec" >&2
      exit 1
    fi

    echo "[export] opp_scavetool -> results/_raw_warmup.csv (${#warmup_vecs[@]} ficheros .vec)..."
    opp_scavetool export -T v -F CSV-R -f 'name=~"systemOccupancy:vector"' -o results/_raw_warmup.csv "${warmup_vecs[@]}"
    echo "[consolidar] python3 -> ../results/datos/sim_pilot_warmup.csv..."
    python3 consolidar_csv.py \
      --mode warmup \
      --bin-size 0.1 \
      --input results/_raw_warmup.csv \
      --output ../results/datos/sim_pilot_warmup.csv
    echo "[ok] Generado: ../results/datos/sim_pilot_warmup.csv"
    ;;

  Fig6_R1000|Fig6_R5000|Fig6_R10000|Verif_CTMC_R5000)
    if [[ $NO_RUN -eq 0 ]]; then
      ensure_binary
      run_config omnetpp.ini "$TARGET"
    fi
    export_and_consolidate_sweep "$TARGET"
    lower="$(echo "$TARGET" | tr '[:upper:]' '[:lower:]')"
    echo "[ok] Generado: ../results/datos/sim_${lower}.csv"
    ;;

  all_fig6)
    if [[ $NO_RUN -eq 0 ]]; then
      ensure_binary
      for cfg in Fig6_R1000 Fig6_R5000 Fig6_R10000; do
        run_config omnetpp.ini "$cfg"
      done
    fi

    raw_list=()
    for cfg in Fig6_R1000 Fig6_R5000 Fig6_R10000; do
      export_and_consolidate_sweep "$cfg"
      raw_list+=("results/_raw_${cfg}.csv")
    done

    echo "[consolidar] Combinando las 3 reglas -> ../results/datos/sim_fig6.csv..."
    python3 consolidar_csv.py \
      --mode sweep \
      --input "${raw_list[@]}" \
      --output ../results/datos/sim_fig6.csv
    echo "[ok] Generados:"
    echo "  - ../results/datos/sim_fig6_r1000.csv"
    echo "  - ../results/datos/sim_fig6_r5000.csv"
    echo "  - ../results/datos/sim_fig6_r10000.csv"
    echo "  - ../results/datos/sim_fig6.csv"
    ;;

  *)
    echo "ERROR: Objetivo desconocido '$TARGET'." >&2
    echo "Opciones validas: tests | warmup | Fig6_R1000 | Fig6_R5000 | Fig6_R10000 | Verif_CTMC_R5000 | all_fig6" >&2
    exit 1
    ;;
esac
