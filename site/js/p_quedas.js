/* Abas Ranking de quedas e Quedas por setor. */
(function () {
  "use strict";
  const S = window.S, E = S.estado;
  const PER = [["Hoje", "Dia %", 1], ["5 dias", "5 dias %", 5], ["1 mês", "1 mês %", 21], ["3 meses", "3 meses %", 63],
    ["6 meses", "6 meses %", 126], ["12 meses", "12 meses %", 252], ["Da máxima", "Da máx. 52s %", null], ["Pontuação", "Pontuação de queda", null]];
  const LONGO = { "Hoje": "hoje", "5 dias": "em 5 dias", "1 mês": "em 1 mês", "3 meses": "em 3 meses", "6 meses": "em 6 meses",
    "12 meses": "em 12 meses", "Da máxima": "desde a máxima de 52 semanas", "Pontuação": "pela pontuação de queda" };
  const JANELA = { 1: "1 dia", 5: "5 dias", 21: "1 mês", 63: "3 meses", 126: "6 meses", 252: "12 meses" };

  S.ibovVar = (n) => {
    const v = (S.D.ibov || {}).v || [], k = v.length;
    if (k < 2) return NaN;
    if (n == null) return (v[k - 1] / Math.max(...v.slice(-252)) - 1) * 100;
    return k > n ? (v[k - 1] / v[k - 1 - n] - 1) * 100 : NaN;
  };
  const recup = (q) => (q > -100 ? (1 / (1 + q / 100) - 1) * 100 : Infinity);

  // ---------------------------------------------------------------- Ranking de quedas
  S.paginas.ranking = {
    render() {
      const per = PER.find((p) => p[0] === E.rper) || PER[0], [nome, col, n] = per;
      const setor = E.rset || "", qmin = S.ok(E.rqmin) ? E.rqmin : 0;
      let L = S.linhas().filter((l) => S.ok(l[col]));
      if (E.rap) L = L.filter((l) => l.Aprovada);
      if (E.rrsi) L = L.filter((l) => l["RSI 14"] < 30);
      if (E.rmm) L = L.filter((l) => l["vs MM200 %"] < 0);
      if (setor) L = L.filter((l) => S.grupo(l.Ticker) === setor);
      if (nome !== "Pontuação" && qmin > 0) L = L.filter((l) => l[col] <= -qmin);
      L.sort((a, b) => (nome === "Pontuação" ? b[col] - a[col] : a[col] - b[col]));
      const lista = nome === "Pontuação" ? L.slice(0, 25) : L.filter((l) => l[col] < 0).slice(0, 25);
      const ib = nome === "Pontuação" ? NaN : S.ibovVar(n), setores = Array.from(new Set(S.tks().map(S.grupo))).sort();
      let h = S.sec("📉 Ranking de quedas");
      h += `<div class="seg">${PER.map(([p]) => `<button class="${p === nome ? "on" : ""}" data-st="rper=${p}">${p}</button>`).join("")}</div>`;
      h += `<div class="filtros"><button class="fch ${E.rap ? "on" : ""}" data-tg="rap">Só aprovadas por Graham ou Bazin</button><button class="fch ${E.rrsi ? "on" : ""}" data-tg="rrsi">Só sobrevendidas (RSI &lt; 30)</button>
        <button class="fch ${E.rmm ? "on" : ""}" data-tg="rmm">Só abaixo da MM200</button></div>
        <div class="form" style="grid-template-columns:repeat(auto-fill,minmax(190px,1fr))"><label class="campo">Setor<select data-in="rset"><option value="">Todos</option>${setores.map((s) => `<option ${s === setor ? "selected" : ""}>${S.esc(s)}</option>`).join("")}</select></label>
        ${nome !== "Pontuação" ? `<label class="campo">Queda mínima (%)<input type="number" min="0" max="80" step="1" data-in="rqmin" value="${qmin}"></label>` : ""}</div>`;
      const caem = L.filter((l) => l[col] < 0).length;
      h += S.k([{ r: nome === "Pontuação" ? "Ações listadas" : "Em queda " + LONGO[nome], v: nome === "Pontuação" ? L.length : `${caem} de ${L.length}` },
        { r: "Mediana " + (nome === "Pontuação" ? "da pontuação" : LONGO[nome]), v: nome === "Pontuação" ? S.num(S.mediana(L.map((l) => l[col])), 0) : S.pct(S.mediana(L.map((l) => l[col]))), c: nome === "Pontuação" ? "" : S.cv(S.mediana(L.map((l) => l[col]))) },
        { r: "Ibovespa " + (nome === "Pontuação" ? "" : LONGO[nome]), v: S.pct(ib), c: S.cv(ib) }], "3m");
      h += S.sec(nome === "Pontuação" ? "Quedas mais intensas" : "Maiores quedas · " + LONGO[nome], lista.length);
      if (nome === "Pontuação") h += S.cap("A pontuação (0 a 100) junta a distância da máxima, a queda de 1 e 3 meses, o RSI, a média de 200 dias e os pregões seguidos em queda.");
      const mx = Math.max(...lista.map((l) => Math.abs(l[col])), 1);
      h += lista.length ? `<div class="grade g2">${lista.map((l, i) => {
        const A = S.A(l.Ticker), rr = (A.ranking || {})[nome] || {}, ra = rr.raridade || {}, dp = rr.depois || {}, v = l[col];
        let txt = "";
        if (S.ok(ra.pior_que) && v < 0 && nome !== "Pontuação") txt += `<div class="peq" style="margin-top:6px">📏 ${n ? "Queda" : "Distância da máxima"} pior que em <b>${S.num(ra.pior_que, 0)}%</b> ${n ? "das janelas de " + JANELA[n] : "dos dias"} desde ${S.dmyy(ra.desde)}. Pior: ${S.pct(ra.pior, 0)} em ${S.dmyy(ra.data_pior)}.</div>`;
        if (S.ok(dp.mediana)) txt += `<div class="peq" style="margin-top:4px">🔁 Nas <b>${dp.n}</b> vezes em que caiu assim, 3 meses depois: mediana <b class="${S.cls(dp.mediana)}">${S.pct(dp.mediana, 1)}</b>, subiu em ${dp.positivos} de ${dp.n}.</div>`;
        return `<div class="cartao ac"><div class="cab"><span class="nota" style="--c:var(--cinza)">${i + 1}º</span><div><div>${S.lnk(l.Ticker)} <span class="mut peq">${S.esc(S.grupo(l.Ticker))}</span></div><div class="nm">${S.esc(A.nome)}</div></div>
          <div class="px"><b class="${nome === "Pontuação" ? "" : S.cls(v)}">${nome === "Pontuação" ? S.num(v, 0) + " pts" : S.pct(v)}</b><span class="peq mut">${S.brl(l["Preço (R$)"])}</span></div></div>
          <div style="margin:8px 0 4px">${S.bar((Math.abs(v) / mx) * 100, nome === "Pontuação" ? "var(--roxo)" : v < 0 ? "var(--verm)" : "var(--verde)")}</div>
          <div class="meta">${S.selos(l)}${(A.selos || []).map(([t, c]) => S.chip(S.esc(t), c)).join("")}</div>
          ${nome !== "Pontuação" && v < 0 ? `<div class="peq mut">Precisa subir ${S.pct(recup(v), 0)} para voltar ao ponto de partida${S.ok(ib) ? ` · Ibovespa ${S.pct(ib)} no mesmo período` : ""}.</div>` : ""}${txt}</div>`;
      }).join("")}</div>` : S.vazio(L.length && nome !== "Pontuação" ? `Nenhuma ação caiu ${LONGO[nome]} com esses filtros.` : "Nenhuma ação passa nesses filtros.");

      // mapa de calor
      const cols = PER.slice(0, 7), base = S.linhas().filter((l) => !setor || S.grupo(l.Ticker) === setor)
        .sort((a, b) => (nome === "Pontuação" ? (b[col] || 0) - (a[col] || 0) : (a[col] || 0) - (b[col] || 0)));
      const cor = (v) => { if (!S.ok(v)) return "transparent"; const a = S.clip(Math.abs(v) / 25, 0.12, 1); return v < 0 ? `rgba(194,59,59,${a})` : `rgba(31,138,76,${a})`; };
      h += S.sec("🗺️ Mapa de calor");
      h += S.cap("Variação de cada ação em cada período. Vermelho mais forte = queda maior.");
      h += `<div class="tbw" style="max-height:520px;overflow:auto"><table class="tb calor"><tr><th>Ação</th>${cols.map(([p]) => `<th style="text-align:center">${p === "Da máxima" ? "Da máx." : p}</th>`).join("")}</tr>${base.map((l) =>
        `<tr><td>${S.lnk(l.Ticker)}</td>${cols.map(([, c]) => `<td style="background:${cor(l[c])};${Math.abs(l[c] || 0) < 3 ? "color:var(--tx)" : ""}">${S.ok(l[c]) ? S.num(l[c], 0) : "—"}</td>`).join("")}</tr>`).join("")}</table></div>`;
      return h;
    },
  };

  // ---------------------------------------------------------------- Quedas por setor
  S.paginas.setores = {
    render() {
      const pers = PER.slice(0, 7), per = pers.find((p) => p[0] === E.sper) || pers[2], [nome, col, n] = per;
      const ib = S.ibovVar(n), dy = S.D.meta.dy, L = S.linhas(), g = {};
      L.forEach((l) => { const k = S.grupo(l.Ticker); (g[k] = g[k] || []).push(l); });
      const res = Object.entries(g).map(([k, d]) => {
        const v = d.map((l) => l[col]), pl = d.map((l) => l["P/L"]).filter((x) => x > 0);
        const ord = d.slice().filter((l) => S.ok(l[col])).sort((a, b) => a[col] - b[col]);
        return { k, n: d.length, var: S.mediana(v), caindo: (v.filter((x) => x < 0).length / d.length) * 100, mm: (d.filter((l) => l["vs MM200 %"] < 0).length / d.length) * 100,
          aprov: d.filter((l) => l.Aprovada).map((l) => l.Ticker), dep: d.filter(S.deprimida).map((l) => l.Ticker), dy: S.mediana(d.map((l) => l["DY médio 3a %"])),
          pl: S.mediana(pl), pvpa: S.mediana(d.map((l) => l["P/VPA"])), margem: S.mediana(d.map((l) => l["Margem de Graham %"])), acoes: ord,
          r3: S.mediana(d.map((l) => l["3 meses %"])), r1: S.mediana(d.map((l) => l["1 mês %"])) };
      }).sort((a, b) => a.var - b.var);
      let h = S.sec("🏭 Quedas por setor");
      h += `<div class="seg">${pers.map(([p]) => `<button class="${p === nome ? "on" : ""}" data-st="sper=${p}">${p}</button>`).join("")}</div>`;
      h += S.cap(`Variação mediana das ações de cada setor ${LONGO[nome]}${S.ok(ib) ? `, contra ${S.pct(ib)} do Ibovespa` : ""}.${S.uni === "besst" ? " No modo BESST, Bancos e Seguros aparecem separados." : ""}`);
      const mx = Math.max(...res.map((r) => Math.abs(r.var) || 0), Math.abs(ib) || 0, 1);
      const barra = (v, c) => `<div class="div0"><i>${v < 0 ? `<em style="width:${(Math.abs(v) / mx) * 100}%;background:${c}"></em>` : ""}</i><i>${v >= 0 ? `<em style="width:${(v / mx) * 100}%;background:${c}"></em>` : ""}</i></div>`;
      h += `<div class="cartao"><div style="display:grid;grid-template-columns:minmax(90px,170px) 1fr 62px;gap:6px 10px;align-items:center;font-size:.84rem">
        ${res.map((r) => `<span><b>${S.esc(r.k)}</b></span>${barra(r.var, r.var < 0 ? "var(--verm)" : "var(--verde)")}<b class="num ${S.cls(r.var)}" style="text-align:right">${S.pct(r.var)}</b>`).join("")}
        ${S.ok(ib) ? `<span class="mut">Ibovespa</span>${barra(ib, "var(--azul)")}<span class="num" style="text-align:right">${S.pct(ib)}</span>` : ""}</div></div>`;

      h += S.sec("Setor a setor", res.length);
      h += `<div class="grade g2">${res.map((r) => {
        const partes = [];
        if (r.var < 0 && r.caindo >= 75) partes.push(`queda generalizada (${S.num(r.caindo, 0)}% das ações caíram ${LONGO[nome]}): o motivo costuma ser o setor ou o mercado, não uma empresa`);
        else if (r.var < 0 && r.caindo <= 50) partes.push("a queda se concentra em poucas empresas: vale olhar o que aconteceu com elas");
        else if (r.var >= 0) partes.push("setor em alta no período: promoções são raras");
        if (r.aprov.length) partes.push(`${r.aprov.length} aprovada${r.aprov.length > 1 ? "s" : ""} pelos livros`);
        if (S.ok(r.dy) && r.dy >= dy) partes.push(`yield mediano de ${S.num(r.dy, 1)}%, acima do mínimo de Bazin`);
        if (S.ok(r.margem) && r.margem > 0) partes.push(`preço mediano ${S.num(r.margem, 0)}% abaixo do nº de Graham`);
        let lt = partes.join("; ");
        lt = lt ? lt[0].toUpperCase() + lt.slice(1) + "." : "";
        const amx = Math.max(...r.acoes.map((l) => Math.abs(l[col])), 1);
        return `<div class="cartao tom" style="--c:${r.var < 0 ? "var(--verm)" : "var(--verde)"}"><div class="linha"><div><div class="tit">${S.esc(r.k)}</div><div class="peq mut">${r.n} ações · ${S.num(r.caindo, 0)}% em queda · ${S.num(r.mm, 0)}% abaixo da MM200</div></div>
          <div class="dir"><b class="${S.cls(r.var)}" style="font-size:1.2rem">${S.pct(r.var)}</b><div class="peq mut">${S.ok(ib) ? S.pp(r.var - ib) + " vs Ibov." : ""}</div></div></div>
          ${S.k([{ r: "Yield 3a", v: S.ok(r.dy) ? S.num(r.dy, 1) + "%" : "—" }, { r: "P/L", v: S.num(r.pl, 1) }, { r: "P/VPA", v: S.num(r.pvpa, 2) }], "3m")}
          <div style="display:grid;grid-template-columns:58px 1fr 54px;gap:3px 8px;align-items:center;font-size:.8rem">${r.acoes.map((l) =>
            `${S.lnk(l.Ticker)}<div class="div0"><i>${l[col] < 0 ? `<em style="width:${(Math.abs(l[col]) / amx) * 100}%;background:var(--verm)"></em>` : ""}</i><i>${l[col] >= 0 ? `<em style="width:${(l[col] / amx) * 100}%;background:var(--verde)"></em>` : ""}</i></div><span class="num ${S.cls(l[col])}" style="text-align:right">${S.pct(l[col], 1)}</span>`).join("")}</div>
          ${lt ? `<p class="peq" style="margin:8px 0 0">${S.esc(lt)}</p>` : ""}
          ${r.dep.length ? `<div class="chips" style="margin-top:6px">${S.chip("🎭 Deprimidas: " + r.dep.join(", "), "var(--roxo)")}</div>` : ""}</div>`;
      }).join("")}</div>`;

      const ib3 = S.ibovVar(63), ib1 = S.ibovVar(21);
      const rot = res.map((r) => { const a = r.r3 - (S.ok(ib3) ? ib3 : 0), b = r.r1 - (S.ok(ib1) ? ib1 : 0);
        return Object.assign({}, r, { rel3: a, rel1: b, fase: a >= 0 && b >= 0 ? "Liderando" : a >= 0 ? "Perdendo força" : b >= 0 ? "Melhorando" : "Ficando para trás" }); });
      const FASE = { "Liderando": ["🚀", "var(--verde)"], "Perdendo força": ["🍂", "var(--ambar)"], "Melhorando": ["🌱", "var(--azul)"], "Ficando para trás": ["🐢", "var(--verm)"] };
      h += S.sec("🔄 Rotação dos setores");
      h += S.cap("Força relativa contra o Ibovespa: tendência em 3 meses e momento em 1 mês. Setores “ficando para trás” são onde o Sr. Mercado costuma esquecer boas empresas.");
      h += `<div class="tbw"><table class="tb"><tr><th>Setor</th><th class="l">Fase</th><th>3 meses vs Ibov.</th><th>1 mês vs Ibov.</th></tr>${rot.sort((a, b) => a.rel3 - b.rel3).map((r) =>
        `<tr><td><b>${S.esc(r.k)}</b></td><td class="l">${S.chip(FASE[r.fase][0] + " " + r.fase, FASE[r.fase][1])}</td><td class="${S.cls(r.rel3)}">${S.pp(r.rel3)}</td><td class="${S.cls(r.rel1)}">${S.pp(r.rel1)}</td></tr>`).join("")}</table></div>`;
      return h;
    },
  };
})();
