# ADR-0001: Dividir o sistema em três serviços, em um único repositório

| | |
|---|---|
| **Status** | Proposta |
| **Data** | 2026-12-26 |
| **Decisores** | Grupo 160 |
| **Tarefa** | F5-02 |

## Contexto

O [projeto base](../projeto-base/README.md) recebe o vídeo, extrai as imagens e devolve o .zip em um único processo, dentro da requisição. O enunciado pede microsserviços, processamento de vários vídeos ao mesmo tempo e uma arquitetura que possa ser escalada.

A carga é desigual: extrair imagens consome muita CPU, enquanto receber pedidos e enviar e-mails consome pouca. Somos quatro pessoas, com entrega em 29/01/2027.

## Decisão

Criar três serviços em .NET 10, com Clean Architecture, no repositório `tech-challenge-hackathon`.

| Serviço | Responsabilidade | Dados de que é dono |
|---|---|---|
| `videos` | Contas e login, envio, status e download. É o único com API pública e o único que altera o status de um vídeo | Usuários, vídeos e outbox (PostgreSQL) |
| `processador` | Extrair as imagens com ffmpeg e gerar o .zip | Nenhum banco; grava só o .zip no S3 |
| `notificacao` | Avisar o usuário por e-mail quando há erro | Notificações enviadas (PostgreSQL, banco próprio) |

- Um serviço nunca lê o banco de outro. A comunicação é por eventos ([ADR-0002](0002-mensageria-e-estados-do-video.md)).
- Cada serviço tem solução, imagem Docker, manifests e publicação próprios. O repositório é comum; a execução, não.

```
src/videos/        src/processador/        src/notificacao/
tests/<servico>/   k8s/<servico>/          infra/
```

## Alternativas consideradas

### Um repositório por serviço

Foi o modelo da Fase 4. Dá isolamento total, mas triplica configuração, proteções e PRs, e uma mudança no contrato de um evento exige PRs coordenados. Não compensa em cinco semanas.

### Serviço separado para contas

Separação mais limpa, porém com mais um banco, uma publicação e uma dependência em toda requisição. As contas ficam em um módulo isolado dentro de `videos`, o que permite extraí-las depois.

### Manter Go, como no projeto base

O código aproveitável é uma chamada ao ffmpeg. Em .NET reaproveitamos outbox, consumidores, testes e pipeline da Fase 4.

## Consequências

### Positivas

- O processador escala sem multiplicar a API nem o envio de e-mails.
- Uma falha no processamento ou no e-mail não impede novos envios.
- O contrato dos eventos e quem os usa mudam no mesmo PR.

### Negativas

- O pipeline precisa disparar por pasta, e o check obrigatório tem de passar também quando o serviço não mudou.
- Contas e vídeos compartilham banco e disponibilidade.

### Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Código compartilhado virar acoplamento entre serviços | Compartilhar apenas os contratos dos eventos |
| Três projetos do SonarCloud no mesmo repositório não funcionarem como esperado | Validar na F5-09, antes de tornar o check obrigatório |
