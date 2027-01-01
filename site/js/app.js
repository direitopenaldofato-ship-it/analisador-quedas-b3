/* Senhor Mercado (site): abas, ajustes e eventos. Cada aba é uma função em S.paginas que devolve HTML. */
(function () {
  "use strict";
  const S = window.S;
  const ABAS = [["hoje", "Hoje"], ["promocao", "Ações em promoção"], ["carteira", "Minha carteira"],
    ["sr-mercado", "Sr. Mercado × valor"], ["dividendos", "Dividendos (Bazin)"], ["ranking", "Ranking de quedas"],
    ["setores", "Quedas por setor"], ["acao", "Análise individual"], ["licoes", "Lições"]];
  const pag = document.getElementById("pagina");

  if (!S.D) {
    pag.innerHTML = `<div class="cartao tom" style="--c:var(--ambar)"><div class="tit">Faltam os dados do site</div>
      <p>Rode <code>python site/gerar_dados.py</code> na pasta do projeto e recarregue esta página.</p></div>`;
    return;
  }

  const rota = () => {
    const h = decodeURIComponent(location.hash.slice(1)) || "hoje";
    const i = h.indexOf("/");
    return i < 0 ? [h, ""] : [h.slice(0, i), h.slice(i + 1)];
  };

  function status() {
    const [est, txt] = S.fer.pregao();
    const rot = txt.split(":")[0], m = S.D.meta;
    const g = m.gerado ? S.dm(m.gerado.slice(0, 10)) + " às " + m.gerado.slice(11, 16) : "—";
    document.getElementById("status").innerHTML =
      S.chip((est === "aberto" ? "🟢 " : "⚪ ") + S.esc(rot), est === "aberto" ? "var(--verde)" : "var(--cinza)") +
      S.chip("📅 Cotações de " + S.dm(m.ultimo_pregao), "var(--azul)") +
      S.chip("🗂️ Dados gerados em " + g, "var(--cinza)") +
      S.chip(S.uni === "besst" ? "🧭 Setores do BESST" : "🧭 Todos os setores", "var(--roxo)");
    document.getElementById("status").title = txt;
  }

  S.render = (manter) => {
    if (document.body.classList.contains("trancado")) return;   // tela de entrada aberta
    const [p, arg] = rota();
    const ativa = S.paginas[p] ? p : "hoje";
    document.getElementById("abas").innerHTML = ABAS.map(([id, nome]) =>
      `<a href="#${id}" class="${id === ativa ? "on" : ""}"${id === ativa ? ' aria-current="page"' : ""}>${nome}</a>`).join("");
    const y = window.scrollY;
    S._g = {};
    try {
      pag.innerHTML = S.paginas[ativa].render(arg);
      if (S.paginas[ativa].apos) S.paginas[ativa].apos(pag, arg);
    } catch (e) {
      console.error(e);
      pag.innerHTML = `<div class="cartao tom" style="--c:var(--verm)"><div class="tit">Algo deu errado nesta aba</div><p class="mut">${S.esc(e.message)}</p></div>`;
    }
    document.title = (ABAS.find((a) => a[0] === ativa) || ["", ""])[1] + " · Senhor Mercado";
    if (manter) window.scrollTo(0, y);
    else {
      const topoAbas = document.getElementById("abas").offsetTop;
      if (window.scrollY > topoAbas) window.scrollTo(0, topoAbas);
      const a = document.querySelector(".abas a.on");
      if (a) a.scrollIntoView({ block: "nearest", inline: "center" });
    }
  };

  // ---------------------------------------------------------------- ajustes
  function gaveta(abrir) {
    const g = document.getElementById("gaveta"), v = document.getElementById("veu");
    const on = abrir == null ? !g.classList.contains("on") : abrir;
    g.classList.toggle("on", on); v.classList.toggle("on", on);
    if (!on) return;
    const m = S.D.meta, nB = S.D.universos.besst.tickers.length, nT = S.D.universos.todos.tickers.length;
    const ss = !S.app && S.acesso && S.acesso.config() && S.acesso.sessao();
    g.innerHTML = `<div class="linha"><b style="font-size:1.1rem">⚙️ Ajustes</b><button class="btn sec2 mini dir" data-ac="gaveta">Fechar ✕</button></div>
      ${ss ? `<h3>🔐 Acesso</h3><div class="cartao fino peq"><div class="linha"><div>Você entrou como <b>${S.esc(ss.u)}</b>.
        <br><span class="mut">${ss.lembrar ? "Este aparelho fica conectado por 30 dias." : "A sessão termina quando você fecha a aba."}</span></div>
        <button class="btn sec2 mini dir" data-ac="sair">🚪 Sair</button></div></div>` : ""}
      <h3>🧭 Universo de ações</h3>
      <div class="ok-op ${S.uni === "besst" ? "on" : ""}" data-ac="uni" data-v="besst"><span>${S.uni === "besst" ? "🔘" : "⚪"}</span><div><b>Só os setores do BESST</b>
        <small>Bancos, Energia elétrica, Seguros, Saneamento e Telecomunicações: os setores perenes de quem investe para receber dividendos (${nB} ações).</small></div></div>
      <div class="ok-op ${S.uni === "todos" ? "on" : ""}" data-ac="uni" data-v="todos"><span>${S.uni === "todos" ? "🔘" : "⚪"}</span><div><b>Todos os setores</b>
        <small>As ${nT} ações da composição aproximada do Ibovespa${m.extras && m.extras.length ? `, mais ${m.extras.join(", ")}` : ""}.</small></div></div>
      <h3>📚 Contas dos livros</h3>
      <div class="cartao fino"><div class="peq">📘 <b>Graham:</b> rendimento dos lucros comparado com <b>${S.num(m.rf, 2)}%</b> da renda fixa; empresa de bom tamanho fatura ao menos <b>${S.brlc(m.receita)}</b>.</div>
      <div class="peq" style="margin-top:6px">📗 <b>Bazin:</b> preço teto = dividendo anual × <b>${S.num(100 / m.dy, 2)}</b> (para render ${S.num(m.dy, 1)}% ao ano).</div></div>
      ${S.app ? "" : `<p class="cap">Para mudar essas taxas, gere os dados de novo com, por exemplo,<br><code>python site/gerar_dados.py --rf 13.25 --dy 6</code></p>`}
      <h3>🗂️ Dados</h3>
      <div class="cartao fino peq">Cotações do pregão de <b>${S.dmy(m.ultimo_pregao)}</b>, geradas em ${S.dmy(m.gerado.slice(0, 10))} às ${m.gerado.slice(11, 16)}.
        <br>${m.n} de ${m.pedidas} ações baixadas${m.faltando.length ? ` (faltaram ${m.faltando.join(", ")})` : ""}.
        <br>Balanços da CVM: ${m.cvm ? S.dmy(m.cvm.slice(0, 10)) : "—"} · Proventos da B3: ${m.b3 ? S.dmy(m.b3.slice(0, 10)) : "—"} · CDI: ${m.cdi ? S.dmy(m.cdi.slice(0, 10)) : "—"}</div>
      <p class="cap">${S.app ? S.textoAtualizacao() : "O site mostra uma fotografia dos dados. Para atualizar, rode <code>python site/gerar_dados.py</code> e recarregue a página."}</p>
      <h3>❓ Como usar</h3>
      <ul class="lim"><li>Comece em <b>Ações em promoção</b>: são as que os dois livros comprariam hoje.</li>
      <li>Toque num ticker para abrir a <b>análise completa</b>, com nota, Graham, Bazin e gráfico.</li>
      <li>Em <b>Sr. Mercado × valor</b> veja quem caiu muito e ainda tem margem de segurança.</li>
      <li><b>Dividendos (Bazin)</b> mostra o preço teto e a renda; <b>Lições</b> explica os conceitos.</li>
      <li>Sua carteira fica guardada só ${S.aqui} (nada é enviado para fora).</li></ul>`;
  }

  S.acoes.gaveta = () => gaveta();
  S.acoes.sair = () => S.acesso.sair();

  // app do iPhone: de onde vieram os dados e quando foi a última busca
  S.textoAtualizacao = () => {
    const a = window.SM_APP || {};
    const quando = a.busca ? new Date(a.busca) : null;
    const hora = quando && !isNaN(quando) ? quando.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";
    return (a.origem === "internet" ? "📥 Dados baixados da internet. " : "📦 Dados que vieram dentro do app. ") +
      "O app busca dados novos sozinho quando tem internet: o robô do GitHub gera várias vezes por dia em dia de pregão. " +
      "<b>Puxe a tela para baixo</b> para buscar agora." + (hora ? ` Última busca: ${hora.replace(",", " às")}.` : "");
  };
  S.acoes.uni = (el) => {
    S.uni = el.dataset.v;
    localStorage.setItem("site_uni", S.uni);
    gaveta(false);
    status();
    S.render(true);
  };

  // ---------------------------------------------------------------- eventos (delegação)
  document.addEventListener("click", (ev) => {
    const st = ev.target.closest("[data-st]");
    if (st) {
      const [k, ...v] = st.dataset.st.split("=");
      S.estado[k] = v.join("=");
      S.render(true);
      return;
    }
    const tg = ev.target.closest("[data-tg]");
    if (tg) {
      S.estado[tg.dataset.tg] = !S.estado[tg.dataset.tg];
      S.render(true);
      return;
    }
    const ac = ev.target.closest("[data-ac]");
    if (ac && S.acoes[ac.dataset.ac]) {
      ev.preventDefault();
      S.acoes[ac.dataset.ac](ac, ev);
    }
  });
  document.addEventListener("change", (ev) => {
    const el = ev.target;
    if (el.dataset.in) {
      S.estado[el.dataset.in] = el.type === "number" || el.type === "range" ? parseFloat(el.value) : el.value;
      S.render(true);
    } else if (el.dataset.ir) {
      if (el.value) location.hash = "#acao/" + encodeURIComponent(el.value);
    } else if (el.dataset.acm && S.acoes[el.dataset.acm]) S.acoes[el.dataset.acm](el, ev);
  });
  document.addEventListener("toggle", (ev) => {           // lembra se um bloco dobrável ficou aberto
    const d = ev.target;
    if (d.dataset && d.dataset.dobra) S.estado[d.dataset.dobra] = d.open;
  }, true);
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") gaveta(false); });
  window.addEventListener("hashchange", () => S.render(false));
  let larg = window.innerWidth, t = null;
  window.addEventListener("resize", () => {
    clearTimeout(t);
    t = setTimeout(() => { if (Math.abs(window.innerWidth - larg) > 40) { larg = window.innerWidth; S.render(true); } }, 250);
  });
  setInterval(status, 60000);
  const iniciar = () => {
    document.body.classList.remove("trancado");
    status();
    S.render(false);
  };
  if (S.acesso && !S.app && !S.acesso.liberado()) S.acesso.mostrar(iniciar);   // tela de entrada antes do site (o app abre direto)
  else iniciar();
})();
