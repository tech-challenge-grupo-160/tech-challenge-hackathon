# ADR-0003: Autenticar com e-mail e senha no serviço de vídeos

| | |
|---|---|
| **Status** | Proposta |
| **Data** | 2026-12-26 |
| **Decisores** | Grupo 160 |
| **Tarefa** | F5-04 |

## Contexto

O enunciado exige proteção por **usuário e senha**, e cada usuário deve ver apenas os próprios vídeos. O e-mail é necessário para avisar sobre erros.

A Lambda das fases 3 e 4 emite o token a partir do CPF, sem senha, e consulta os clientes da oficina. Não atende a este requisito.

## Decisão

Implementar cadastro e login em um módulo de contas dentro de `videos`, com JWT próprio.

| Item | Decisão |
|---|---|
| Usuário | O e-mail, único e sem diferenciar maiúsculas |
| Senha | Mínimo de 8 caracteres, guardada com o `PasswordHasher` do ASP.NET Core Identity (PBKDF2 com salt) |
| Token | JWT assinado com HS256, válido por 1 hora, sem renovação automática |
| Chave de assinatura | AWS Secrets Manager; `.env` no ambiente local |
| Validação | No próprio `videos`, único serviço com API pública |
| Tentativas | Bloqueio temporário da conta após 5 falhas, contadas no banco para valer em todas as réplicas |
| Mensagem de erro | A mesma para e-mail inexistente e senha errada |
| Vídeo de outro usuário | Responde 404, sem revelar que o vídeo existe |

Download e envio usam URLs pré-assinadas de curta duração, emitidas só depois de conferir o dono do vídeo.

## Alternativas consideradas

### Adaptar a Lambda existente

Reaproveitaria o API Gateway, mas exigiria trocar a regra de autenticação e o banco consultado, e não roda no Docker Compose, que é o nosso plano B.

### Amazon Cognito

Entrega cadastro, senha e bloqueio prontos. Depende do que o Learner Lab permite e também não roda no ambiente local.

### Keycloak

Completo e portátil, porém é mais um sistema pesado para configurar e manter no cluster.

## Consequências

### Positivas

- Funciona igual no Compose e no EKS, sem depender de serviço externo.
- Pouco código, baseado em componentes do próprio ASP.NET Core.

### Negativas

- Não há recuperação de senha nem confirmação de e-mail. Ficam fora do escopo.
- Um token vazado vale até expirar.
- Se outro serviço precisar validar o token, será melhor trocar para assinatura assimétrica (RS256).

### Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Bloqueio usado para impedir o acesso de alguém | Bloqueio curto e automático, mais limite de requisições por IP |
| Senha ou token em log | Não registrar corpo nem cabeçalho de autenticação; conferir na F5-29 |
