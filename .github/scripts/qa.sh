#!/usr/bin/env bash
# Pede uma ação ao ambiente de QA e, no deploy, espera o resultado.
#
#   qa.sh subir pr-12 <commit>   |   qa.sh subir qa <commit>   |   qa.sh apagar pr-12
#
# GH_TOKEN: token com permissão de Actions só no repositório do QA.
# PEDIDO: texto único, para achar a execução certa no outro repositório.
set -euo pipefail

ACAO=$1 AMBIENTE=$2 COMMIT=${3:-}
QA=repos/RanierDalton/homelab/actions
ESPERA=${ESPERA:-10} # segundos entre consultas

falha() {
  echo "::error::$1"
  echo "motivo=$1" >> "${GITHUB_OUTPUT:-/dev/null}"
  exit 1
}

[ -n "${GH_TOKEN:-}" ] || falha "Falta o secret QA_DEPLOY_TOKEN neste repositório."

gh api -X POST "$QA/workflows/ff15.yml/dispatches" -f ref=main \
  -f "inputs[acao]=$ACAO" -f "inputs[ambiente]=$AMBIENTE" \
  -f "inputs[commit]=$COMMIT" -f "inputs[pedido]=$PEDIDO" ||
  falha "O QA recusou o pedido. O QA_DEPLOY_TOKEN pode ter vencido."

# Apagar fica na fila até o servidor ligar; não há o que esperar.
[ "$ACAO" = subir ] || exit 0

CAMPOS='[.id, .status, .conclusion // "-"] | @tsv'
id="" estado="" resultado="" inicio=$SECONDS
while :; do
  sleep "$ESPERA"
  # Uma consulta que falha (rede, GitHub fora) mantém o último estado visto.
  # Achada a execução, consulta direto por ela.
  if [ -n "$id" ]; then
    linha=$(gh api "$QA/runs/$id" --jq "$CAMPOS") || linha=""
  else
    linha=$(gh api "$QA/workflows/ff15.yml/runs?event=workflow_dispatch&per_page=100" \
      --jq ".workflow_runs[] | select(.display_title | endswith(\" $PEDIDO\")) | $CAMPOS") || linha=""
  fi
  [ -z "$linha" ] || IFS=$'\t' read -r id estado resultado <<<"$linha"
  tempo=$((SECONDS - inicio))
  case "$estado" in
    completed) break ;;
    in_progress) limite=1800 ;;
    *) limite=600 ;;
  esac
  if [ "$tempo" -ge "$limite" ]; then
    [ -z "$id" ] || gh api -X POST "$QA/runs/$id/cancel" >/dev/null || true
    [ "$estado" = in_progress ] && falha "O deploy passou de 30 minutos. Pedi o cancelamento ao QA."
    falha "O servidor de QA não respondeu em 10 minutos. Ele deve estar desligado."
  fi
done

[ "$resultado" = success ] ||
  falha "O deploy falhou. Se já havia uma versão no ar, ela continua. Log: https://github.com/RanierDalton/homelab/actions/runs/$id"
echo "https://ff15-$AMBIENTE.ranierdc.duckdns.org no ar"
