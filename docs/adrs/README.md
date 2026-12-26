# Architecture Decision Records

Decisões de arquitetura do projeto e o motivo de cada uma.

## Índice

| ADR | Título | Status | Data |
|---|---|---|---|
| [0001](0001-tres-servicos-em-um-repositorio.md) | Dividir o sistema em três serviços, em um único repositório | Proposta | 2026-12-26 |
| [0002](0002-mensageria-e-estados-do-video.md) | Processar vídeos de forma assíncrona com SNS/SQS, outbox e consumo idempotente | Proposta | 2026-12-26 |
| [0003](0003-autenticacao-por-email-e-senha.md) | Autenticar com e-mail e senha no serviço de vídeos | Proposta | 2026-12-26 |
| [0004](0004-ambiente-de-execucao.md) | Usar Docker Compose no desenvolvimento e EKS na demonstração | Proposta | 2026-12-26 |

## Convenções

- Numeração sequencial de quatro dígitos; arquivo `NNNN-titulo-em-kebab-case.md`, a partir do [TEMPLATE.md](TEMPLATE.md).
- Status válidos: `Proposta`, `Aceita`, `Rejeitada`, `Substituída por ADR-NNNN`.
- Toda ADR entra por Pull Request, com revisão do grupo.
- ADR aceita não se edita: uma nova a substitui.
