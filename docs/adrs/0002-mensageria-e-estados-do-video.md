# ADR-0002: Processar vídeos de forma assíncrona com SNS/SQS, outbox e consumo idempotente

| | |
|---|---|
| **Status** | Proposta |
| **Data** | 2026-12-26 |
| **Decisores** | Grupo 160 |
| **Tarefa** | F5-03 |

## Contexto

O enunciado exige que, em picos, o sistema **não perca nenhuma requisição** e processe mais de um vídeo ao mesmo tempo. No projeto base, uma queda perde o vídeo, e dois envios no mesmo segundo misturam imagens ou falham ([análise](../projeto-base/README.md)).

O grupo já usa SNS/SQS com outbox desde a Fase 4 ([ADR-0005 da Fase 4](https://github.com/tech-challenge-grupo-160/tech-challenge-oficina-mecanica/blob/master/docs/adrs/0005-mensageria-sns-sqs.md)).

## Decisão

Usar SNS e SQS. O arquivo vai direto para o S3, e o pedido só é aceito depois de gravado no banco junto com o evento a publicar (outbox).

### Fluxo

1. O usuário pede o envio. `videos` cria o registro e devolve uma URL pré-assinada do S3.
2. O navegador envia o arquivo ao S3 e confirma. `videos` confere se o arquivo existe e o tamanho, e grava **na mesma transação** o status `NaFila` e o evento na outbox. Só então responde 202.
3. Um worker publica o evento, repetindo até conseguir.
4. `processador` extrai as imagens, grava o .zip, publica o resultado e **só depois** remove a mensagem da fila.
5. `videos` atualiza o status. Se houve erro, publica o evento que `notificacao` consome.

### Eventos

| Evento | Produtor | Consumidor |
|---|---|---|
| `videos.video-enviado` | videos | processador |
| `processador.processamento-iniciado` | processador | videos |
| `processador.processamento-concluido` | processador | videos |
| `processador.processamento-falhou` | processador | videos |
| `videos.video-falhou` (com e-mail, nome do vídeo e motivo) | videos | notificacao |

O envelope é o da Fase 4: `messageId`, `type`, `version`, `correlationId` (ID do vídeo), `causationId`, `occurredAt` e `producer`. Cada consumidor tem fila e DLQ próprias.

### Estados do vídeo

```mermaid
stateDiagram-v2
    [*] --> AguardandoEnvio
    AguardandoEnvio --> NaFila: envio confirmado
    AguardandoEnvio --> Expirado: prazo vencido
    NaFila --> Processando: iniciado
    NaFila --> Concluido: concluído chegou antes
    NaFila --> Erro: falhou ou sem resposta
    Processando --> Concluido: concluído
    Processando --> Erro: falhou ou sem resposta
    Erro --> NaFila: reprocessar
```

Cada ida para `NaFila` gera um novo `processamentoId`. Evento com `processamentoId` antigo é ignorado, e evento fora de ordem nunca faz o status voltar.

### Paralelismo e idempotência

- Cada réplica processa até N vídeos ao mesmo tempo (configurável) e só busca mensagens quando tem vaga.
- A visibilidade da mensagem é renovada enquanto o ffmpeg trabalha. O consumidor da Fase 4 usa 30 s fixos e uma mensagem por vez, então não pode ser copiado como está.
- Pasta temporária e resultado são identificados por IDs, nunca por data e hora: `resultados/{videoId}/{processamentoId}.zip`.
- Se a mensagem voltar e o .zip já existir, o processador apenas publica o resultado de novo.
- `videos` e `notificacao` registram o `messageId` já tratado.

### O que acontece em cada falha

| Falha | Efeito |
|---|---|
| Navegador fecha antes de confirmar | Vídeo expira após o prazo, e o arquivo é apagado pela regra de expiração do S3 |
| `videos` cai antes de gravar | O usuário não recebe o 202 e confirma de novo; confirmar duas vezes gera um único processamento |
| `videos` cai depois de gravar, ou a mensageria está fora | O evento fica na outbox e é publicado depois |
| `processador` cai no meio | A mensagem volta para a fila e outra réplica assume |
| Arquivo inválido, sem faixa de vídeo ou curto demais | Erro imediato, sem novas tentativas |
| Falha temporária (rede, S3) | Nova tentativa; na última, publica a falha e a mensagem vai para a DLQ |
| Processador cai em todas as tentativas, sem avisar | A mensagem vai para a DLQ, e uma verificação periódica em `videos` marca como erro o que ficou sem resposta além do limite |
| E-mail fora do ar | Nova tentativa na fila de `notificacao`, sem afetar o vídeo |

O reprocessamento parte de `videos`, com novo `processamentoId`, e não da devolução da mensagem da DLQ. A DLQ serve para diagnóstico e alerta.

## Alternativas consideradas

### RabbitMQ

Citado no enunciado e simples de rodar localmente. Exigiria operar o broker no cluster e refazer infraestrutura e código que já temos para SQS.

### Kafka

Bom para grande volume e releitura de eventos, que não são necessários aqui. Como a leitura é por partição, um vídeo longo atrasa os seguintes.

### Enviar o arquivo pela API

Mais simples para quem chama, mas a API seguraria conexões e memória durante o envio, justamente no pico.

### Começar pelo evento do próprio S3

Dispensa a confirmação, mas o pedido passaria a existir sem a transação que grava o status, e o registro no banco dependeria da entrega do evento.

## Consequências

### Positivas

- Todo pedido respondido com 202 está gravado e termina em `Concluido` ou `Erro`.
- Picos viram fila, não falha.
- O usuário é avisado também quando o processador cai sem publicar nada.

### Negativas

- O status é atualizado com pequeno atraso.
- O envio passa a ter três passos: pedir, enviar e confirmar.
- A entrega é *pelo menos uma vez*. Se `notificacao` cair entre enviar o e-mail e registrar o envio, o usuário pode receber um e-mail repetido.

### Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Limite de "sem resposta" curto demais marcar como erro um vídeo ainda na fila | Contar o tempo desde o início do processamento e usar limite bem maior para `NaFila` |
| Tempo máximo do ffmpeg maior que o limite de visibilidade do SQS (12 h) | Tempo máximo por vídeo muito abaixo disso |
| Perda não percebida | Teste de pico e queda (F5-26): aceitos = concluídos + erros |

## Decisão pendente do grupo

Vídeo muito curto (0,4 s no teste) não gera imagem no projeto base. Proposta: extrair ao menos a primeira imagem. Se aceita, "curto demais" deixa de ser um erro.
