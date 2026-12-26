# Análise do projeto base da FIAP X

Análise do `projeto-fiapx.zip` em 26/12/2026, por leitura do código e execução em container (1,5 CPU, 2 GB).

## O que ele é

Um único arquivo Go (`main.go`, 496 linhas, framework Gin) com página web embutida, chamando o ffmpeg 6.1.1. Sem banco, fila, login ou testes.

| Rota | O que faz |
|---|---|
| `GET /` | Página de envio e lista de arquivos |
| `POST /upload` | Recebe o vídeo, processa e só então responde |
| `GET /api/status` | Lista todos os .zip da pasta `outputs` |
| `GET /download/:filename` | Baixa o .zip |
| `/uploads` e `/outputs` | Pastas expostas publicamente |

## Comportamento a preservar

- Uma imagem por segundo de vídeo (`ffmpeg -vf fps=1`), em PNG e na resolução original.
- Nomes `frame_0001.png`, `frame_0002.png`..., na raiz do .zip.
- Formatos: mp4, avi, mov, mkv, wmv, flv e webm, sem diferenciar maiúsculas. A mensagem de erro só cita os quatro primeiros.
- Referência para testes: [`video-referencia.mp4`](video-referencia.mp4) (10,6 s, 640x360) gera 11 imagens, em [`resultado-referencia.zip`](resultado-referencia.zip).

## Resultado dos testes

| Teste | Resultado |
|---|---|
| Vídeo de 10,6 s | 11 imagens |
| Nome com acento e espaço; extensão maiúscula | Funcionam |
| Vídeo de 0,4 s | Erro: nenhuma imagem extraída |
| Arquivo falso, truncado ou só com áudio | Erro com a saída crua do ffmpeg, mas HTTP 200 |
| Extensão .mpg | HTTP 400 |
| Dois usuários enviando no mesmo segundo | **5 de 5 rodadas com um envio perdido; em 4, o .zip do outro veio com imagens misturadas** |
| 20 s em 1080p | 5,0 s |
| Container derrubado no meio | Envio perdido; vídeo e temporários ficam no disco |
| Baixar vídeo de outro usuário sem login | Permitido (HTTP 200) |

## Problemas e onde o plano resolve

| Problema | Causa | Tarefa |
|---|---|---|
| Mistura imagens e perde envios simultâneos | Pasta temporária e .zip identificados só por data e hora em segundos (`main.go:94`, `129`, `160`) | F5-16, F5-19, F5-20 |
| Queda perde o vídeo | Processa dentro da requisição (`main.go:117`), sem registro | F5-03, F5-16, F5-21 |
| Sem limite de processamentos nem de tamanho | Um ffmpeg por requisição, sem fila | F5-16, F5-20 |
| Não escala | Arquivos no disco local | F5-05, F5-12 |
| Qualquer um vê os arquivos de todos | Sem login; pastas públicas (`main.go:48-49`) | F5-15, F5-17, F5-18 |
| Listagem só mostra sucessos | Lê a pasta de .zip; não há status (`main.go:254`) | F5-17 |
| Erro ilegível e com HTTP 200 | Repassa a saída do ffmpeg (`main.go:146`, `123`) | F5-21, F5-22 |
| Disco enche | Vídeos com erro e .zip nunca são apagados | F5-10, F5-19 |
| Formato validado só pela extensão | `main.go:281` | F5-16, F5-29 |
| Mensagem de erro inserida como HTML na página | `innerHTML` com a saída do ffmpeg, que inclui o nome do arquivo (visto no código, não explorado) | F5-23, F5-29 |
| Imagem de 852 MB, compilando a cada início | `golang` como imagem final e `go run` | F5-07, F5-09 |

## Ajustes sugeridos no board

1. **F5-16:** aceitar os sete formatos e validar o conteúdo, não só a extensão.
2. **F5-19:** pasta temporária e resultado identificados pelo ID do vídeo; comparar com a referência; ordem correta acima de 9.999 imagens (o base ordena por texto, visto no código).
3. **F5-20:** teste com dois vídeos de cores diferentes simultâneos, conferindo que as imagens não se misturam.
4. **F5-21:** traduzir os erros: arquivo inválido, sem faixa de vídeo, vídeo curto demais.

## Decisão para o grupo

Vídeo muito curto (testado com 0,4 s), hoje, dá erro. Proposta: extrair ao menos a primeira imagem.
