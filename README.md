# Hackathon FIAP X - Grupo 160

Sistema em que o usuário envia vídeos e baixa um .zip com as imagens extraídas. Projeto da Fase 5 da pós-graduação em Arquitetura de Software (FIAP SOAT).

> Em construção. Os três serviços existem só como esqueleto: sobem e respondem ao healthcheck.

## Serviços

| Serviço | Responsabilidade | Código | Solução |
|---|---|---|---|
| `videos` | Contas, envio, status e download | `src/videos` | `Fiap.TechChallenge.Hackathon.Videos.slnx` |
| `processador` | Extrair as imagens e gerar o .zip | `src/processador` | `Fiap.TechChallenge.Hackathon.Processador.slnx` |
| `notificacao` | Avisar o usuário por e-mail quando há erro | `src/notificacao` | `Fiap.TechChallenge.Hackathon.Notificacao.slnx` |

Cada um segue Clean Architecture: `API` ou `Worker` (entrada), `Infrastructure`, `Application` e `Domain`. Um serviço nunca referencia o código de outro, e os testes de arquitetura conferem isso.

As versões dos pacotes ficam em `Directory.Packages.props`, comum aos três.

## Como rodar

Construir e subir um serviço, a partir da raiz do repositório (troque `videos` pelo nome do serviço):

```bash
docker build -f docker/videos/Dockerfile -t hackathon-videos .
docker run --rm -p 8080:8080 hackathon-videos
```

| Endereço | Responde |
|---|---|
| `/health/live` | Se o processo está de pé |
| `/health/ready` | Se o serviço e suas dependências estão prontos |

Testes, com o SDK do .NET 10:

```bash
dotnet test Fiap.TechChallenge.Hackathon.Videos.slnx
```

## CI

Todo PR passa por build, testes e construção da imagem dos serviços que ele altera. Mudança só em documentação não dispara nada, e arquivo comum (como `Directory.Packages.props`) dispara os três.

O check que vale para merge é o `Resultado` de cada serviço: `Videos / Resultado`, `Processador / Resultado` e `Notificacao / Resultado`. Ele aparece sempre, inclusive quando o serviço não mudou.

## Documentação

- [Decisões de arquitetura](docs/adrs/README.md)
- [Análise do projeto base](docs/projeto-base/README.md)

## Como contribuir

Fluxo de branches: `tipo/AAAA-MM-DD-descricao` -> `develop` -> `homolog` -> `main`, sempre por Pull Request. A `main` exige a aprovação de outro integrante. Commits seguem [Conventional Commits](https://www.conventionalcommits.org/), em português.
