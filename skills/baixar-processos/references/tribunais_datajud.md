# Tribunais da API Pública do DataJud

O `datajud.py` descobre o tribunal automaticamente a partir dos dígitos **J.TR**
do número único CNJ. Use esta tabela para conferir ou para passar `--tribunal`
manualmente quando precisar.

## Como o número CNJ codifica o tribunal

Formato: `NNNNNNN-DD.AAAA.J.TR.OOOO`

- **J** (1 dígito) — segmento do Judiciário
- **TR** (2 dígitos) — tribunal dentro do segmento

| J | Segmento | Como vira o alias |
|---|---|---|
| 3 | Superior Tribunal de Justiça | `api_publica_stj` |
| 4 | Justiça Federal | `api_publica_trf{TR}` (TR=00 → STJ) |
| 5 | Justiça do Trabalho | `api_publica_trt{TR}` (TR=00 → `api_publica_tst`) |
| 6 | Justiça Eleitoral | `api_publica_tse` (TR=00) ou `api_publica_tre_{uf}` |
| 7 | Justiça Militar da União | `api_publica_stm` |
| 8 | Justiça Estadual | `api_publica_tj{uf}` |
| 9 | Justiça Militar Estadual | `api_publica_tjm{uf}` (só MG, RS, SP) |

> O STF (J=1) **não** está na API Pública do DataJud.

## TR → UF (Justiça Estadual, J=8) e Eleitoral (J=6)

Ordem alfabética da UF, conforme a numeração única:

| TR | UF | Alias estadual |
|----|----|----------------|
| 01 | AC | api_publica_tjac |
| 02 | AL | api_publica_tjal |
| 03 | AP | api_publica_tjap |
| 04 | AM | api_publica_tjam |
| 05 | BA | api_publica_tjba |
| 06 | CE | api_publica_tjce |
| 07 | DF | api_publica_tjdft |
| 08 | ES | api_publica_tjes |
| 09 | GO | api_publica_tjgo |
| 10 | MA | api_publica_tjma |
| 11 | MT | api_publica_tjmt |
| 12 | MS | api_publica_tjms |
| 13 | MG | api_publica_tjmg |
| 14 | PA | api_publica_tjpa |
| 15 | PB | api_publica_tjpb |
| 16 | PR | api_publica_tjpr |
| 17 | PE | api_publica_tjpe |
| 18 | PI | api_publica_tjpi |
| 19 | RJ | api_publica_tjrj |
| 20 | RN | api_publica_tjrn |
| 21 | RS | api_publica_tjrs |
| 22 | RO | api_publica_tjro |
| 23 | RR | api_publica_tjrr |
| 24 | SC | api_publica_tjsc |
| 25 | SE | api_publica_tjse |
| 26 | SP | api_publica_tjsp |
| 27 | TO | api_publica_tjto |

> Observação: o DF usa o alias `api_publica_tjdft`. Se a detecção automática errar
> em algum tribunal específico, passe o alias correto em `--tribunal` (sem o prefixo
> `api_publica_`, ex.: `--tribunal tjdft`).

## Justiça do Trabalho (J=5)

`TR` = número da região do TRT (1 a 24) → `api_publica_trt{n}` (sem zero à esquerda).
Exemplos: TRT da 2ª Região (SP capital) = `api_publica_trt2`; 15ª (Campinas) =
`api_publica_trt15`. TR=00 → `api_publica_tst`.

## Justiça Federal (J=4)

`TR` = região do TRF (1 a 6) → `api_publica_trf{n}`.

## Exemplos rápidos

| Número (J.TR) | Detecta | Alias |
|---|---|---|
| `...2022.5.02...` | Trabalho, TRT2 | api_publica_trt2 |
| `...2021.8.26...` | Estadual, SP | api_publica_tjsp |
| `...2020.8.19...` | Estadual, RJ | api_publica_tjrj |
| `...2019.4.03...` | Federal, TRF3 | api_publica_trf3 |

## Referência oficial

Documentação e lista completa de endpoints: Wiki da API Pública do DataJud, no
portal do CNJ (`datajud-wiki.cnj.jus.br`). A chave de acesso pública usada pelo
script é a mesma divulgada nessa documentação.
