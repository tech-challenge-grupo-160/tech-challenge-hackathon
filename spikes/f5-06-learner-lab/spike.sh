#!/usr/bin/env bash
#
# Spike F5-06: valida S3, e-mail e ffmpeg no AWS Academy Learner Lab.
#
# Uso:
#   ./spike.sh local                   # tudo contra o LocalStack, sem AWS
#   ./spike.sh s3                      # AWS, sem cluster: bucket, URLs e e-mail
#   ./spike.sh cluster [nome-do-eks]   # AWS, em um pod (padrao: tc-grupo160-dev)
#   ./spike.sh limpar  [nome-do-eks]   # apaga tudo que o spike criou na AWS
#
# `s3` e `cluster` pedem confirmacao. O spike nao cria nem derruba o cluster.

case "${BASH_VERSION:-}" in "") exec bash "$0" "$@" ;; esac
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

export AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
IMAGEM=public.ecr.aws/docker/library/alpine:3.22
BASE=tc-grupo160-spike-fiapx
NS=spike-f5-06
mkdir -p .trabalho

# No Git Bash o Docker precisa do caminho no formato do Windows.
caminho() { cygpath -m "$1" 2>/dev/null || echo "$1"; }
no_docker() { MSYS_NO_PATHCONV=1 docker "$@"; }
confirmar() { local r; printf '%s [digite: sim] ' "$1"; read -r r; [[ "$r" = sim ]] || { echo "Cancelado."; exit 0; }; }

conta_da_aws() {
  CONTA="$(aws sts get-caller-identity --query Account --output text | tr -d '\r')" ||
    { echo "Credencial invalida. Start Lab e cole a credencial nova em ~/.aws/credentials."; exit 1; }
  PREFIXO="$BASE-$CONTA"
  echo "Conta: ********${CONTA: -4}"
}

# O id da conta nao deve aparecer em um repositorio publico.
sem_conta() { sed -u "s/$CONTA/<conta>/g"; }

terraform_bucket() { # $1 = true para o LocalStack
  terraform -chdir=terraform init -input=false >/dev/null
  local alvo saida
  for alvo in aws_s3_bucket_policy.direto aws_cloudformation_stack.cfn; do
    saida=".trabalho/tf-${alvo%%.*}.log"
    if terraform -chdir=terraform apply -input=false -auto-approve -no-color -lock-timeout=30s \
         -var "prefixo=$PREFIXO" -var "local=$1" -target "$alvo" >"$saida" 2>&1; then
      echo "| Terraform: $alvo | OK | |"
    else
      echo "| Terraform: $alvo | FALHOU | $(grep -oE 'api error [A-Za-z]+' "$saida" | head -1 | grep . || echo "ver $saida") |"
      grep -oE 's3:[A-Za-z]+|cloudformation:[A-Za-z]+' "$saida" | sort -u | sed 's/^/    acao negada: /' || true
    fi
  done
}

cmd_local() {
  # Credencial falsa e endereco fixo: este modo nunca alcanca uma conta real.
  unset AWS_SESSION_TOKEN AWS_PROFILE
  export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test
  CONTA=000000000000; PREFIXO="$BASE-$CONTA"
  local rede=spike-f5-06 porta="${PORTA_LOCALSTACK:-14566}" codigo=0
  trap 'docker rm -f spike-f5-06-localstack >/dev/null 2>&1; docker network rm spike-f5-06 >/dev/null 2>&1; rm -f terraform/terraform.tfstate*' EXIT
  docker network create "$rede" >/dev/null
  docker run -d --name spike-f5-06-localstack --network "$rede" --network-alias localstack \
    -e S3_SKIP_SIGNATURE_VALIDATION=0 -e SERVICES=s3,sts,cloudformation -p "127.0.0.1:$porta:4566" localstack/localstack:4.14.0 >/dev/null
  for _ in $(seq 60); do curl -sf -m 2 "http://127.0.0.1:$porta/_localstack/health" >/dev/null && break; sleep 1; done
  AWS_ENDPOINT_URL="http://127.0.0.1:$porta" terraform_bucket true | tee .trabalho/terraform.md
  no_docker run --rm --network "$rede" -v "$(caminho "$PWD"):/spike:ro" \
    -e LOCAL=1 -e FFMPEG=1 -e SEGUNDOS_GRANDE="${SEGUNDOS_GRANDE:-20}" -e BUCKET="$PREFIXO-api" \
    -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_ENDPOINT_URL=http://localstack:4566 "$IMAGEM" \
    sh -c 'apk add -q --no-cache ffmpeg py3-boto3 && exec python3 -u /spike/verifica.py' | tee .trabalho/local.md || codigo=$?
  ! grep -q FALHOU .trabalho/terraform.md || codigo=1
  return "$codigo"
}

cmd_s3() {
  conta_da_aws
  echo "Cria ate tres buckets vazios ou com 1 MB. Custo desprezivel. Depois rode: ./spike.sh limpar"
  confirmar "Continuar na AWS?"
  local codigo=0
  terraform_bucket false | sem_conta | tee .trabalho/terraform.md
  no_docker run --rm -v "$(caminho "$PWD"):/spike:ro" -v "$(caminho "$HOME/.aws"):/root/.aws:ro" \
    -e AWS_PROFILE -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_SESSION_TOKEN \
    -e BUCKET="$PREFIXO-api" "$IMAGEM" \
    sh -c 'apk add -q --no-cache py3-boto3 && exec python3 -u /spike/verifica.py' | sem_conta | tee .trabalho/s3.md || codigo=$?
  return "$codigo"
}

# kubeconfig proprio: nao mexe no ~/.kube nem depende do contexto atual.
conectar_cluster() {
  export KUBECONFIG=.trabalho/kubeconfig
  aws eks update-kubeconfig --name "$1" --kubeconfig "$KUBECONFIG" >/dev/null
}

cmd_cluster() {
  conta_da_aws
  local cluster="${1:-tc-grupo160-dev}"
  conectar_cluster "$cluster" || { echo "Cluster $cluster nao encontrado. Veja no README como subir."; exit 1; }
  kubectl get nodes -L node.kubernetes.io/instance-type
  echo "Roda um pod em $cluster por cerca de 10 minutos, no namespace $NS."
  confirmar "Continuar na AWS?"
  kubectl delete job spike -n "$NS" --ignore-not-found 2>/dev/null || true
  kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  kubectl create configmap spike-codigo -n "$NS" --from-file=verifica.py --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  sed "s/__BUCKET__/$PREFIXO-api/" job.yaml | kubectl apply -f -
  kubectl wait -n "$NS" --for=condition=Ready pod -l job-name=spike --timeout=180s ||
    kubectl describe pod -n "$NS" -l job-name=spike | tail -15
  kubectl logs -n "$NS" -f job/spike | sem_conta | tee .trabalho/cluster.md
  grep -q '"falhas": 0' .trabalho/cluster.md
}

cmd_limpar() {
  conta_da_aws
  local cluster="${1:-tc-grupo160-dev}" sufixo sobrou=0
  confirmar "Apagar os buckets $BASE-*, a stack e o namespace $NS desta conta?"
  if conectar_cluster "$cluster" 2>/dev/null; then
    kubectl delete namespace "$NS" --ignore-not-found --timeout=90s || sobrou=1
  else
    echo "Cluster $cluster nao existe; nada a apagar nele."
  fi
  aws cloudformation delete-stack --stack-name "$PREFIXO-cfn" || true
  aws cloudformation wait stack-delete-complete --stack-name "$PREFIXO-cfn" || true
  for sufixo in api tf cfn; do
    if aws s3api head-bucket --bucket "$PREFIXO-$sufixo" >/dev/null 2>&1; then
      aws s3 rb "s3://$PREFIXO-$sufixo" --force | sem_conta | tail -1 || sobrou=1
    fi
  done
  rm -f terraform/terraform.tfstate* .trabalho/kubeconfig
  aws s3api list-buckets --query "Buckets[?starts_with(Name,'$PREFIXO')].Name" --output text | grep -q "$BASE" && sobrou=1
  if [[ "$sobrou" -eq 0 ]]; then echo "Nada do spike ficou na conta."; else echo "ATENCAO: algo nao foi apagado. Confira acima."; exit 1; fi
}

case "${1:-}" in
  local)   cmd_local ;;
  s3)      cmd_s3 ;;
  cluster) shift; cmd_cluster "$@" ;;
  limpar)  shift; cmd_limpar "$@" ;;
  *)       sed -n '3,12p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
