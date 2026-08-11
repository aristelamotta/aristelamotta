# Baixar os autos completos (PDFs) no PJe e no eSAJ

A API Pública do DataJud entrega **dados e movimentações**, mas **não** os PDFs das
peças. Para o inteiro teor (petição inicial, contestação, sentença, laudos etc.) é
preciso baixar dos sistemas dos tribunais. Esses sistemas exigem **login e/ou
certificado digital** e às vezes **CAPTCHA**, então o processo é **semi-manual** —
esta skill orienta os passos e organiza os arquivos; ela não faz login por você.

> Baixe apenas processos aos quais você tem acesso legítimo (parte, advogada
> habilitada, ou processo público). Nunca commite os PDFs no repositório.

## Onde salvar (importante para a busca semântica)

Salve os PDFs assim:

```
autos/
  00012345620225020001/      ← número do processo (só dígitos)
    01-peticao-inicial.pdf
    02-contestacao.pdf
    03-sentenca.pdf
```

Depois rode `extrair_texto.py autos/ --saida textos/` e a skill `busca-semantica`
indexa a pasta `textos/`.

## PJe (TRTs — Justiça do Trabalho, e alguns TJs/TRFs)

1. Acesse o PJe do tribunal (ex.: `pje.trt2.jus.br` para o TRT-2) e faça login com
   certificado digital ou usuário/senha (advogada habilitada nos autos).
2. Abra o processo pelo número (menu **Consulta** / **Painel do Advogado**).
3. Autos completos em PDF único: no cabeçalho do processo, use **"Autos"** →
   **"Baixar em PDF"** (ou o ícone de impressora/PDF). Selecione o intervalo de
   documentos desejado e gere o PDF.
4. Peças avulsas: na aba de documentos, clique em cada peça e use **"Baixar"**.
5. Salve em `autos/<numero>/` com nomes que ajudem a identificar (ex.:
   `03-sentenca.pdf`).

Dica: processos volumosos podem gerar o PDF de forma assíncrona ("documento sendo
preparado") — aguarde a notificação e baixe pelo link gerado.

## eSAJ (TJSP e vários outros TJs — Justiça Estadual)

1. Acesse o eSAJ (ex.: `esaj.tjsp.jus.br`) e faça login (certificado ou
   usuário/senha) como advogada cadastrada.
2. **Consulta Processual** → informe o número → abra os autos.
3. Use **"Pasta Digital"** / **"Autos digitais"**: marque as peças (ou "selecionar
   tudo") e clique em **"Gerar PDF"** / **"Baixar"**. Resolva o CAPTCHA se aparecer.
4. Salve o PDF em `autos/<numero>/`.

Em cópias integrais grandes, o eSAJ também pode preparar o arquivo em segundo plano;
baixe pelo link quando ficar pronto.

## Automação assistida com navegador (opcional, avançado)

Se quiser reduzir o trabalho repetitivo, é possível usar o Playwright para **abrir o
navegador e deixar VOCÊ fazer o login/certificado/CAPTCHA manualmente**, e então o
script coleta os links de download da página já autenticada. Peça para o Claude Code
montar esse fluxo com a skill de automação de navegador do ambiente. Evite tentar
automatizar o login com certificado ou burlar CAPTCHA — além de frágil, pode violar
os termos de uso do tribunal.

## PDFs escaneados (sem texto)

Alguns documentos antigos são imagens escaneadas e saem **vazios** na extração. Nesse
caso, rode OCR antes de indexar — o ambiente tem a skill `pdf`, que faz OCR e torna o
PDF pesquisável. Depois é só rodar `extrair_texto.py` de novo.
