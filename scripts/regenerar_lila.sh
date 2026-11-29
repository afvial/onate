#!/usr/bin/env bash
# Regeneración ligera tras cambios en lila/excepciones.tsv (y pocos MANUAL_LEMMA).
# Uso: scripts/regenerar_lila.sh [forma1 forma2 …]
#   Las formas (p. ej. DVBIVM moderator aliàs) son las palabras afectadas por
#   entradas nuevas de MANUAL_LEMMA: las columnas que las contienen se procesan
#   enteras (con nlp); el resto, solo con los pasos lila y enrich.
set -u
cd "$(dirname "$0")/.."
LOG="log/regenerar_lila_$(date +%Y%m%d_%H%M).log"
mkdir -p log
{
  echo "=== Inicio: $(date)"
  unset SKIP
  for f in $(ls staging/disp63/pg_*.xml | sort -V); do
    b=$(basename "$f" .xml); p=$(echo "$b" | cut -d_ -f3); c=$(echo "$b" | cut -d_ -f4)
    [ -f "src/disp63/$b.xml" ] || continue
    completa=0
    for forma in "$@"; do
      grep -q -- "$forma" "$f" && completa=1 && break
    done
    if [ $completa -eq 1 ]; then
      echo "=== $b: completa ($(date +%H:%M:%S))"
      ./procesar_pagina.sh "$p" "$c" --skip search,rdf
    else
      echo "=== $b: lila + enrich"
      ./procesar_pagina.sh "$p" "$c" --only lila   > /dev/null
      ./procesar_pagina.sh "$p" "$c" --only enrich > /dev/null
    fi
  done
  last=$(ls src/disp63/pg_*.xml | sort -V | tail -1 | xargs basename | sed 's/\.xml$//')
  p=$(echo "$last" | cut -d_ -f3); c=$(echo "$last" | cut -d_ -f4)
  for paso in assemble sentences html search; do
    echo "=== $paso ($(date +%H:%M:%S))"
    ./procesar_pagina.sh "$p" "$c" --only $paso
  done
  python3 scripts/onate_sospechosas.py html/disp63/search_index.js --lila lila/pendientes.tsv
  python3 scripts/onate_revision.py
  echo "=== Fin: $(date)"
} 2>&1 | tee "$LOG"
echo "Registro: $LOG"
