#!/usr/bin/env bash
# Diz se um servico precisa de build e testes, a partir dos arquivos alterados.
#
#   git diff --name-only ... | servico-mudou.sh videos    -> true ou false
#
# So ignora o que comprovadamente nao afeta o servico. Arquivo ou pasta
# desconhecidos contam como mudanca: na duvida, testa.
set -euo pipefail

servico="${1:?informe o servico: videos, processador ou notificacao}"
mudou=false

while IFS= read -r arquivo; do
  if [[ "$arquivo" =~ ^(src|tests|docker|k8s)/(videos|processador|notificacao)/ ]]; then
    if [[ "${BASH_REMATCH[2]}" == "$servico" ]]; then mudou=true; fi
  elif [[ -n "$arquivo" && ! "$arquivo" =~ ^(docs|spikes|infra)/|\.md$ ]]; then
    mudou=true
  fi
done

echo "$mudou"
