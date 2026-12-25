# 🎭 Senhor Mercado no navegador

Versão em site do app **Senhor Mercado · Maníaco depressivo**. É feita só de HTML, CSS e JavaScript
e não precisa de servidor Python nem de internet. O app Streamlit continua igual: este site fica na
pasta `site/` e não altera nenhum arquivo do app.

## Como funciona

| Parte | O que faz |
|---|---|
| `gerar_dados.py` | Roda a mesma análise do app (Graham, Bazin, Sr. Mercado, ranking, setores, dividendos, CVM e B3) e grava o resultado em `dados/`. |
| `dados/dados.js` | Resumo de todas as ações, Ibovespa, CDI, agenda de proventos, lições e quiz (cerca de 0,9 MB). |
| `dados/acoes/TICKER.js` | Detalhe de cada ação: gráfico de 5 anos, parecer, "Por que caiu", documentos da CVM, proventos da B3. Cada arquivo só é carregado quando você abre a ação. |
| `index.html`, `css/`, `js/` | O site. Os gráficos são desenhados no próprio navegador, sem bibliotecas externas. |

A carteira fica no próprio navegador (`localStorage`), no mesmo formato de código do app
(`PETR4:10:31.5:2024-02-01|ITSA4:100:9.8`). Dá para copiar o código do app e colar no site, e vice-versa.
Nada é enviado a nenhum servidor.

## Abas

Hoje · Ações em promoção · Minha carteira (com o comparativo com o CDI e o Ibovespa) · Sr. Mercado × valor ·
Dividendos (Bazin) · Ranking de quedas · Quedas por setor · Análise individual · Lições dos livros.
Em **⚙️ Ajustes** você escolhe entre os setores do BESST e todos os setores.

## Como testar

1. Instale as dependências do app (uma vez):

   ```bash
   pip install -r requirements.txt
   ```

2. Gere os dados (cerca de 1 minuto; repita sempre que quiser cotações novas):

   ```bash
   python site/gerar_dados.py
   ```

   Opções: `--rf 12` (renda fixa de referência, % a.a.), `--dy 6` (yield mínimo de Bazin, %),
   `--receita 4` (receita mínima de Graham, R$ bi) e `--extras MXRF11,WEGE3` (ações fora da lista
   padrão, por exemplo as da sua carteira).

3. Abra o site, de um destes jeitos:

   - **Com servidor local (recomendado):**

     ```bash
     python -m http.server 8000 -d site
     ```

     e abra <http://localhost:8000> no navegador.

   - **Sem servidor:** dê dois cliques em `site/index.html`. Funciona direto do arquivo.

   - **No iPhone, na mesma rede Wi-Fi do computador:**

     ```bash
     python -m http.server 8000 -d site --bind 0.0.0.0
     ```

     e abra `http://IP-DO-COMPUTADOR:8000` no Safari. O IP aparece em
     Ajustes do sistema › Wi-Fi › Detalhes, no Mac, ou com `ipconfig`, no Windows.

4. Para parar o servidor, use `Ctrl + C` no terminal.

## O que conferir

- **Hoje:** painel do Ibovespa e aviso de feriado ou pregão; "Para estudar hoje".
- **Minha carteira:** toque em "Carregar um exemplo", ou cole o código da carteira do app.
  Depois veja a Valorização × CDI × Ibovespa (1M, 3M, 6M, 12M, No ano) e passe o dedo no gráfico.
- **Análise individual:** escolha a ação no seletor. O detalhe carrega em seguida.
- **Ajustes:** troque para "Todos os setores" e veja as listas mudarem.

## Limites

- Os dados são uma foto do momento em que `gerar_dados.py` rodou. O site mostra a data no topo.
- Uma ação da carteira que não esteja nos dados aparece como "Sem dados". Gere de novo com
  `--extras TICKER`.
- A atualização automática da carteira pelo Open Finance (Pluggy) existe só no app, porque ela
  precisa de segredos guardados no servidor.
- O site não está publicado em lugar nenhum. Para publicar, seria preciso hospedar a pasta `site/`
  (por exemplo, no GitHub Pages), o que não foi feito.
