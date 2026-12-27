# ADR-0004: Usar Docker Compose no desenvolvimento e EKS na demonstração

| | |
|---|---|
| **Status** | Proposta |
| **Data** | 2026-12-26 |
| **Decisores** | Grupo 160 |
| **Tarefa** | F5-05 |

> **Não aceitar antes do teste no Learner Lab (F5-06).** Os itens marcados com ⚠️ dependem do resultado.

## Contexto

O enunciado aceita Kubernetes ou Docker Compose e recomenda PostgreSQL, Redis e uma ferramenta de monitoramento. O sistema precisa mostrar que escala.

O grupo já tem rede, cluster EKS, pipeline e Datadog das fases anteriores. O ambiente é o AWS Academy Learner Lab, que não permite criar roles IAM, usa credenciais temporárias e já bloqueou ações de S3 nas fases 3 e 4.

## Decisão

| Necessidade | Desenvolvimento e plano B | Demonstração |
|---|---|---|
| Execução | Docker Compose | EKS do `tech-challenge-infra-k8s` |
| Vídeos e .zip | S3 no LocalStack | S3 ⚠️ |
| Mensageria | SNS/SQS no LocalStack | SNS/SQS |
| Banco | PostgreSQL em container | RDS PostgreSQL, com um banco por serviço |
| Cache | Redis em container | Redis no cluster |
| E-mail | Servidor de teste local | SMTP a definir ⚠️ |
| Monitoramento | Logs no console | Datadog ⚠️ |

- O código usa as mesmas interfaces nos dois ambientes; muda só a configuração.
- O processador escala por CPU com HPA, e os nodes, com o Cluster Autoscaler já existente.
- O Redis guarda só a listagem de status. Se cair, a listagem lê direto do banco.
- Vídeos e resultados são privados e expiram no S3.
- O ambiente da AWS fica de pé só durante testes, ensaio e gravação, e é derrubado ao final de cada uso.

### O que o teste precisa responder

| Pergunta | Se a resposta for não |
|---|---|
| O Terraform consegue criar o bucket com expiração e CORS? | Criar por script com a AWS CLI |
| Um pod grava no S3 e gera URLs pré-assinadas com a LabRole? | Transferir os arquivos pela API |
| Há como enviar e-mail real a partir do lab? | Servidor de e-mail de teste no cluster, exibido na demonstração |
| O node aguenta o ffmpeg com vídeos grandes? | Trocar o tipo de instância ou limitar o tamanho do vídeo |
| A chave do Datadog continua válida até a entrega? | Prometheus e Grafana no cluster |

## Alternativas consideradas

### Só Docker Compose

Atende ao enunciado com menos trabalho e sem custo. Não demonstra escala automática, que é um ponto forte da arquitetura. Continua sendo o plano B.

### Prometheus e Grafana

São a recomendação do enunciado, sem conta externa nem prazo de licença, e rodariam também no Compose. Exigiriam refazer painéis e rastreamento que já temos no Datadog. É a troca indicada se a chave não valer até a entrega.

### AWS Lambda para o processamento

Escala sem cluster, mas cada execução tem limite de 15 minutos e de disco, o que restringe o tamanho dos vídeos.

## Consequências

### Positivas

- Reaproveita a infraestrutura da Fase 4.
- Se a AWS falhar no dia da gravação, há um ambiente completo funcionando localmente.

### Negativas

- Dois ambientes para manter. Diferenças entre LocalStack e AWS podem aparecer só no ensaio.
- Custo enquanto estiver de pé. A Fase 3 ficou em torno de US$ 3,50 por dia; o valor do Hackathon será medido no teste.
- O plano B não tem painel de monitoramento.

### Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Credencial do lab expira e invalida as URLs pré-assinadas já emitidas | URLs de poucos minutos, geradas no momento do uso; renovar a credencial antes da gravação |
| Subir o Hackathon exigir os serviços da oficina | Critério de aceite da F5-11 |
| Ambiente esquecido ligado | Script de derrubada (F5-13) e conferência de custo ao final |
