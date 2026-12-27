# Spike F5-06: S3, ffmpeg e e-mail no Learner Lab

Responde às dúvidas que travam a ADR-0004, antes de escrevermos código que dependa da AWS. É descartável: não faz parte do sistema.

| Pergunta | Onde é testada | Se a resposta for não |
|---|---|---|
| O Terraform cria o bucket? | `s3` | Criar pela AWS CLI, como já é feito com o bucket de state |
| Dá para configurar expiração, CORS e bloqueio público? | `s3` | Expirar por rotina própria; enviar pela API |
| Envio e download por URL pré-assinada funcionam? | `s3` e `cluster` | Transferir os arquivos pela API |
| Um pod usa o S3 com a LabRole? | `cluster` | Rever o acesso antes de seguir com o EKS |
| Qual o tempo e a memória do ffmpeg em um node? | `cluster` | Trocar a instância ou limitar o vídeo |
| Há um meio de enviar e-mail? | `s3` e `cluster` | Servidor de teste no cluster |

**Já esperamos um "não" no primeiro item.** Os scripts da Fase 4 registram que a política do lab nega `s3:GetBucketObjectLockConfiguration`, que o provider da AWS sempre lê no recurso `aws_s3_bucket`. Por isso o teste inclui uma alternativa: criar o bucket com CloudFormation, a partir do próprio Terraform.

## Como rodar

Precisa de Docker, Terraform, AWS CLI e, para o cluster, `kubectl`. No Windows, use o Git Bash.

```bash
./spike.sh local      # LocalStack, sem AWS e sem custo
./spike.sh s3         # AWS, sem cluster; custo desprezível
./spike.sh cluster    # AWS, dentro de um pod no tc-grupo160-dev
./spike.sh limpar     # apaga tudo que o spike criou na AWS
```

Rode nessa ordem. `s3`, `cluster` e `limpar` pedem confirmação. Os resultados ficam em `.trabalho/`, fora do Git, com o ID da conta oculto.

### Para o passo `cluster`

O spike não cria o cluster. Ele usa o da Fase 4, que se sobe e derruba pelo `tech-challenge-oficina-mecanica`:

```bash
./scripts/sobe-tudo.sh --ambiente dev --so-infra --sem-datadog
./scripts/derruba-tudo.sh --ambiente dev
```

**Custo:** o ambiente inteiro custa cerca de US$ 5,40 por dia, e o EKS continua cobrando depois que a sessão do lab termina. Rode `limpar` **antes** do `derruba-tudo.sh`, enquanto o cluster ainda existe.

## O que não é coberto

- **Envio real de e-mail.** O teste lê a situação do SES e verifica se a porta SMTP está acessível, sem enviar nada.
- **Validade da chave do Datadog.** Conferir no painel da conta.
- **Escala automática.** Fica para a F5-12 e a F5-26.
- O modo `local` valida o próprio teste, não as políticas da AWS. Os tempos dele não servem para dimensionar o cluster.

## Resultado

_A preencher depois de rodar na AWS._
