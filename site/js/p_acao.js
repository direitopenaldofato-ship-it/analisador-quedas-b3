/* Abas Análise individual e Lições. Os detalhes de cada ação vêm de dados/acoes/TICKER.js, carregados sob demanda. */
(function () {
  "use strict";
  const S = window.S, E = S.estado;
  const TOM = { otimo: "var(--verde)", bom: "var(--verde)", atencao: "var(--ambar)", ruim: "var(--verm)", neutro: "var(--cinza)" };
  const ic = (v) => (v === true ? "✅" : v === false ? "❌" : "➖");

  function seletor(tk, ancora) {
    const uni = S.tks().slice().sort(), fora = Object.keys(S.D.acoes).filter((t) => !uni.includes(t)).sort();
    const op = (t) => `<option value="${t}" ${t === tk ? "selected" : ""}>${t} · ${S.esc(S.nome(t))}</option>`;
    return `<label class="campo" style="max-width:420px;margin-bottom:10px">${ancora}<select data-ir="1"><option value="">Escolha uma ação…</option><optgroup label="${S.uni === "besst" ? "Setores do BESST" : "Universo"}">${uni.map(op).join("")}</optgroup>
      ${fora.length ? `<optgroup label="Outras ações">${fora.map(op).join("")}</optgroup>` : ""}</select></label>`;
  }
  const escolhida = (arg) => {
    if (arg && S.A(arg)) return arg;
    const ind = S.indicadas();
    return E.atk && S.A(E.atk) ? E.atk : ind[0] || S.tks()[0];
  };

  // ---------------------------------------------------------------- Análise individual
  function grafico(det, l) {
    const per = E.aper || "1A", dias = { "1M": 21, "6M": 126, "1A": 252, "2A": 504, "5A": 99999 }[per];
    const ini = Math.max(0, det.datas.length - dias), ds = det.datas.slice(ini), v = det.fech.slice(ini);
    const var_ = (v[v.length - 1] / v[0] - 1) * 100;
    return `<div class="cartao"><div class="linha"><div class="tit">📈 Preço</div><div class="dir peq ${S.cls(var_)}"><b>${S.pct(var_)}</b> no período</div></div>
      <div class="seg" style="margin-top:6px">${["1M", "6M", "1A", "2A", "5A"].map((p) => `<button class="${p === per ? "on" : ""}" data-st="aper=${p}">${p}</button>`).join("")}</div>
      ${S.grafLinhas({ datas: ds, series: [{ nome: det.ticker, cor: "var(--roxo)", v, area: true }], fmt: (x) => S.num(x, x < 10 ? 2 : x < 100 ? 1 : 0), fmtTip: (x) => S.brl(x), fmtFim: (x) => S.num(x, 2),
        refs: [{ v: l["Nº de Graham (R$)"], nome: "nº de Graham" }, { v: l["Preço teto Bazin (R$)"], nome: "teto Bazin" }],
        h: 240, rotulo: "Preço de " + det.ticker })}
      <p class="cap" style="margin:6px 0 0">Linhas tracejadas: número de Graham e preço teto de Bazin, quando aparecem na escala. Toque no gráfico para ver o preço de cada dia.</p></div>`;
  }

  function detalheHtml(tk, det) {
    const A = S.A(tk), l = A.linha, pr = det.parecer || {}, q = det.queda, lv = det.livros || {};
    let h = "";
    // parecer
    const cor = TOM[pr.tom] || "var(--cinza)";
    h += `<div class="cartao tom" style="--c:${cor}"><div class="tit" style="color:${cor}">${S.esc(pr.titulo || "")}</div><p style="margin:6px 0">${S.md(pr.base || pr.resumo || "")}</p>
      ${pr.extra ? S.aviso(`<b>${S.esc(pr.extra[1])}:</b> ${S.esc(pr.extra[2])}`, TOM[pr.extra[0]]) : ""}
      ${pr.comprar_ate ? S.k([{ r: "Comprar até", v: S.brl(pr.comprar_ate[1]), i: S.esc(pr.comprar_ate[0]), c: "var(--verde)" }, { r: "Preço hoje", v: S.brl(l["Preço (R$)"]) },
        { r: "Folga", v: S.pct((pr.comprar_ate[1] / l["Preço (R$)"] - 1) * 100, 0), c: S.cv(pr.comprar_ate[1] - l["Preço (R$)"]) }], "3m") : ""}
      ${(pr.gatilhos || []).length ? `<div class="tit" style="font-size:.9rem;margin-top:8px">🔔 Gatilhos</div><ul class="lim">${pr.gatilhos.map((x) => `<li>${S.md(x)}</li>`).join("")}</ul>` : ""}
      ${pr.simulacao ? `<p class="peq" style="margin:6px 0 0">💡 ${S.md(pr.simulacao)}</p>` : ""}</div>`;
    if ((pr.fortes || []).length || (pr.atencao || []).length)
      h += `<div class="grade"><div class="cartao"><div class="tit">💪 Pontos fortes</div>${(pr.fortes || []).map((x) => `<div class="peq" style="margin:5px 0">✅ ${S.md(x)}</div>`).join("") || '<p class="mut peq">—</p>'}</div>
        <div class="cartao"><div class="tit">⚠️ Pontos de atenção</div>${(pr.atencao || []).map((x) => `<div class="peq" style="margin:5px 0">⚠️ ${S.md(x)}</div>`).join("") || '<p class="mut peq">Nenhum.</p>'}</div></div>`;
    h += grafico(det, l);

    // por que caiu
    if (q && q.titulo) {
      const pt = q.partes || {}, mx = Math.max(...Object.values(pt).map((v) => Math.abs(v) || 0), 1);
      h += S.sec("🔍 Por que caiu");
      h += `<div class="cartao tom" style="--c:${TOM[q.tom] || "var(--cinza)"}"><div class="tit">${S.esc(q.titulo)}</div><p class="peq mut" style="margin:2px 0 8px">Queda ${S.esc(q.janela || "")}: <b class="${S.cls(q.acao)}">${S.pct(q.acao, 1)}</b>.</p>
        ${Object.entries(pt).map(([k, v]) => `<div class="bl" style="margin:5px 0"><span>${S.esc(k)}</span><div class="div0"><i>${v < 0 ? `<em style="width:${(Math.abs(v) / mx) * 100}%;background:var(--verm)"></em>` : ""}</i><i>${v >= 0 ? `<em style="width:${(v / mx) * 100}%;background:var(--verde)"></em>` : ""}</i></div><span class="v ${S.cls(v)}">${S.pct(v, 1)}</span></div>`).join("")}
        <p class="cap" style="margin:4px 0 8px">Parte que veio do Ibovespa, do setor (${S.esc(q.setor_nome || "")}, além do mercado) e da própria empresa (além do setor).</p>
        ${(q.itens || []).map(([t, d]) => `<div class="ent"><div class="txt"><b>${S.esc(t)}</b><small style="color:var(--tx)">${S.md(d)}</small></div></div>`).join("")}
        ${(q.numeros || []).length ? `<div class="chips" style="margin-top:6px">${q.numeros.map(([tom, t]) => S.chip(S.esc(t), TOM[tom] || "var(--cinza)")).join("")}</div>` : ""}
        ${(q.piores || []).length ? `<div class="tit" style="font-size:.9rem;margin-top:10px">Os piores pregões no período</div><div class="tbw" style="margin:4px 0 0"><table class="tb"><tr><th>Dia</th><th>Ação</th><th>Ibovespa</th><th class="l">O que houve</th></tr>${q.piores.map((p) =>
          `<tr><td>${S.dmyy(p.dia)}</td><td class="neg">${S.pct(p.queda, 1)}</td><td class="${S.cls(p.ibov)}">${S.pct(p.ibov, 1)}</td><td class="l">${p.dividendo ? `ficou ex-dividendo (${S.brl(p.dividendo, 4)})` : (p.docs || []).length ? S.esc((p.docs[0].assunto || p.docs[0].tipo || "").slice(0, 60)) : p.suspeito ? "dado suspeito na fonte" : "sem comunicado"}</td></tr>`).join("")}</table></div>` : ""}
        ${(q.conferir || []).length ? `<div class="tit" style="font-size:.9rem;margin-top:10px">O que fazer</div><ul class="lim">${q.conferir.map((c) => `<li>${S.md(Array.isArray(c) ? c[c.length - 1] : c)}</li>`).join("")}</ul>` : ""}</div>`;
    }

    // Graham
    const g = A.graham || {};
    h += S.sec("📘 Graham: " + S.esc(l["Classificação de Graham"] || ""));
    h += `<div class="cartao">${S.k([{ r: "Nº de Graham", v: S.brl(l["Nº de Graham (R$)"]), i: "√(22,5 × LPA × VPA)", c: "var(--azul)" }, { r: "Margem", v: S.pct(l["Margem de Graham %"], 0), c: S.cv(l["Margem de Graham %"]) },
        { r: "P/L · 3 anos", v: `${S.num(l["P/L"], 1)} · ${S.num(l["P/L médio 3a"], 1)}` }, { r: "P/VPA", v: S.num(l["P/VPA"], 2) }], 4)}
      ${S.k([{ r: "LPA · VPA", v: `${S.brl(g.lpa)} · ${S.brl(g.vpa)}` }, { r: "Rendimento dos lucros", v: S.ok(l["Rendimento dos lucros %"]) ? S.num(l["Rendimento dos lucros %"], 1) + "%" : "—", i: `${S.pp(l["Prêmio sobre renda fixa %"])} vs renda fixa` },
        { r: "Liquidez corrente", v: S.num(l["Liquidez corrente"], 2) }, { r: "Dividendos seguidos", v: (l["Anos seguidos de dividendos"] || 0) + " anos" }], 4)}
      <div class="grade" style="margin-top:6px"><div><div class="tit" style="font-size:.92rem">🛡️ Defensivo · ${l["Critérios defensivos"] || 0}/7</div>${(g.defensivo || []).map(([n, v, d]) => `<div class="ent"><div class="ico">${ic(v)}</div><div class="txt"><b>${S.esc(n)}</b><small>${S.esc(d)}</small></div></div>`).join("")}</div>
      <div><div class="tit" style="font-size:.92rem">🧭 Empreendedor · ${(g.empreendedor || []).filter((x) => x[1]).length}/${(g.empreendedor || []).length}</div>${(g.empreendedor || []).map(([n, v, d]) => `<div class="ent"><div class="ico">${ic(v)}</div><div class="txt"><b>${S.esc(n)}</b><small>${S.esc(d)}</small></div></div>`).join("")}</div></div>
      ${lv.graham && lv.graham.veredito ? S.aviso(`<b>${S.esc(lv.graham.veredito[1])}:</b> ${S.esc(lv.graham.veredito[2])}`, TOM[lv.graham.veredito[0]]) : ""}</div>`;

    // Bazin
    const b = A.bazin || {}, f = det.fund || {}, da = f.div_ano || {}, anos = Object.keys(da).map(Number).sort().slice(-10);
    h += S.sec("📗 Bazin: " + S.esc(String(l["Classificação Bazin"] || "").replace("Bazin: ", "")));
    h += `<div class="cartao">${S.k([{ r: "Yield 12 meses", v: S.ok(l["DY 12m %"]) ? S.num(l["DY 12m %"], 1) + "%" : "—" }, { r: "Yield médio 3 anos", v: S.ok(l["DY médio 3a %"]) ? S.num(l["DY médio 3a %"], 1) + "%" : "—", c: l["DY médio 3a %"] >= S.D.meta.dy ? "var(--verde)" : "" },
        { r: "Preço teto", v: S.brl(l["Preço teto Bazin (R$)"]), i: `dividendo médio ${S.brl(l["Dividendo médio 3a (R$)"])} × ${S.num(100 / S.D.meta.dy, 2)}`, c: "var(--verde)" }, { r: "Margem", v: S.pct(l["Margem Bazin %"], 0), c: S.cv(l["Margem Bazin %"]) }], 4)}
      ${(b._bazin || []).map(([n, v, d]) => `<div class="ent"><div class="ico">${ic(v)}</div><div class="txt"><b>${S.esc(n)}</b><small>${S.esc(d)}</small></div></div>`).join("")}
      ${anos.length ? `<div class="tit" style="font-size:.92rem;margin-top:10px">Dividendos por ação, por ano</div>${S.colunas(anos.map((a) => ({ r: String(a).slice(2), v: da[a], c: a === new Date().getFullYear() ? "color-mix(in srgb,var(--verde) 45%,transparent)" : "var(--verde)", t: S.num(da[a], 2) })), (v) => S.brl(v, 4), 120)}
        <p class="cap" style="margin:4px 0 0">O ano corrente fica mais claro: ainda não terminou.</p>` : ""}
      ${lv.bazin && lv.bazin.veredito ? S.aviso(`<b>${S.esc(lv.bazin.veredito[1])}:</b> ${S.esc(lv.bazin.veredito[2])}`, TOM[lv.bazin.veredito[0]]) : ""}</div>`;

    // raio-X
    const EIX = Object.keys(S.D.eixos), notas = A.notas || {}, grupo = S.grupo(tk), pares = S.tks().filter((t) => S.grupo(t) === grupo);
    const med = EIX.map((e) => S.mediana(pares.map((t) => (S.A(t).notas || {})[e])));
    h += S.sec("🧭 Raio-X em 6 notas");
    h += `<div class="cartao"><div class="termo"><div>${S.radar(EIX, EIX.map((e) => notas[e]), med)}<div class="leg" style="justify-content:center"><span><i style="background:var(--roxo)"></i>${tk}</span><span><i class="tr" style="--c:var(--cinza)"></i>mediana de ${S.esc(grupo)}</span></div></div>
      <div>${EIX.map((e, i) => `<div style="margin:6px 0"><div class="linha peq"><b>${S.esc(e)}</b><span class="dir num"><b>${S.num(notas[e], 0)}</b> <span class="mut">· setor ${S.num(med[i], 0)}</span></span></div>${S.bar(notas[e], S.notaCor(notas[e]))}<div class="peq mut">${S.esc(S.D.eixos[e])}</div></div>`).join("")}
      <div class="linha" style="margin-top:8px"><b>Nota geral</b><span class="dir">${S.notaHtml(notas.Nota)}</span></div></div></div></div>`;

    // pares
    const pp = pares.slice().sort((a, b) => (S.nota(b) || 0) - (S.nota(a) || 0));
    h += S.sec("👥 Entre os pares · " + S.esc(grupo), pp.length);
    h += `<div class="tbw"><table class="tb"><tr><th>Ação</th><th>Nota</th><th>Preço</th><th>Da máxima</th><th>Yield 3a</th><th>Margem Graham</th><th class="l">Livro</th></tr>${pp.map((t) => { const x = S.L(t);
      return `<tr${t === tk ? ' style="background:color-mix(in srgb,var(--roxo) 9%,transparent)"' : ""}><td>${S.lnk(t)}</td><td>${S.notaHtml(S.nota(t))}</td><td>${S.brl(x["Preço (R$)"])}</td><td class="${S.cls(x["Da máx. 52s %"])}">${S.pct(x["Da máx. 52s %"], 0)}</td><td>${S.ok(x["DY médio 3a %"]) ? S.num(x["DY médio 3a %"], 1) + "%" : "—"}</td><td class="${S.cls(x["Margem de Graham %"])}">${S.pct(x["Margem de Graham %"], 0)}</td><td class="l">${S.esc(x.Selo || "—")}</td></tr>`; }).join("")}</table></div>`;

    // simular compra
    const val = S.ok(E.asv) ? E.asv : 1000, n = Math.floor(val / l["Preço (R$)"]), renda = n * (l["Dividendo médio 3a (R$)"] || 0), lim = S.limite(l);
    h += S.sec("🧮 Simular compra");
    h += `<div class="cartao"><div class="form"><label class="campo">Quanto quer investir (R$)<input type="number" min="0" step="100" inputmode="decimal" data-in="asv" value="${val}"></label></div>
      ${S.k([{ r: "Ações", v: n, i: `${S.brl(n * l["Preço (R$)"])} investidos` }, { r: "Dividendos por ano", v: S.brl(renda), i: "se a média de 3 anos se repetir", c: "var(--verde)" },
        { r: "Pelos livros", v: S.ok(lim) ? (l["Preço (R$)"] <= lim ? "Abaixo do limite" : "Acima do limite") : "Não aprovada", i: S.ok(lim) ? "comprar até " + S.brl(lim) : "nem Graham nem Bazin", c: S.ok(lim) && l["Preço (R$)"] <= lim ? "var(--verde)" : "var(--ambar)" }], "3m")}</div>`;

    // proventos e documentos
    const pv = ((det.proventos_b3 || {}).itens || []).slice().sort((a, b) => (a[0] < b[0] ? 1 : -1)).slice(0, 12);
    if (pv.length) {
      h += S.sec("💵 Proventos na B3", pv.length);
      h += `<div class="tbw"><table class="tb"><tr><th>Data com</th><th class="l">Tipo</th><th>Por ação</th><th>Pagamento</th></tr>${pv.map((i) => `<tr><td>${S.dmy(i[0])}</td><td class="l">${S.esc(i[2])}</td><td>${S.brl(+i[1], 4)}</td><td>${S.pgto(i[3]) ? S.dmy(i[3]) : "a definir"}</td></tr>`).join("")}</table></div>`;
    }
    if ((det.docs || []).length) {
      h += S.sec("🏛️ Comunicados à CVM", det.docs.length);
      h += `<div class="cartao">${det.docs.slice(0, 12).map((d) => `<div class="ent"><div class="ico" style="--c:${TOM[(d.tema || [])[1]] || "var(--cinza)"}">${d.categoria === "Fato Relevante" ? "📢" : "📄"}</div><div class="txt"><b>${d.link ? `<a href="${S.esc(d.link)}" target="_blank" rel="noopener">${S.esc(d.assunto || d.tipo || d.categoria)} ↗</a>` : S.esc(d.assunto || d.tipo)}</b>
        <small>${S.dmy(d.data)} · ${S.esc(d.categoria)}${d.tema && d.tema[0] && d.tema[0] !== "Outros" ? " · " + S.esc(d.tema[0]) : ""}</small>${d.resumo ? `<small>${S.esc(d.resumo.slice(0, 220))}${d.resumo.length > 220 ? "…" : ""}</small>` : ""}</div></div>`).join("")}</div>`;
    }
    const cs = det.consenso || {};
    if (cs.n_analistas) {
      const REC = { strong_buy: "Compra forte", buy: "Compra", hold: "Neutro", sell: "Venda", strong_sell: "Venda forte" };
      h += S.sec("🗣️ O que dizem os analistas");
      h += `<div class="cartao">${S.k([{ r: "Recomendação média", v: REC[cs.recomendacao] || S.esc(cs.recomendacao || "—"), i: `${cs.n_analistas} analistas` },
        { r: "Preço-alvo mediano", v: S.brl(cs.alvo_mediano), i: `${S.brl(cs.alvo_menor)} a ${S.brl(cs.alvo_maior)}` }, { r: "Potencial", v: S.pct((cs.alvo_mediano / l["Preço (R$)"] - 1) * 100, 0), c: S.cv(cs.alvo_mediano - l["Preço (R$)"]) }], "3m")}
        <p class="cap" style="margin:0">Consenso do Yahoo Finance. Graham lembraria: a opinião do mercado não substitui o cálculo do valor.</p></div>`;
    }
    if ((det.historico || []).length) {
      h += S.sec("🔔 Histórico nos alertas");
      h += `<div class="cartao">${det.historico.map((x) => `<div class="ent"><div class="ico" style="--c:var(--roxo)">🔔</div><div class="txt"><b>${S.esc(x.evento)} em ${S.dmy(String(x.data).slice(0, 10))}</b><small>${S.brl(x.preco)}${x.selo ? " · " + S.esc(x.selo) : ""}${S.ok(x.desde) ? ` · desde então <span class="${S.cls(x.desde)}">${S.pct(x.desde, 1)}</span>` : ""}</small></div></div>`).join("")}</div>`;
    }
    if ((det.links || []).length) {
      h += S.sec("🔗 Para ir além");
      h += `<div class="chips">${det.links.map(([t, u]) => `<a class="chip" style="--c:var(--azul)" href="${S.esc(u)}" target="_blank" rel="noopener">${S.esc(t)} ↗</a>`).join("")}</div>`;
    }
    return h;
  }

  S.paginas.acao = {
    render(arg) {
      const tk = escolhida(arg);
      if (!tk) return S.vazio("Nenhuma ação nos dados.");
      E.atk = tk;
      const A = S.A(tk), l = A.linha;
      let h = seletor(tk, "Ação");
      h += `<div class="cartao ac" style="background:linear-gradient(135deg,color-mix(in srgb,var(--roxo) 8%,var(--card)),var(--card))"><div class="cab">${S.notaHtml((A.notas || {}).Nota)}
        <div><div style="font-size:1.3rem;font-weight:800;line-height:1.2">${S.esc(tk)} <span class="peq mut" style="font-weight:600">${S.esc(S.grupo(tk))}</span></div><div class="nm" style="font-size:.9rem">${S.esc(A.nome)}</div></div>
        <div class="px"><b style="font-size:1.35rem">${S.brl(l["Preço (R$)"])}</b><span class="peq ${S.cls(l["Dia %"])}">${S.pct(l["Dia %"])} em ${S.dm(l.Data)}</span></div></div>
        <div class="meta">${S.selos(l)}${(A.selos || []).map(([t, c]) => S.chip(S.esc(t), c)).join("")}</div>
        ${S.k([{ r: "Da máxima de 52 sem.", v: S.pct(l["Da máx. 52s %"], 0), c: S.cv(l["Da máx. 52s %"]) }, { r: "12 meses", v: S.pct(l["12 meses %"], 0), c: S.cv(l["12 meses %"]) },
          { r: "Yield 3 anos", v: S.ok(l["DY médio 3a %"]) ? S.num(l["DY médio 3a %"], 1) + "%" : "—" }, { r: "Leitura", v: S.esc(String(l["Sr. Mercado"] || "").split(":")[0]), i: S.esc(String(l["Sr. Mercado"] || "").split(":")[1] || ""), w: true }], 4)}
        <p class="cap" style="margin:0">Fontes: ${S.esc((A.fontes || []).join(", ") || "Yahoo")} · nota geral de 0 a 100 pelos dois livros.</p></div>
        <div id="det"><div class="carregando">Carregando a análise completa…</div></div>`;
      return h;
    },
    apos(el, arg) {
      const tk = escolhida(arg);
      if (!tk) return;
      S.detalhe(tk).then((det) => {
        const alvo = document.getElementById("det");
        if (!alvo || E.atk !== tk) return;
        try { alvo.innerHTML = detalheHtml(tk, det); } catch (e) { console.error(e); alvo.innerHTML = S.vazio("Não foi possível montar a análise: " + S.esc(e.message)); }
      }, () => {
        const alvo = document.getElementById("det");
        if (alvo) alvo.innerHTML = S.vazio("Detalhes desta ação não encontrados. Rode <code>python site/gerar_dados.py</code> de novo.");
      });
    },
  };

  // ---------------------------------------------------------------- Lições
  S.acoes.quiz = (el) => {
    const i = +el.dataset.q, o = +el.dataset.o;
    E.quiz = Object.assign({}, E.quiz || {}, { [i]: o });
    S.render(true);
  };
  S.paginas.licoes = {
    render() {
      const fl = E.lfl || "Todas", LS = S.D.licoes, hoje = S.U().licoes || [];
      let h = S.sec("📚 Lições dos livros", LS.length);
      h += S.cap("Cada lição de Graham e Bazin ligada ao que " + S.oSite + " mostra hoje: quais ações ilustram a lição neste momento.");
      h += `<div class="seg">${["Todas", "Graham", "Bazin"].map((x) => `<button class="${x === fl ? "on" : ""}" data-st="lfl=${x}">${x === "Graham" ? "📘 " : x === "Bazin" ? "📗 " : ""}${x}</button>`).join("")}</div>`;
      h += `<div class="grade g2">${LS.map((x, i) => [x, i]).filter(([x]) => fl === "Todas" || x.livro === fl).map(([x, i]) => {
        const hj = hoje[i] || {}, cor = x.livro === "Graham" ? "var(--azul)" : "var(--verde)";
        return `<div class="cartao tom" style="--c:${cor}"><div class="linha"><span style="font-size:1.4rem">${x.emoji}</span><div><div class="tit">${S.esc(x.titulo)}</div><div class="peq mut">${x.livro === "Graham" ? "📘 O Investidor Inteligente" : "📗 Faça Fortuna com Ações"} · ${S.esc(x.cap)}</div></div></div>
          <p style="margin:8px 0 4px;font-weight:600">“${S.esc(x.frase)}”</p><p class="peq" style="margin:0 0 6px">${S.esc(x.texto)}</p>
          <div class="peq mut">🧩 <b>${S.app ? "No app" : "No site"}:</b> ${S.esc(x.no_app)}</div>
          ${hj.txt ? S.aviso(`📍 <b>Hoje:</b> ${S.esc(hj.txt)}${(hj.tks || []).length ? `<div class="chips" style="margin-top:5px">${hj.tks.map((t) => `<a class="chip" style="--c:var(--roxo)" href="#acao/${t}">${t}</a>`).join("")}</div>` : ""}`, "var(--roxo)") : ""}</div>`;
      }).join("")}</div>`;

      // calculadoras
      const lpa = S.ok(E.clpa) ? E.clpa : 2, vpa = S.ok(E.cvpa) ? E.cvpa : 10, dv = S.ok(E.cdv) ? E.cdv : 1.2, cy = S.ok(E.cy) ? E.cy : S.D.meta.dy, cp = S.ok(E.cp) ? E.cp : 18;
      const ng = lpa > 0 && vpa > 0 ? Math.sqrt(22.5 * lpa * vpa) : NaN, teto = cy > 0 ? dv / (cy / 100) : NaN;
      h += S.sec("🧮 Calculadoras");
      h += `<div class="grade"><div class="cartao"><div class="tit">📘 Número de Graham</div><div class="form"><label class="campo">LPA (R$)<input type="number" step="0.01" data-in="clpa" value="${lpa}"></label><label class="campo">VPA (R$)<input type="number" step="0.01" data-in="cvpa" value="${vpa}"></label><label class="campo">Preço (R$)<input type="number" step="0.01" data-in="cp" value="${cp}"></label></div>
        ${S.k([{ r: "√(22,5 × LPA × VPA)", v: S.brl(ng), c: "var(--azul)" }, { r: "Margem", v: S.pct((ng / cp - 1) * 100, 0), c: S.cv(ng - cp) }], 2)}</div>
        <div class="cartao"><div class="tit">📗 Preço teto de Bazin</div><div class="form"><label class="campo">Dividendo anual (R$)<input type="number" step="0.01" data-in="cdv" value="${dv}"></label><label class="campo">Yield mínimo (%)<input type="number" step="0.5" data-in="cy" value="${cy}"></label><label class="campo">Preço (R$)<input type="number" step="0.01" data-in="cp" value="${cp}"></label></div>
        ${S.k([{ r: "Dividendo ÷ yield", v: S.brl(teto), c: "var(--verde)" }, { r: "Yield no preço", v: cp > 0 ? S.num((dv / cp) * 100, 1) + "%" : "—", c: cp <= teto ? "var(--verde)" : "var(--verm)" }], 2)}</div></div>`;

      // checklist de uma ação
      const ck = E.lck && S.A(E.lck) ? E.lck : S.indicadas()[0] || S.tks()[0];
      h += S.sec("✅ Checklist dos dois livros");
      h += `<div class="cartao"><label class="campo" style="max-width:420px">Ação<select data-in="lck">${Object.keys(S.D.acoes).sort().map((t) => `<option value="${t}" ${t === ck ? "selected" : ""}>${t} · ${S.esc(S.nome(t))}</option>`).join("")}</select></label>
        <div id="lck" style="margin-top:8px"><div class="carregando">Carregando…</div></div></div>`;

      // quiz
      const resp = E.quiz || {}, Q = S.D.quiz, certas = Object.entries(resp).filter(([i, o]) => Q[i] && Q[i][2] === o).length;
      h += S.sec("🎯 Teste de fixação", `${certas}/${Q.length}`);
      h += `<div class="grade g2">${Q.map(([p, ops, certa, expl], i) => {
        const r = resp[i];
        return `<div class="cartao"><div class="tit" style="font-size:.95rem">${i + 1}. ${S.esc(p)}</div>${ops.map((o, j) => `<button class="op ${r != null ? (j === certa ? "certa" : j === r ? "errada" : "") : ""}" data-ac="quiz" data-q="${i}" data-o="${j}" ${r != null ? "disabled" : ""}>${S.esc(o)}</button>`).join("")}
          ${r != null ? `<p class="peq" style="margin:6px 0 0">${r === certa ? "✅ Certo!" : "❌ Não."} ${S.esc(expl)}</p>` : ""}</div>`;
      }).join("")}</div>${Object.keys(resp).length ? `<button class="btn sec2 mini" data-st="quiz=">Recomeçar o teste</button>` : ""}`;

      h += S.sec("📖 Glossário");
      h += `<div class="cartao">${Object.entries(S.D.glossario).map(([k, v]) => `<div class="ent"><div class="txt"><b>${S.esc(k)}</b><small>${S.esc(v)}</small></div></div>`).join("")}</div>`;
      return h;
    },
    apos() {
      const ck = E.lck && S.A(E.lck) ? E.lck : S.indicadas()[0] || S.tks()[0];
      if (E.quiz === "") E.quiz = {};
      S.detalhe(ck).then((det) => {
        const el = document.getElementById("lck");
        if (!el) return;
        const it = det.checklist || [];
        el.innerHTML = it.length ? ["Graham", "Bazin"].map((lv) => `<div class="tit" style="font-size:.92rem;margin-top:6px">${lv === "Graham" ? "📘" : "📗"} ${lv} · ${it.filter((x) => x[0] === lv && x[2]).length}/${it.filter((x) => x[0] === lv).length}</div>` +
          it.filter((x) => x[0] === lv).map(([, n, v, d]) => `<div class="ent"><div class="ico">${ic(v)}</div><div class="txt"><b>${S.esc(n)}</b><small>${S.esc(d)}</small></div></div>`).join("")).join("") : S.vazio("Sem checklist para esta ação.");
      }, () => {});
    },
  };
})();
