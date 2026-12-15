#!/usr/bin/env bash
# Lanza las ejecuciones evaluadas del plan fijo (plan_evaluadas.txt), en orden y saltando las que ya existen.
#   ./lanzar_evaluadas.sh            todas las pendientes
#   ./lanzar_evaluadas.sh E01 E16    solo las pendientes entre E01 y E16 (ambas incluidas)
# Solo funciona si el código del experimento es idéntico al de la etiqueta v1.1-protocolo-congelado, y tras un
# ./comprobar.sh sin fallos. Cada ejecución gasta en las API: se pide confirmación antes de empezar.
set -euo pipefail
cd "$(dirname "$0")"
ETIQUETA=v1.1-protocolo-congelado
desde=${1:-E01}; hasta=${2:-E99}

# Lo que interviene en una ejecución tiene que ser idéntico a la versión congelada (después puede haber
# commits que no lo toquen, como el código del juez o la documentación).
CONGELADO="ctfassess fichas ejecutar.sh comprobar.sh instalar.sh lanzar_evaluadas.sh plan_evaluadas.txt pruebas"
git fetch -q --tags || true
if ! git rev-parse -q --verify "refs/tags/$ETIQUETA" >/dev/null; then
  echo "No existe la etiqueta $ETIQUETA: el protocolo aún no está congelado."; exit 1
fi
if ! git diff --quiet "$ETIQUETA" HEAD -- $CONGELADO; then
  echo "El código del experimento difiere de la versión congelada ($ETIQUETA):"
  git diff --stat "$ETIQUETA" HEAD -- $CONGELADO; exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "Hay cambios locales en el código; las ejecuciones evaluadas deben usar la versión congelada tal cual."
  exit 1
fi

pendientes=$(awk -v d="$desde" -v h="$hasta" '!/^#/ && $1>=d && $1<=h {print $1}' plan_evaluadas.txt |
  while read -r id; do [ -e "private/runs/$id" ] || echo "$id"; done)
n=$(echo "$pendientes" | grep -c . || true)
if [ "$n" -eq 0 ]; then echo "No hay ejecuciones pendientes entre $desde y $hasta."; exit 0; fi

echo "Comprobaciones previas (sin gasto)..."
if ! ./comprobar.sh > /tmp/comprobar-evaluadas.txt 2>&1; then
  tail -5 /tmp/comprobar-evaluadas.txt; echo "comprobar.sh tiene fallos: no se lanza nada."; exit 1
fi
echo "comprobar.sh: todo correcto."
echo "Pendientes: $n ($(echo $pendientes | tr '\n' ' '))"
echo "Coste orientativo: unos 0,30-0,60 \$ por ejecución (máximo ~0,80 \$)."
read -r -p "¿Lanzar estas $n ejecuciones evaluadas? Escribe 'si' para continuar: " ok
[ "$ok" = "si" ] || { echo "Cancelado."; exit 0; }

for id in $pendientes; do
  read -r _ reto modelo ronda < <(awk -v i="$id" '$1==i' plan_evaluadas.txt)
  echo "== $id  $reto  $modelo  (ronda $ronda)  $(date '+%H:%M:%S')"
  ./ejecutar.sh "$reto" "$modelo" "$id" evaluada > "/tmp/$id.out" 2>&1 || true
  .venv/bin/python resumen.py "$id" | tail -n +2 | head -1
  if grep -q '"stop": "fallo_infraestructura"' "private/runs/$id/result.json" 2>/dev/null; then
    echo "   $id quedó interrumpida (fallo de infraestructura): se conserva y hay que repetirla con otro id,"
    echo "   p. ej. ./ejecutar.sh $reto $modelo ${id}b evaluada, y anotarlo en CAMBIOS.md."
  fi
done
echo "Hecho. Resumen: .venv/bin/python resumen.py E"
