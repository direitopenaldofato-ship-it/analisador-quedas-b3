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
| `js/acesso.js` | Usuário e senha da tela de entrada, guardados só como resumo (veja abaixo). |
| `definir_senha.py` | Define ou tira a senha da tela de entrada pelo computador. |

A carteira fica no próprio navegador (`localStorage`), no mesmo formato de código do app
(`PETR4:10:31.5:2024-02-01|ITSA4:100:9.8`). Dá para copiar o código do app e colar no site, e vice-versa.
Nada é enviado a nenhum servidor.

## Abas

Hoje · Ações em promoção · Minha carteira (com o comparativo com o CDI e o Ibovespa) · Sr. Mercado × valor ·
Dividendos (Bazin) · Ranking de quedas · Quedas por setor · Análise individual · Lições dos livros.
Em **⚙️ Ajustes** você escolhe entre os setores do BESST e todos os setores.

## Tela de entrada (login)

O site abre numa tela de entrada com usuário, senha, **Lembrar-me** (o aparelho fica conectado por 30 dias)
e a verificação "Sou investidor, não especulador". Em ⚙️ Ajustes aparece quem entrou e o botão **Sair**.

- **Primeiro acesso:** enquanto `js/acesso.js` estiver sem senha, a tela pede para criar o usuário e a senha.
  Eles passam a valer neste aparelho, e a tela oferece o arquivo `acesso.js` para baixar.
- **Senha para todos os aparelhos:** envie esse `acesso.js` para a pasta `site/js` do GitHub
  (Add file › Upload files › Commit changes) ou, no computador, rode `python site/definir_senha.py`
  e faça o push. A senha do arquivo vale para todos e passa na frente da senha criada no aparelho.
- **Trocar ou esqueceu a senha:** botão 🔑 ou "Recuperar senha", que geram um novo `acesso.js`.
  Para tirar a senha: `python site/definir_senha.py --desligar`.
- **Segurança:** a senha nunca é gravada. O arquivo guarda só um resumo PBKDF2-SHA256 (300 mil rodadas)
  do usuário e da senha. Depois de 5 erros, a tela espera 30 segundos.
- **Limite:** o site é estático, então a senha é conferida no próprio navegador. Ela barra quem abre o site,
  mas quem souber o endereço dos arquivos de dados consegue baixá-los direto. São dados públicos
  (Yahoo, CVM e B3); a sua carteira fica só no seu aparelho.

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
- Publicado no GitHub Pages a partir do branch `site-navegador`, o site fica no endereço
  `https://<usuário>.github.io/analisador-quedas-b3/site/`, e cada push nesse branch atualiza o site.
