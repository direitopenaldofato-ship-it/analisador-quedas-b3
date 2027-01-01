/* Aba Minha carteira: cadastro (guardado só neste navegador), veredito dos livros, valorização × CDI × Ibovespa,
   saúde, proventos, onde está o dinheiro e próximo aporte. */
(function () {
  "use strict";
  const S = window.S, E = S.estado, C = S.cart;
  const EXEMPLO = "PETR4:6:30:2024-02-01|BBAS3:2:15.9:2024-05-01|ITSA4:20:9.5:2024-01-10|VALE3:5:60:2024-03-01|TAEE11:10:33:2024-02-01|ABCB4:10:20:2024-02-01|BBSE3:5:30:2024-02-01";

  const valorCampo = (id) => { const el = document.getElementById(id); return el ? el.value : ""; };
  const numBR = (v) => { v = String(v || "").trim(); if (v.includes(",")) v = v.replace(/\./g, "").replace(",", "."); return parseFloat(v); };
  S.acoes.cadd = () => {
    const t = C.normalizar(valorCampo("c-t")), q = numBR(valorCampo("c-q")), pm = numBR(valorCampo("c-pm")), d = C.dataIso(valorCampo("c-d"));
    if (!C.valido(t)) return alert("Código inválido. Use o formato da B3, por exemplo PETR4 ou TAEE11.");
    if (!(q > 0) || !(pm > 0)) return alert("Informe a quantidade e o preço médio (maiores que zero).");
    let cart = C.carregar();
    if (valorCampo("c-modo") === "subst") cart = cart.filter((c) => c.t !== t);
    C.salvar(C.juntar(cart, t, q, pm, d));
    E.cmsg = `${t} salvo na carteira.`;
    E.caberto = true;
    S.render(true);
  };
  S.acoes.crem = (el) => {
    if (!confirm(`Remover ${el.dataset.t} da carteira?`)) return;
    C.salvar(C.carregar().filter((c) => c.t !== el.dataset.t));
    E.caberto = true;
    S.render(true);
  };
  S.acoes.cedit = (el) => {
    const c = C.carregar().find((x) => x.t === el.dataset.t);
    if (!c) return;
    E.cform = c; E.caberto = true;
    S.render(true);
    const f = document.getElementById("c-t");
    if (f) f.scrollIntoView({ block: "center" });
  };
  S.acoes.ccodigo = () => {
    const cart = C.ler(valorCampo("c-cod"));
    if (!cart.length) return alert("Nenhuma posição válida no código. Formato: PETR4:10:31.5:2024-02-01|ITSA4:100:9.8");
    if (!confirm(`Substituir a carteira atual por ${cart.length} posições do código?`)) return;
    C.salvar(cart);
    S.render(true);
  };
  S.acoes.ccopiar = () => {
    const txt = C.escrever(C.carregar());
    (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(() => alert("Código copiado."), () => prompt("Copie o código:", txt));
  };
  S.acoes.cbaixar = () => {
    const blob = new Blob([C.paraCsv(C.carregar())], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "minha_carteira.csv"; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  S.acoes.ccsv = (el) => {
    const f = el.files && el.files[0];
    if (!f) return;
    f.text().then((txt) => {
      const cart = C.deCsv(txt);
      if (!cart.length) return alert("Não encontrei posições no arquivo. Colunas: Ticker; Quantidade; Preço médio (R$); Comprou em");
      if (confirm(`Substituir a carteira atual por ${cart.length} posições do arquivo?`)) { C.salvar(cart); S.render(true); }
    });
  };
  S.acoes.climpar = () => { if (confirm(`Apagar toda a carteira ${S.app ? "deste aparelho" : "deste navegador"}?`)) { localStorage.removeItem(C.CHAVE); S.render(true); } };
  S.acoes.cexemplo = () => { C.salvar(C.ler(EXEMPLO)); E.cmsg = "Carteira de exemplo carregada: edite ou apague quando quiser."; S.render(true); };

  function editor(cart) {
    const f = E.cform || {}, todos = Object.keys(S.D.acoes).sort();
    E.cform = null;
    const msg = E.cmsg; E.cmsg = null;
    return `<details class="dobra" data-dobra="caberto" ${!cart.length || E.caberto ? "open" : ""}><summary>✏️ Adicionar, editar ou importar</summary><div class="dentro">
      ${msg ? S.aviso("✅ " + S.esc(msg), "var(--verde)") : ""}
      <div class="form"><label class="campo">Ação<input id="c-t" list="c-lista" placeholder="PETR4" autocapitalize="characters" value="${S.esc(f.t || "")}"></label>
      <label class="campo">Quantidade<input id="c-q" inputmode="decimal" placeholder="100" value="${f.q || ""}"></label>
      <label class="campo">Preço médio (R$)<input id="c-pm" inputmode="decimal" placeholder="31,50" value="${f.pm ? S.num(f.pm, 2).replace(/\./g, "") : ""}"></label>
      <label class="campo">Comprou em (opcional)<input id="c-d" type="date" value="${f.d || ""}"></label>
      <label class="campo">Se já tiver a ação<select id="c-modo"><option value="somar" ${f.t ? "" : "selected"}>Somar (recalcula o preço médio)</option><option value="subst" ${f.t ? "selected" : ""}>Substituir</option></select></label>
      <button class="btn" data-ac="cadd">Salvar</button></div>
      <datalist id="c-lista">${todos.map((t) => `<option value="${t}">${S.esc(S.nome(t))}</option>`).join("")}</datalist>
      ${cart.length ? `<div class="tbw"><table class="tb"><tr><th>Ação</th><th>Qtd.</th><th>Preço médio</th><th>Comprou em</th><th></th></tr>${cart.map((c) =>
        `<tr><td>${S.lnk(c.t)}</td><td>${S.num(c.q, c.q % 1 ? 2 : 0)}</td><td>${S.brl(c.pm)}</td><td>${c.d ? S.dmy(c.d) : "—"}</td><td><button class="btn sec2 mini" data-ac="cedit" data-t="${c.t}">Editar</button> <button class="btn perigo mini" data-ac="crem" data-t="${c.t}">Remover</button></td></tr>`).join("")}</table></div>` : ""}
      <h3>📋 Código da carteira</h3><p class="cap">${S.app ? "O mesmo formato do app Senhor Mercado na web" : "O mesmo formato que o app guarda no navegador"} (TICKER:quantidade:preço médio:data). Cole aqui para trazer a carteira de outro aparelho.</p>
      <textarea id="c-cod" spellcheck="false" placeholder="PETR4:10:31.5:2024-02-01|ITSA4:100:9.8">${S.esc(C.escrever(cart))}</textarea>
      <div class="filtros"><button class="btn sec2 mini" data-ac="ccodigo">Usar este código</button><button class="btn sec2 mini" data-ac="ccopiar">Copiar código</button>
      <button class="btn sec2 mini" data-ac="cbaixar">Baixar CSV</button><label class="btn sec2 mini" style="cursor:pointer">Importar CSV<input type="file" accept=".csv,text/csv" data-acm="ccsv" class="sr"></label>
      ${cart.length ? `<button class="btn perigo mini" data-ac="climpar">Apagar carteira</button>` : `<button class="btn sec2 mini" data-ac="cexemplo">Carregar um exemplo</button>`}</div>
      <p class="cap">🔒 A carteira fica guardada só ${S.aqui}. Nada é enviado para servidor nenhum.</p></div></details>`;
  }

  function vsCdi(cart) {
    const r = C.vsCdi(cart);
    if (!r || !Object.keys(r.jan).length) return S.vazio("Sem cotações suficientes para comparar com o CDI.");
    const cods = Object.keys(r.jan), ref = cods.includes(E.cper) ? E.cper : cods.includes("12M") ? "12M" : cods[cods.length - 1];
    const J = r.jan[ref], rc = J.cart[J.cart.length - 1], ri = J.cdi[J.cdi.length - 1], rb = J.ib ? J.ib[J.ib.length - 1] : NaN;
    const vC = rc >= ri, vI = S.ok(rb) && rc >= rb, cor = !S.ok(rb) ? (vC ? "var(--verde)" : "var(--verm)") : vC && vI ? "var(--verde)" : vC || vI ? "var(--ambar)" : "var(--verm)";
    const tit = !S.ok(rb) ? (vC ? "🏆 A carteira venceu o CDI" : "📉 O CDI rendeu mais") : vC && vI ? "🏆 A carteira venceu o CDI e o Ibovespa" :
      vC ? "⚖️ Venceu o CDI, mas perdeu para o Ibovespa" : vI ? "⚖️ Venceu o Ibovespa, mas perdeu para o CDI" : "📉 Perdeu para o CDI e para o Ibovespa";
    const mx = Math.max(...cods.flatMap((c) => { const j = r.jan[c]; return [j.cart, j.cdi, j.ib || []].map((s) => Math.abs(s[s.length - 1]) || 0); }), 1);
    const barra = (v, c) => `<div class="div0"><i>${v < 0 ? `<em style="width:${(Math.abs(v) / mx) * 100}%;background:${c}"></em>` : ""}</i><i>${v >= 0 ? `<em style="width:${(v / mx) * 100}%;background:${c}"></em>` : ""}</i></div>`;
    let pC = 0, pI = 0, nI = 0;
    const linhas = cods.map((c) => {
      const j = r.jan[c], a = j.cart[j.cart.length - 1], b = j.cdi[j.cdi.length - 1], i = j.ib ? j.ib[j.ib.length - 1] : NaN;
      pC += a >= b; if (S.ok(i)) { nI++; pI += a >= i; }
      return `<div style="padding:9px 0;border-top:1px solid var(--ln2)"><div class="linha" style="flex-wrap:wrap;gap:4px 10px"><b style="white-space:nowrap">${j.nome}</b><span class="peq mut" style="white-space:nowrap">desde ${S.dmyy(j.ini)}</span>
        <span class="chips" style="margin-left:auto">${S.chip((a >= b ? "✓" : "✕") + " CDI " + S.pp(a - b), a >= b ? "var(--verde)" : "var(--verm)")}${S.ok(i) ? S.chip((a >= i ? "✓" : "✕") + " Ibov. " + S.pp(a - i), a >= i ? "var(--verde)" : "var(--verm)") : ""}</span></div>
        <div style="display:grid;grid-template-columns:70px 1fr 64px;gap:3px 8px;align-items:center;font-size:.8rem;margin-top:5px">
        <span>Carteira</span>${barra(a, "var(--roxo)")}<b class="num ${S.cls(a)}" style="text-align:right">${S.pct(a)}</b>
        <span class="mut">CDI</span>${barra(b, "var(--cinza)")}<span class="num" style="text-align:right">${S.pct(b)}</span>
        ${S.ok(i) ? `<span class="mut">Ibovespa</span>${barra(i, "var(--laranja)")}<span class="num" style="text-align:right">${S.pct(i)}</span>` : ""}</div></div>`;
    }).join("");
    const graf = S.grafLinhas({ datas: J.datas, series: [{ nome: "CDI", cor: "var(--cinza)", v: J.cdi, tracejado: true },
      { nome: "Carteira", cor: "var(--roxo)", v: J.cart, area: true, base: 0, larg: 2.4 }].concat(J.ib ? [{ nome: "Ibovespa", cor: "var(--laranja)", v: J.ib }] : []),
      fmt: (v) => S.num(v, Math.abs(v) < 10 ? 1 : 0) + "%", fmtTip: (v) => S.pct(v, 1), zero: true, h: 240, rotulo: "Carteira × CDI × Ibovespa" });
    return `<div class="cartao tom" style="--c:${cor}"><div class="tit" style="color:${cor}">${tit} em ${J.nome.toLowerCase()}</div>
      <p class="peq mut" style="margin:3px 0 8px">${S.brl(J.v0, 0)} aplicados em ${S.dmyy(J.ini)} viraram:</p>
      ${S.k([{ r: "💼 Carteira", v: S.brl(J.v0 * (1 + rc / 100), 0), i: S.pct(rc) + (J.prov > 0 ? ` · ${S.brl(J.prov, 0)} em proventos` : ""), c: S.cv(rc) },
        { r: "🏦 CDI", v: S.brl(J.v0 * (1 + ri / 100), 0), i: S.pct(ri) }, { r: "📈 Ibovespa", v: S.ok(rb) ? S.brl(J.v0 * (1 + rb / 100), 0) : "—", i: S.pct(rb) }], "3m")}
      <div class="seg">${cods.map((c) => `<button class="${c === ref ? "on" : ""}" data-st="cper=${c}">${c}</button>`).join("")}</div>${graf}
      <div style="margin-top:8px">${linhas}</div>
      <p class="peq mut" style="margin:8px 0 0">Placar: venceu o CDI em <b>${pC} de ${cods.length}</b> períodos${nI ? ` · o Ibovespa em <b>${pI} de ${nI}</b>` : ""}.
      Conta feita com as quantidades de hoje, como se você tivesse a carteira atual no início de cada período, somando os proventos pela data com. CDI diário do Banco Central; Ibovespa do Yahoo.
      ${J.fora.length || r.fora.length ? `Fora da conta por falta de cotação no período: ${J.fora.concat(r.fora).join(", ")}.` : ""}</p></div>`;
  }

  S.paginas.carteira = {
    render() {
      const cart = C.carregar(), hoje = S.hoje(), dyMin = S.D.meta.dy;
      let h = S.sec("💼 Minha carteira", cart.length || null);
      if (!cart.length) {
        h += S.cap("Cadastre suas ações para ver o veredito de Graham e Bazin para cada uma, quanto a carteira rendeu contra o CDI e o Ibovespa, os proventos e onde aplicar o próximo aporte.");
        return h + editor(cart);
      }
      const pos = C.posicoes(cart), ok = pos.filter((p) => p.Veredito !== "Sem dados");
      const val = S.soma(ok.map((p) => p.valor)), custo = S.soma(ok.map((p) => p.custo)), divA = S.soma(ok.map((p) => p.divAno));
      const diaR = S.soma(ok.map((p) => (S.ok(p.dia) ? p.valor - p.valor / (1 + p.dia / 100) : 0)));
      h += S.k([{ r: "Valor hoje", v: S.brl(val, 0), i: `custo ${S.brl(custo, 0)}` },
        { r: "Resultado", v: S.brl(val - custo, 0), i: S.pct(custo ? (val / custo - 1) * 100 : NaN) + " sem proventos", c: S.cv(val - custo) },
        { r: "No último pregão", v: S.brl(diaR, 0), i: S.pct(val ? (diaR / (val - diaR)) * 100 : NaN, 2), c: S.cv(diaR) },
        { r: "Dividendos por ano", v: S.brl(divA, 0), i: `yield s/ custo ${custo ? S.num((divA / custo) * 100, 1) : "—"}%`, c: "var(--verde)" }], 4);

      // resumo por veredito
      const grupos = [["Avaliar venda", "🔴", "confira o motivo no cartão antes de decidir"], ["Atenção", "🟠", "nada urgente: acompanhe o próximo balanço"],
        ["Pode comprar mais", "🟢", "ainda abaixo do preço máximo dos livros"], ["Manter", "⚪", "sem sinal de compra nem de venda"], ["Sem dados", "❔", "código não encontrado nos dados " + (S.app ? "do app" : "do site")]];
      const dest = [];
      if (ok.length) {
        const mg = ok.reduce((a, b) => (b.res > a.res ? b : a)), mp = ok.reduce((a, b) => (b.res < a.res ? b : a)), mw = ok.reduce((a, b) => (b.peso > a.peso ? b : a));
        if (mg.res > 0) dest.push(["📈 Maior ganho", mg.Ticker, `+${S.brl(mg.res, 0)} (${S.pct(mg.resPct, 0)})`]);
        if (mp.res < 0) dest.push(["📉 Maior perda", mp.Ticker, `${S.brl(mp.res, 0)} (${S.pct(mp.resPct, 0)})`]);
        dest.push(["⚖️ Maior posição", mw.Ticker, `${S.num(mw.peso, 0)}% da carteira`]);
        const mr = ok.reduce((a, b) => (b.divAno > a.divAno ? b : a));
        if (mr.divAno > 0) dest.push(["💵 Mais renda", mr.Ticker, `${S.brl(mr.divAno, 0)}/ano (${S.num((mr.divAno / divA) * 100, 0)}% da renda)`]);
      }
      h += `<div class="cartao"><div class="tit">📌 Resumo da carteira</div><div class="k" style="--n:${Math.min(dest.length, 4)}">${dest.map(([a, t, c]) => `<div><small>${a}</small><b>${S.lnk(t)}</b><i>${S.esc(c)}</i></div>`).join("")}</div>
        ${grupos.map(([v, ic, dica]) => { const tks = pos.filter((p) => p.Veredito === v).map((p) => p.Ticker);
          return tks.length ? `<div class="ent"><div class="ico" style="--c:${C.COR[v]}">${ic}</div><div class="txt"><b>${v} (${tks.length})</b>: ${tks.map(S.lnk).join(", ")}<small>${dica}</small></div></div>` : ""; }).join("")}</div>`;

      h += S.sec("💹 Valorização × CDI × Ibovespa");
      h += vsCdi(cart);

      h += S.sec("📋 Suas ações", pos.length);
      h += `<div class="grade g2">${pos.map((p) => {
        const cor = C.COR[p.Veredito];
        if (p.Veredito === "Sem dados") return `<div class="cartao tom" style="--c:${cor}"><div class="linha"><b class="tk">${S.esc(p.Ticker)}</b><span class="dir">${S.chip(p.Veredito, cor)}</span></div><p class="peq mut">${S.esc(p.sinais[0])}</p></div>`;
        return `<div class="cartao tom ac" style="--c:${cor}"><div class="cab"><div><div>${S.lnk(p.Ticker)} ${S.chip(p.Veredito, cor)}</div><div class="nm">${S.esc(S.nome(p.Ticker))} · ${S.esc(p.Setor)}</div></div>
          <div class="px"><b>${S.brl(p.valor, 0)}</b><span class="peq mut">${S.num(p.peso, 0)}% da carteira</span></div></div>
          ${S.k([{ r: "Preço / médio", v: S.brl(p.preco), i: "pago " + S.brl(p.pm) }, { r: "Resultado", v: S.pct(p.resPct, 0), i: S.brl(p.res, 0), c: S.cv(p.res) },
            { r: "Comprar até", v: S.brl(p.lim), i: `yield s/ custo ${S.num(p.yoc, 1)}%` }], "3m")}
          ${p.favor.map((x) => `<div class="peq" style="margin:3px 0">✅ ${S.esc(x)}</div>`).join("")}${p.sinais.map((x) => `<div class="peq" style="margin:3px 0">⚠️ ${S.esc(x)}</div>`).join("")}</div>`;
      }).join("")}</div>`;

      const sd = C.saude(pos, dyMin);
      if (sd.itens.length) {
        const cor = S.notaCor(sd.nota);
        h += S.sec("🩺 Saúde da carteira");
        h += `<div class="cartao"><div class="linha"><span class="nota" style="--c:${cor};height:42px;min-width:54px;font-size:1.2rem">${Math.round(sd.nota)}</span><div><b>Nota da carteira pelos dois livros</b><div class="peq mut">Fração dos itens em ordem (alerta vale meio ponto).</div></div></div>
          ${sd.itens.map(([st, t, d]) => `<div class="ent"><div class="ico" style="--c:${st === "ok" ? "var(--verde)" : st === "alerta" ? "var(--ambar)" : "var(--verm)"}">${st === "ok" ? "✅" : st === "alerta" ? "⚠️" : "❌"}</div><div class="txt"><b>${S.esc(t)}</b><small>${S.esc(d)}</small></div></div>`).join("")}</div>`;
      }

      const pv = C.proventos(cart, hoje), tot12 = S.soma(pv.meses.map((m) => m[1]));
      h += S.sec("📅 Proventos da sua carteira");
      h += `<div class="cartao">${S.k([{ r: "A receber", v: S.brl(S.soma(pv.receber.map((x) => x.tot))), i: "data com já passou", c: "var(--verde)" },
        { r: "Data com chegando", v: S.brl(S.soma(pv.garantir.map((x) => x.tot))), i: "se mantiver as ações" }, { r: "Últimos 12 meses", v: S.brl(tot12, 0), i: "com as quantidades de hoje" }], "3m")}
        ${pv.receber.map((x) => `<div class="ent"><div class="ico" style="--c:var(--verde)">💵</div><div class="txt"><b>${S.lnk(x.t)} paga ${S.brl(x.tot)} em ${S.dmy(x.pg)}</b><small>${S.esc(x.tipo)} de ${S.brl(x.por, 4)} por ação · data com ${S.dmy(x.dc)}</small></div></div>`).join("")}
        ${pv.garantir.map((x) => `<div class="ent"><div class="ico" style="--c:var(--azul)">📌</div><div class="txt"><b>${S.lnk(x.t)}: data com em ${S.dmy(x.dc)}</b><small>${S.esc(x.tipo)} de ${S.brl(x.por, 4)} por ação = ${S.brl(x.tot)}${x.pg ? `, pago em ${S.dmy(x.pg)}` : ""}. Quem tiver a ação no fim desse dia recebe.</small></div></div>`).join("")}
        ${tot12 > 0 ? `<div class="tit" style="margin-top:10px">Recebido por mês (pela data de pagamento)</div>${S.colunas(pv.meses.map(([m, v]) => ({ r: S.mesAno(m + "-01").split("/")[0], v, t: v > 0 ? S.num(v, 0) : "" })), S.brl, 130)}` : `<p class="peq mut">Sem proventos da B3 para estas ações nos últimos 12 meses.</p>`}
        <p class="cap" style="margin:8px 0 0">Proventos anunciados na B3. A conta usa a quantidade que você tem hoje.</p></div>`;

      const porSetor = {};
      ok.forEach((p) => (porSetor[p.Setor] = (porSetor[p.Setor] || 0) + p.valor));
      const se = Object.entries(porSetor).sort((a, b) => b[1] - a[1]), CORES = ["#7c3aed", "#3b6fd6", "#1f8a4c", "#b7791f", "#0e7c86", "#c23b3b", "#6b7280"];
      h += S.sec("🧩 Onde está seu dinheiro");
      h += `<div class="cartao"><div class="bar" style="display:flex;height:14px;margin-bottom:8px">${se.map(([s, v], i) => `<span title="${S.esc(s)}" style="position:static;width:${(v / val) * 100}%;--c:${CORES[i % CORES.length]};border-radius:0;border-right:2px solid var(--card)"></span>`).join("")}</div>
        ${se.map(([s, v], i) => `<div class="bl" style="margin:5px 0"><span><i style="display:inline-block;width:10px;height:10px;border-radius:3px;background:${CORES[i % CORES.length]};margin-right:6px"></i>${S.esc(s)}</span>${S.bar((v / val) * 100, CORES[i % CORES.length])}<span class="v">${S.num((v / val) * 100, 0)}%</span></div>`).join("")}</div>`;

      const vAp = S.ok(E.cap) ? E.cap : 1000, ap = C.aporte(pos, vAp);
      h += S.sec("💰 Próximo aporte");
      h += S.cap("Cotas iguais, como Bazin: completa as ações que ainda podem receber aporte e, se a carteira tiver menos de 10 ações, inclui as melhores em promoção que você ainda não tem.");
      h += `<div class="cartao"><div class="form"><label class="campo">Quanto vai aplicar (R$)<input type="number" min="0" step="100" inputmode="decimal" data-in="cap" value="${vAp}"></label></div>
        ${ap.length ? `<div class="tbw" style="margin:0"><table class="tb"><tr><th>Ação</th><th class="l">Situação</th><th>Preço</th><th>Comprar</th><th>Valor</th></tr>${ap.map((x) =>
          `<tr><td>${S.lnk(x.t)}</td><td class="l">${x.sit === "Nova" ? S.chip("Nova", "var(--roxo)") : S.chip("Já tem", "var(--verde)")}</td><td>${S.brl(x.preco)}</td><td><b>${x.acoes}</b></td><td>${S.brl(x.comprar, 0)}</td></tr>`).join("")}</table></div>
          <p class="peq mut" style="margin:6px 0 0">Total ${S.brl(S.soma(ap.map((x) => x.comprar)), 0)} · sobram ${S.brl(vAp - S.soma(ap.map((x) => x.comprar)), 0)}.</p>`
          : `<p class="peq mut">Nenhuma ação da carteira pode receber aporte agora (todas acima do preço máximo ou com sinal) e não há ações novas em promoção. Graham e Bazin esperariam na renda fixa.</p>`}</div>`;
      h += editor(cart);
      return h;
    },
  };
})();
