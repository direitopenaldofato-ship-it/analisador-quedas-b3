# Analisador de Quedas — B3, à luz de Graham e Bazin

App (Streamlit) que varre as ações do Ibovespa, mostra quais estão caindo e diz, pelos critérios de
*O Investidor Inteligente*, se a queda abriu uma **margem de segurança** ou se é só o Sr. Mercado nervoso.

## Filosofia de Graham no app
- **Sr. Mercado × valor** (cap. 8 e 20): gráfico queda desde a máxima × margem de Graham, com a leitura de cada ação
  ("Sr. Mercado deprimido: oportunidade a estudar", "Caiu, mas ainda sem margem", "Evitar: queda sem lucro").
  - **Humor do Sr. Mercado**: índice de 0 (eufórico) a 100 (deprimido) feito com a fatia de ações abaixo da média
    de 200 dias, a queda mediana desde a máxima e a queda do Ibovespa, com histórico desde 2022, comparação com
    o passado, rendimento dos lucros contra a renda fixa e queda por setor (`sr_mercado.py`).
  - **Deprimidas**: cada ação com minigráfico de 1 ano, preço máximo de compra, origem da queda (mercado, setor ou
    empresa), checagem do valor (lucro e dividendos contra os anos anteriores) e nota de oportunidade de 0 a 100.
  - **Na fila** (boas empresas que ainda não caíram) e **Armadilhas** (caíram sem valor por trás).
- **7 critérios do investidor defensivo** (cap. 14) e **critérios do empreendedor** (cap. 15), com checklist por ação.
- **Número de Graham** √(22,5 × LPA × VPA), rendimento dos lucros comparado com a renda fixa e **net-nets**
  (preço abaixo do capital de giro líquido).
- Aviso de **diversificação** (10 a 30 ações) e aba **Lições de Graham**.
- Limitação: o Yahoo Finance traz só ~4 anos de balanços (Graham pedia 10); o app diz isso em cada critério.
- **Histórico de dividendos** (critério 4): as fontes só guardam proventos desde cerca de 2008. Quando a empresa
  pagou em todos os anos disponíveis (15 a 19), o critério fica neutro (❔ "para confirmar") em vez de reprovar por
  falta de dados; o cartão mostra os 20 anos em casas (pagou, não pagou, sem dados) e o ano a conferir no site de RI.

## Menu lateral
- Quadro com o estado dos dados (ações com dados, última cotação, hora do download, fontes) e resumo dos filtros
  ativos com quantas ações passam neles.
- Seções recolhíveis: universo de ações, critérios dos livros (com a conta do preço teto ao vivo), filtros de
  queda, exibição e dados, e um guia rápido de uso.
- Botões "Limpar filtros", "Atualizar dados agora" e "Restaurar padrões".

## Painel do topo
- Ibovespa com variação do dia, do mês e de 12 meses, minigráfico de 3 meses e situação do pregão (`painel.py`).
- Quantas ações sobem e caem hoje, humor do Sr. Mercado, resumo do dia em uma frase e as maiores altas e quedas.
- Cartões clicáveis (em promoção, os dois livros, Sr. Mercado deprimido, −20% da máxima) e indicadores técnicos
  recolhidos em "Mais indicadores do dia".

## Ranking de quedas
- Período escolhido na própria aba (hoje, 5 dias, 1/3/6/12 meses, desde a máxima ou pontuação), filtros rápidos
  (aprovadas pelos livros, sobrevendidas, abaixo da MM200, volume alto, perto da mínima) e setor.
- Cartões com minigráfico, comparação com o Ibovespa, sinais técnicos, leitura pelos livros, **raridade da queda**
  no histórico de 5 anos da própria ação e **o que aconteceu 3 meses depois** de quedas parecidas (`ranking.py`).
- **Mapa de calor** ação × período e tabela completa com CSV.

## Quedas por setor
- Variação mediana de cada setor no período escolhido, com a linha do Ibovespa para comparar (`setores.py`).
- Cartão por setor: setor × Ibovespa em minigráfico, % das ações em queda e abaixo da MM200, yield, P/L, P/VPA,
  margem de Graham, aprovadas pelos livros e leitura (queda generalizada ou concentrada), com as ações clicáveis.
- **Rotação setorial** (tendência de 3 meses × momento de 1 mês contra o Ibovespa), evolução base 100 e mapa
  queda × RSI.

## Lições dos livros
- 16 lições (8 de Graham, 7 de Bazin e o encontro dos dois), cada uma com a ideia, a explicação, como o app a
  aplica e **quais ações a ilustram hoje**, com os tickers clicáveis (`licoes.py`).
- Quadro comparativo Graham × Bazin, **checklist dos dois livros** para qualquer ação, **calculadoras** do número de
  Graham e do preço teto de Bazin, **teste** de 8 perguntas e glossário.

## Análise individual
- Ficha no topo com preço, variações, **nota de 0 a 100**, situação em cada livro e posição no setor.
- **Raio-X em 6 notas** (margem de Graham, qualidade, lucro × renda fixa, yield, preço × teto e desconto): cada nota
  vira uma pergunta simples ("Está barata pela conta de Graham?") com barra de 0 a 100, a régua do que significam 0,
  50 e 100, o número real por trás e a comparação com a ação típica do setor; o radar fica opcional. Tabela
  **entre os pares** (`ficha.py`).
- Histórico da ação nos alertas, links para ir além, botões ‹ › para passar de uma ação a outra e modo
  **Comparar duas** (radar sobreposto, critérios lado a lado e preço base 100).
- **O que Graham diria**: veredito do livro, a empresa é sólida? (7 critérios do cap. 14, com placar, e o perfil
  empreendedor do cap. 15), o preço é bom? (conta do número de Graham, P/L, P/VPA, lucros × renda fixa, cap. 20),
  o Sr. Mercado (cap. 8) e a lição para o caso.
- **Pontos fortes e de atenção** por tema (lucro, solidez, dividendos, preço, mercado e notícias), cada um com o
  porquê e o peso para os livros (●●●), lucro do último trimestre, rentabilidade, P/L contra o setor e notícia
  negativa na CVM; no topo, o saldo entre forças e riscos, a maior força e o maior risco.
- **Quando reavaliar**: escada com os preços que mudam a decisão (comprar até, nº de Graham, preço teto, limite
  de Bazin, máxima e mínima de 52 semanas) e onde está o preço de hoje; o dividendo mínimo para manter a ação; os
  sinais de alerta e como estão hoje; a data-limite do próximo balanço na CVM; e a tabela "E se cair mais?".
- **Simular compra**: para o valor que você digitar, quantas ações, dividendos por ano e por mês, se o preço
  está dentro do limite dos livros, quanto valem pelo número de Graham, cenários de preço (máxima, nº de Graham,
  queda de 20%), compra em 3 partes e o efeito em Minha carteira (preço médio e peso).
- **O que Bazin diria**: veredito do livro, dividend yield de cada ano em barras com a marca de 6%, conta do preço
  teto, critérios com placar, quanto R$ 10.000 renderiam, quando ele venderia e a lição para o caso.

## Por que a ação caiu
- Na análise de cada ação (e em uma linha nos cartões de Ações em promoção), separa a queda em partes:
  Ibovespa, setor além do Ibovespa e só da empresa (`queda.py`).
- Mostra os piores pregões, com dividendos que saíram da cotação e os documentos entregues à CVM perto de cada dia.
- Lista fatos relevantes, comunicados, avisos aos acionistas e resultados do período, com link para o documento
  original (dados abertos da CVM, gravados em `data/cvm_documentos.json` todo dia pelo GitHub Actions).
- Gráfico "o que aconteceu" (ação × Ibovespa × setor, com comunicados e dividendos marcados), comparação com cada
  ação do setor e perda real somando os dividendos.
- Assunto de cada documento pelo título (resultado, dividendos, rating, oferta de ações, processo, troca na diretoria,
  esclarecimento de notícia…), com destaque para os que costumam derrubar o preço.
- Lucro do último trimestre e dos últimos 12 meses, pelos ITR da CVM.
- Veredito (parece o Sr. Mercado, queda do mercado ou do setor, queda própria, notícia negativa ou motivo nos números)
  e a lista do que conferir antes de decidir. Na aba Ranking, o panorama de por que as ações estão caindo.

### Explicação da IA (CVM e B3)

Nos cartões, a linha **🔍 Por que caiu** abre uma janela com a explicação escrita por IA (Claude, da Anthropic).
A IA recebe só os dados que o app já reuniu (preços, balanços e comunicados entregues à CVM, com os resumos dos
documentos, e os proventos da B3) e escreve: o que aconteceu com o preço, o que a CVM mostra, o que a B3 mostra, a
leitura pelos livros e o que conferir antes de decidir. Cada explicação fica guardada por 6 horas e há um limite de
60 explicações novas por dia (o app é público).

Para ligar, crie uma chave da API em platform.claude.com (o uso é pago) e cole nos Secrets do Streamlit:

```toml
[anthropic]
api_key = "sua-chave"
# limite_dia = 60
```

Sem a chave, a janela mostra a leitura automática do app.

## Minha carteira
- Cadastre cada compra (ação, quantidade, preço pago); o app soma as quantidades e calcula o preço médio (`carteira.py`).
- Patrimônio, resultado, variação do dia, dividendos estimados por ano e por mês e yield sobre o custo.
- Para cada ação, o que os livros fariam hoje: **pode comprar mais**, **manter**, **atenção** ou **avaliar venda**
  (regra de venda de Bazin, prejuízo, dívida alta, preço bem acima do nº de Graham), com os motivos, uma régua
  com preço pago × preço de hoje × preço máximo de compra e ordenação por veredito, peso, resultado ou renda.
- **Saúde da carteira**: nota de 0 a 100 com checklist (número de ações, maior setor, maior posição, parte em
  ações aprovadas, yield sobre o custo e sinais de venda).
- **Proventos da carteira** (B3): o que está a receber, datas com à frente e quanto entrou por mês nos últimos
  12 meses, multiplicados pelas suas quantidades.
- Distribuição por setor e por ação (contra a cota igual de Bazin) e sugestão do **próximo aporte** em cotas iguais.
- A carteira é salva sozinha a cada mudança no armazenamento local (localStorage) do aparelho, com cópia num cookie
  (nada é salvo no servidor nem no GitHub). Se a carteira guardada ainda não carregou quando você adiciona uma compra,
  o app junta as duas em vez de apagar a antiga. Backup por **código da carteira** (copiar e colar) ou CSV.
- **Open Finance (atualização automática)** (`openfinance.py`): com o **Meu Pluggy** (gratuito para uso pessoal), a
  carteira se atualiza sozinha com as posições da corretora, sem senha nenhuma passar pelo app. Você conecta a corretora
  em meu.pluggy.ai, ativa o "Acesso à API" e coloca nos **Secrets** do Streamlit:
  ```toml
  [pluggy]
  client_id = "..."
  client_secret = "..."
  item_ids = ["..."]
  pin = "..."
  ```
  O PIN autoriza cada aparelho uma vez (cookie com um resumo do PIN, 400 dias). A cada abertura o app aplica as
  compras e vendas da corretora: ações novas entram com o preço das operações (ou do valor aplicado), vendas mantêm o
  preço médio, ações zeradas saem e as cadastradas só no app ficam como estão.
- **Balanços e comunicados (CVM e B3)**: em cada cartão, o último balanço entregue à CVM, os documentos da CVM dos
  últimos 30 dias e o provento anunciado na B3 com o valor para a sua quantidade. Uma seção resume a temporada de
  balanços da carteira (quantas empresas lucraram mais que no ano anterior e alertas da CVM), o **lucro que é seu**
  (quantidade × lucro por ação de 12 meses), quanto vira dividendo e quanto fica na empresa, o lucro sobre o custo,
  uma tabela por ação e o feed de novidades oficiais das suas ações nos últimos 30 dias.
- **Rentabilidade × CDI × Ibovespa**: com a data de cada compra (data média, pesada pelo valor), o app compara o
  resultado da carteira (preço + proventos) com o que o mesmo dinheiro teria rendido no CDI (série diária do Banco
  Central, com cópia diária em `data/cdi.json`) e no Ibovespa, nas mesmas datas: % do CDI, taxa ao ano (TIR),
  gráfico da evolução e tabela por ação (`rentabilidade.py`). A data entra no formulário de compra, na importação da
  B3 (extrato de Negociação) ou em “Datas das compras”.
- **Importar da B3**: a API da Área do Investidor só é liberada para instituições credenciadas, então o app lê os
  extratos em Excel que você baixa lá (Posição, Negociação ou Movimentação). A quantidade vem da posição e o preço
  médio das compras e vendas (vendas saem pelo preço médio; desdobramentos e bonificações entram com custo zero).
  Você revisa numa tabela e escolhe substituir a carteira ou atualizar só aquelas ações. FIIs e ETFs vêm
  desmarcados. O arquivo não é guardado.

## Hoje (o que fazer hoje)
Primeira aba: junta numa tela só o que pede ação ou atenção (`hoje.py`).
- **Suas ações pedem atenção**: veredito “avaliar venda” dos livros, ações suas que saíram da lista de compras,
  quedas fortes no dia e pontos de atenção.
- **Agenda**: data com nos próximos 10 dias nas suas ações (quanto você recebe) e pagamentos dos próximos 30 dias.
- **Oportunidades**: ações que entraram na lista de promoções na semana, suas ações que ainda estão baratas (para o
  próximo aporte), aprovadas quase entrando na lista e data com de aprovadas por Bazin que ainda dá tempo de pegar.
- Resumo da carteira no dia; quando nada pede ação, a tela diz isso.

## Ações em promoção
- Destaque do dia, ordenação (nota, folga, yield, queda), filtros (os dois livros, Graham, Bazin, Sr. Mercado
  deprimido, novas na semana) e setor.
- Três formas de ver: **cartões** com régua de preço (hoje × comprar até × máxima de 52 semanas), nota, critérios
  cumpridos em cada livro, desde quando está na lista e quanto variou, se já está na sua carteira, próxima data com,
  motivos e pontos de atenção; **lista rápida** (uma linha por ação); e **mapa** (folga × yield, tamanho pela nota).
- **Dados oficiais em cada cartão** (`oficiais.py`): último balanço trimestral entregue à CVM (lucro do trimestre contra
  o mesmo do ano anterior e de 12 meses), documentos da CVM dos últimos 30 dias (o mais importante primeiro, com link) e
  proventos anunciados na B3 (próxima data com ou último anúncio). Filtros **Lucro em alta (CVM)**, **Sem alerta na
  CVM** e **Provento anunciado (B3)**, ordem **Lucro crescendo mais (CVM)**, e o lucro do trimestre na lista rápida.
- **Resumo de cada documento da CVM** (`resumos_cvm.py`): a atualização diária baixa o PDF dos documentos dos
  últimos 45 dias, lê o texto e grava em `data/cvm_resumos.json` um resumo tirado do próprio documento (a frase em que a
  empresa diz o que comunica e as seguintes, sem cabeçalho jurídico). Os links abrem no visualizador da CVM
  (`frmExibirArquivoIPEExterno`), porque o link de download dos dados abertos dá erro no Safari do iPhone.
- **Novidades oficiais (CVM e B3)**: feed dos últimos 15 dias com os documentos entregues à CVM e os proventos
  anunciados na B3 pelas ações da lista, com o assunto em cores e a opção de ver só o que pede atenção.
- **Na mira**: aprovadas que ainda precisam cair para entrar na lista; **Saíram da lista** nos últimos 30 dias, com o
  motivo (preço passou do máximo ou deixou de passar nos critérios) (`promocao.py`).
- Carteira em cotas iguais (Bazin) ou com peso pela nota, renda mensal estimada e concentração por setor.

## Sistema de Décio Bazin (*Faça Fortuna com Ações*)
- Aba **Dividendos (Bazin)**: dividend yield de 12 meses e dos 3 últimos anos, **preço teto** (dividendo × 16,67,
  ou seja, yield de 6%), margem até o teto, classificação e regra de venda (yield abaixo do mínimo por 2 anos).
- **Carteira em cotas iguais**: digite o valor e o app divide entre as aprovadas, com dividendos esperados.
- **Nota Bazin** (0 a 100: renda, constância, preço e solidez) e cartões com dividendos ano a ano, anos seguidos
  pagando, crescimento, payout, tendência e próximos proventos; listas **Aprovadas**, **Quase lá** (boas pagadoras
  acima do teto) e **Bazin venderia** (yield abaixo do mínimo há 2 anos) (`dividendos.py`).
- **Bazin hoje**: resumo no topo com quantas passam, yield médio contra a renda fixa, as melhores notas, a próxima
  data com e quem está na regra de venda.
- **Sua carteira pela ótica de Bazin**: renda estimada, yield sobre o custo e, para cada ação, se Bazin manteria,
  compraria mais ou venderia (com o critério que falha).
- **Agenda de proventos** da B3: data com e pagamento, com destaque para o que ainda dá tempo de garantir e quanto
  você recebe pelas ações da sua carteira.
- **Preço teto × preço de hoje** em réguas (faixa verde até o teto, ponto no preço) e **calendário de pagamentos**
  (meses em que cada aprovada pagou no último ano), com uma combinação que cobre o máximo de meses.
- Carteira em cotas iguais com a **renda mês a mês** e simulador da **bola de neve** (reinvestir os dividendos).
- Selo **Graham + Bazin** para quem passa nos dois testes; a lista do Sr. Mercado deprimido mostra os dois primeiro.
- Na análise individual: checklist de Bazin, yield ano a ano e linha do preço teto no gráfico.
  Os cartões dos critérios mostram os proventos mês a mês dos últimos 12 meses (com a comparação com os 12
  anteriores, o imposto dos JCP e o que já foi anunciado), a tabela ano a ano dividendo ÷ preço médio (com o ano
  corrente até agora e quando a janela de 3 anos fica limpa), os 10 últimos anos em casas, para onde vai o preço
  teto se o dividendo atual se repetir e o lucro do último trimestre.
  A aba **Renda e venda** traz a regra de venda de Bazin em lista (yield de 12 meses, yield do último ano, dois
  períodos seguidos abaixo do mínimo, lucro do trimestre, payout, dívida e o lembrete de que queda de preço não é
  motivo de venda), a agenda de proventos (o que ainda dá para garantir e o que já está garantido, com os meses em
  que a empresa costuma pagar), um simulador de renda com valor e renda mensal desejada (bruto, líquido de IR dos
  JCP, média de 3 anos e reinvestindo por 10 anos), a escada de preço para cada yield e os proventos da B3.

## Análise de quedas
- **Ranking de quedas**: dia, 5 dias, 1/3/6/12 meses, distância da máxima de 52 semanas e uma
  *pontuação de queda* (0–100) que combina tudo.
- **Sinais automáticos**: sobrevendida (RSI<30), correção (−20%) / bear market (−30%), abaixo da MM200,
  queda com volume alto, vários pregões seguidos em queda, perto da mínima de 52 semanas.
- **Quedas por setor** e mapa *distância da máxima × RSI*.
- **Análise individual**: candles com MM50/MM200, volume, RSI, gráfico de drawdown, alta necessária
  para voltar ao topo e as 10 maiores quedas diárias.
- Filtros por setor, queda mínima, RSI, MM200; tickers extras; exportação em CSV (formato Excel BR).

## Como rodar
Precisa de Python 3.10+ e internet.

```bash
pip install -r requirements.txt
streamlit run app.py
```
O navegador abre em http://localhost:8501. Os dados ficam em cache por 15 min (botão "Atualizar dados agora").

Dados: Yahoo Finance (via `yfinance`), com atraso de ~15 min. Ferramenta de estudo — não é recomendação de investimento.

## Usar no iPhone
O app detecta o celular e entra na **visão compacta**: cartões em 2 colunas, tabela com 5 colunas,
gráficos menores e que não "prendem" o dedo ao rolar. Dá para ligar e desligar essa visão no menu lateral (»).

Para ficar leve no celular, **só a aba aberta é calculada e enviada** (cada toque responde em cerca de meio segundo),
e a aba fica no endereço: tocar num ticker abre a análise e mantém você na mesma aba. Uma linha no topo mostra se
os dados estão em dia (cotações, proventos da B3, balanços da CVM) ou o que está atrasado e o que isso afeta. O
workflow `acordar.yml` abre o app a cada 4 horas, para o Streamlit Cloud não colocá-lo para dormir (o que faz a
primeira abertura demorar).

Para abrir no iPhone em qualquer lugar, publique de graça no **Streamlit Community Cloud**:
1. Coloque esta pasta num repositório do GitHub (`app.py` na raiz).
2. Entre em https://share.streamlit.io com sua conta do GitHub → **Create app** → escolha o repositório,
   branch `main` e arquivo `app.py` → **Deploy**.
3. Abra o endereço gerado (`https://<nome>.streamlit.app`) no Safari do iPhone →
   botão **Compartilhar** → **Adicionar à Tela de Início**. Ele passa a abrir como um app, com ícone próprio.

Alternativa sem publicar: rode `streamlit run app.py` no computador e, com o iPhone no mesmo Wi-Fi,
abra o endereço "Network URL" que o terminal mostra (ex.: `http://192.168.0.10:8501`).

## Alertas no iPhone

Um robô no GitHub Actions (`.github/workflows/alertas.yml`) roda `alertas.py` em todo dia útil às 13h17 e às 18h23 (horário de Brasília). Quando uma ação dos 5 setores do BESST **entra** na lista do Sr. Mercado deprimido, ele manda uma notificação pelo [ntfy](https://ntfy.sh). O estado da lista fica em `alertas/estado.json` e o histórico em `alertas/historico.csv`.

Para receber os avisos: instale o app **ntfy** na App Store, toque em **+** e assine o tópico `quedas-b3-fb2ecbbaba94`. Para usar um tópico privado, crie o secret `NTFY_TOPIC` no repositório.

## Fontes de dados

| Dado | Fonte principal | Reserva |
|---|---|---|
| Lucros anuais (10 anos), receita e balanço | **CVM** — demonstrações DFP e ITR ([dados.cvm.gov.br](https://dados.cvm.gov.br)) | Yahoo, Investidor10 |
| Proventos dos últimos ~12 meses (data com e valor por ação) | **B3** — página de proventos de cada empresa | Yahoo, Investidor10 |
| Dividendos dos anos anteriores | Yahoo Finance | Investidor10 |
| Cotações, LPA e VPA | Yahoo Finance | Investidor10 |

Os dados da CVM e da B3 são baixados todo dia às 6h37 (Brasília) pelo workflow `.github/workflows/dados.yml`,
que roda `atualizar_dados.py` e salva `data/cvm_fundamentos.json` e `data/proventos_b3.json` no repositório.
O app e os alertas só leem esses arquivos, então ficam rápidos e não dependem de a CVM ou a B3 estarem no ar.
Como a B3 mostra só cerca de um ano de proventos, o arquivo vai acumulando o histórico a cada execução.

Detalhes: o lucro é o atribuído aos sócios da controladora (consolidado; individual quando a empresa não
publica consolidado); a dívida de longo prazo é a conta "Empréstimos e Financiamentos" do passivo não
circulante; restituições de capital não contam como provento.

O menu lateral mostra quantas ações usaram cada fonte, e a análise individual diz as fontes de cada ação.
