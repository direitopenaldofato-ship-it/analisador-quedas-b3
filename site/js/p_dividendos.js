/* Aba Dividendos (Bazin): método, Bazin hoje, agenda da B3, ranking pela ótica de Bazin, preço teto × preço,
   quase lá e venderia, calendário de pagamentos, cotas iguais, bola de neve e viver de dividendos. */
(function () {
  "use strict";
  const S = window.S, E = S.estado;

  function bolaDeNeve(inicial, aporte, dy, cresc, anos) {
    const g = Math.pow(1 + cresc / 100, 1 / 12) - 1, y = dy / 100 / 12, out = { sim: [], nao: [] };
    [true, false].forEach((reinv) => {
      let pat = inicial, caixa = 0, inv = inicial;
      for (let mes = 1; mes <= anos * 12; mes++) {
        pat *= 1 + g;
        const div = pat * y;
        pat += aporte; inv += aporte;
        if (reinv) pat += div; else caixa += div;
        if (mes % 12 === 0) out[reinv ? "sim" : "nao"].push({ ano: mes / 12, pat, inv, renda: pat * y, caixa });
      }
    });
    return out;
  }

  S.paginas.dividendos = {
    render() {
      const m = S.D.meta, dy = m.dy, rf = m.rf, L = S.linhas(), hoje = S.hoje(), uni = new Set(S.tks());
      const apr = L.filter((l) => l["Bazin aprovada"]).sort((a, b) => (b["DY médio 3a %"] || 0) - (a["DY médio 3a %"] || 0));
      const dyAp = S.mediana(apr.map((l) => l["DY médio 3a %"]));
      let h = `<div class="cartao" style="background:linear-gradient(135deg,color-mix(in srgb,var(--verde) 9%,var(--card)),var(--card))">
        <div class="tit">📗 O método de Bazin em 4 regras</div><p class="peq mut" style="margin:2px 0 10px">Décio Bazin, <i>Faça Fortuna com Ações</i>: compre empresas que pagam dividendos altos e regulares, a preço que garanta o rendimento mínimo.</p>
        <div class="grade" style="grid-template-columns:repeat(auto-fill,minmax(210px,1fr))">
        ${[["💰", "Rendimento mínimo", `Ação só vale se render pelo menos <b>${S.num(dy, 0)}% ao ano</b> em dividendos. Preço teto = dividendo médio × <b>${S.num(100 / dy, 2)}</b>.`, "var(--verde)"],
          ["📆", "Regularidade", "Dividendos pagos nos <b>3 últimos anos</b>, todos acima do mínimo. Dividendo sólido só sai de lucro.", "var(--azul)"],
          ["🏗️", "Dívida sob controle", "Dívida de longo prazo <b>menor que o patrimônio</b>. Bazin desconfia de empresa endividada (não se aplica a bancos).", "var(--ambar)"],
          ["🚪", "Quando vender", `Yield abaixo de ${S.num(dy, 0)}% <b>por dois anos seguidos</b>, prejuízo ou dívida excessiva. Não vende só porque caiu.`, "var(--verm)"]].map(([ic, t, d, c]) =>
          `<div style="border-left:4px solid ${c};padding:4px 0 4px 10px"><b>${ic} ${t}</b><div class="peq" style="margin-top:2px">${d}</div></div>`).join("")}</div>
        <div class="aviso" style="--c:${dyAp >= rf ? "var(--verde)" : "var(--ambar)"};margin-top:10px">As aprovadas pagam em mediana <b>${S.ok(dyAp) ? S.num(dyAp, 1) + "%" : "—"}</b> ao ano; a renda fixa de referência paga <b>${S.num(rf, 1)}%</b>.
          ${S.ok(dyAp) ? (dyAp >= rf ? `✓ ${S.num(dyAp - rf, 1)} p.p. acima da renda fixa.` : `${S.num(rf - dyAp, 1)} p.p. abaixo da renda fixa.`) : ""} E o dividendo ainda cresce com o lucro; o juro não.</div></div>`;

      // Bazin hoje
      const quase = L.filter((l) => !l["Bazin aprovada"]).filter((l) => {
        const reg = S.ok(l["DY médio 3a %"]) && l["Dividendo médio 3a (R$)"] > 0, acima = S.ok(l["Preço teto Bazin (R$)"]) && l["Preço (R$)"] > l["Preço teto Bazin (R$)"];
        const perto = l["DY médio 3a %"] >= dy * 0.6, semLucro = /^(Especulação|Dados)/.test(l["Classificação de Graham"] || "");
        return (String(l["Classificação Bazin"]).startsWith("Bazin: faixa") || (reg && acima && perto)) && !semLucro;
      }).map((l) => Object.assign(l, { falta: (1 - l["Preço teto Bazin (R$)"] / l["Preço (R$)"]) * 100 })).sort((a, b) => a.falta - b.falta);
      const vend = L.filter((l) => String(l["Classificação Bazin"]).startsWith("Abaixo")).sort((a, b) => (a["DY 12m %"] || 0) - (b["DY 12m %"] || 0));
      h += S.sec("📗 Bazin hoje", apr.length);
      h += S.k([{ r: "Aprovadas por Bazin", v: apr.length, i: `de ${L.length} ações`, c: "var(--verde)" }, { r: "Yield mediano", v: S.ok(dyAp) ? S.num(dyAp, 1) + "%" : "—", i: "das aprovadas, 3 anos" },
        { r: "Quase lá", v: quase.length, i: "bons pagadores acima do teto" }, { r: "Bazin venderia", v: vend.length, i: `yield abaixo de ${S.num(dy, 0)}% há 2 anos`, c: vend.length ? "var(--verm)" : "" }], 4);
      if (apr.length) {
        const med = ["🥇", "🥈", "🥉"];
        h += `<div class="grade">${apr.slice(0, 3).map((l, i) => `<div class="cartao"><div class="linha"><span class="medalha">${med[i]}</span><div>${S.lnk(l.Ticker)}<div class="peq mut">${S.esc(S.nome(l.Ticker))}</div></div>
          <div class="dir"><b style="font-size:1.25rem;color:var(--verde)">${S.num(l["DY médio 3a %"], 1)}%</b><div class="peq mut">ao ano, média de 3 anos</div></div></div>
          <div class="peq" style="margin-top:8px;display:grid;grid-template-columns:1fr auto;gap:2px 8px;justify-items:end"><style>.pod-x{justify-self:start}</style><span class="mut pod-x">Preço hoje</span><b class="num">${S.brl(l["Preço (R$)"])}</b>
          <span class="mut pod-x">Preço teto</span><b class="num" style="color:var(--verde)">${S.brl(l["Preço teto Bazin (R$)"])}</b><span class="mut pod-x">Margem até o teto</span><b class="num ${S.cls(l["Margem Bazin %"])}">${S.pct(l["Margem Bazin %"], 0)}</b></div></div>`).join("")}</div>`;
      }

      // agenda
      const ag = (S.D.agenda || []).filter((x) => uni.has(x.Ticker));
      h += S.sec("📅 Agenda de proventos", ag.length);
      h += S.cap("Proventos anunciados na B3 com data com ainda por vir ou pagamento futuro. Quem tiver a ação no fim da data com recebe.");
      h += ag.length ? `<div class="tbw"><table class="tb"><tr><th>Ação</th><th class="l">Tipo</th><th>Por ação</th><th>Yield</th><th>Data com</th><th>Pagamento</th><th class="l">Situação</th></tr>${ag.map((x) => {
        const p = S.L(x.Ticker)["Preço (R$)"];
        return `<tr><td>${S.lnk(x.Ticker)}</td><td class="l">${S.esc(x.Tipo)}</td><td>${S.brl(x["Valor (R$)"], 4)}</td><td>${p ? S.num((x["Valor (R$)"] / p) * 100, 2) + "%" : "—"}</td><td>${S.dmy(x["Data com"])}</td><td>${S.pgto(x.Pagamento) ? S.dmy(x.Pagamento) : "a definir"}</td>
          <td class="l">${x["Data com"] >= hoje ? S.chip("📌 Ainda dá tempo", "var(--azul)") : S.chip("💵 A pagar", "var(--verde)")}</td></tr>`; }).join("")}</table></div>` : S.vazio("Nenhum provento anunciado com data futura para estas ações.");

      // ranking Bazin
      const so = E.bso !== "todas";
      const rk = L.filter((l) => (so ? l["Bazin aprovada"] || quase.includes(l) : (l["Dividendo médio 3a (R$)"] || 0) > 0)).map((l) => Object.assign(l, { dv: S.A(l.Ticker).div || {} }))
        .sort((a, b) => (b.dv.nota || 0) - (a.dv.nota || 0));
      h += S.sec("🏅 Ações pela ótica de Bazin", rk.length);
      h += S.cap("Nota Bazin de 0 a 100: renda (30), constância (25), preço (25) e solidez (20).");
      h += `<div class="seg"><button class="${so ? "on" : ""}" data-st="bso=aprov">Aprovadas e quase lá</button><button class="${so ? "" : "on"}" data-st="bso=todas">Todas que pagam</button></div>`;
      h += rk.length ? `<div class="tbw"><table class="tb"><tr><th>Ação</th><th>Nota</th><th>Yield 12m</th><th>Yield 3a</th><th>Preço</th><th>Teto</th><th>Margem</th><th>Anos seguidos</th><th class="l">Tendência</th><th class="l">Bazin</th></tr>${rk.map((l) => {
        const c = l.dv.consistencia || {};
        return `<tr><td>${S.lnk(l.Ticker)}</td><td>${S.notaHtml(l.dv.nota)}</td><td>${S.ok(l["DY 12m %"]) ? S.num(l["DY 12m %"], 1) + "%" : "—"}</td><td><b>${S.ok(l["DY médio 3a %"]) ? S.num(l["DY médio 3a %"], 1) + "%" : "—"}</b></td>
          <td>${S.brl(l["Preço (R$)"])}</td><td>${S.brl(l["Preço teto Bazin (R$)"])}</td><td class="${S.cls(l["Margem Bazin %"])}">${S.pct(l["Margem Bazin %"], 0)}</td><td>${c.seguidos != null ? c.seguidos : "—"}</td>
          <td class="l">${S.esc(c.tendencia || "—")}</td><td class="l">${S.chip(S.esc(l.Bazin || ""), l["Bazin aprovada"] ? "var(--verde)" : "var(--cinza)")}</td></tr>`; }).join("")}</table></div>` : S.vazio("Nenhuma.");

      // preço × teto
      const pt = apr.concat(quase).filter((l) => S.ok(l["Preço teto Bazin (R$)"])).slice(0, 16);
      if (pt.length) {
        h += S.sec("💲 Preço teto × preço de hoje");
        h += S.cap("A barra é o preço de hoje; o traço verde é o preço teto. Barra antes do traço = abaixo do teto, ainda remunera pelo menos " + S.num(dy, 0) + "%.");
        h += `<div class="cartao">${pt.map((l) => { const p = l["Preço (R$)"], t = l["Preço teto Bazin (R$)"], mx = Math.max(p, t) * 1.08, ok = p <= t;
          return `<div style="display:grid;grid-template-columns:58px 1fr auto;gap:8px;align-items:center;margin:7px 0;font-size:.8rem">${S.lnk(l.Ticker)}
            <div style="position:relative;height:14px;background:var(--ln2);border-radius:5px"><span style="position:absolute;left:0;top:0;bottom:0;width:${(p / mx) * 100}%;border-radius:5px;background:${ok ? "var(--verde)" : "var(--ambar)"};opacity:.75"></span>
            <span style="position:absolute;top:-3px;bottom:-3px;width:3px;border-radius:2px;background:var(--verde);left:${(t / mx) * 100}%"></span></div>
            <span class="num" style="text-align:right;white-space:nowrap">${S.num(p, 2)} <span class="mut">/ ${S.num(t, 2)}</span></span></div>`; }).join("")}<p class="cap" style="margin:6px 0 0">Valores em reais: preço de hoje / preço teto.</p></div>`;
      }

      h += `<div class="grade">`;
      h += `<div><h2 class="sec">🔜 Quase lá <span class="cnt">${quase.length}</span></h2>${S.cap("Bons pagadores ainda acima do teto, ou na faixa aceitável de 5% a 6%.")}<div class="cartao">${quase.length ? quase.slice(0, 10).map((l) =>
        `<div class="ent"><div class="ico" style="--c:var(--ambar)">🔜</div><div class="txt"><b>${S.lnk(l.Ticker)} ${S.ok(l.falta) && l.falta > 0 ? `precisa cair ${S.num(l.falta, 1)}%` : "na faixa aceitável"}</b><small>Yield 3a ${S.num(l["DY médio 3a %"], 1)}% · teto ${S.brl(l["Preço teto Bazin (R$)"])} · hoje ${S.brl(l["Preço (R$)"])}</small></div></div>`).join("") : '<p class="mut peq">Nenhuma.</p>'}</div></div>`;
      h += `<div><h2 class="sec">🚪 Bazin venderia <span class="cnt">${vend.length}</span></h2>${S.cap(`Yield abaixo de ${S.num(dy, 0)}% nos dois últimos anos: a regra de venda dele.`)}<div class="cartao">${vend.length ? vend.slice(0, 10).map((l) => {
        const b = S.A(l.Ticker).bazin || {}, ys = b._ys || [], an = b._anos || [];
        return `<div class="ent"><div class="ico" style="--c:var(--verm)">🚪</div><div class="txt"><b>${S.lnk(l.Ticker)} rende ${S.num(l["DY 12m %"], 1)}% em 12 meses</b><small>${an.slice(-2).map((a, i) => `${a}: ${S.num(ys.slice(-2)[i], 1)}%`).join(" · ")}</small></div></div>`; }).join("") : '<p class="mut peq">Nenhuma.</p>'}</div></div>`;
      h += `</div>`;

      // calendário
      const cal = apr.map((l) => [l.Ticker, ((S.A(l.Ticker).div || {}).meses) || {}]).filter(([, ms]) => Object.keys(ms).length);
      if (cal.length) {
        const esc = [], cob = new Set(), rest = cal.map((c) => c[0]), mapa = Object.fromEntries(cal);
        while (rest.length && esc.length < 10 && cob.size < 12) {
          let melhor = null, ganho = 0;
          rest.forEach((t) => { const g = Object.keys(mapa[t]).filter((mm) => !cob.has(mm)).length; if (g > ganho) { ganho = g; melhor = t; } });
          if (!melhor) break;
          esc.push(melhor); Object.keys(mapa[melhor]).forEach((mm) => cob.add(mm)); rest.splice(rest.indexOf(melhor), 1);
        }
        h += S.sec("🗓️ Calendário de pagamentos");
        h += S.cap("Em que meses cada aprovada costuma pagar (pela data de pagamento da B3 ou, sem ela, pelos últimos 24 meses). Quanto mais forte a cor, maior a fatia do ano.");
        h += `<div class="cartao" style="overflow-x:auto"><div class="meses"><span></span>${S.MESES.map((x) => `<span class="h">${x}</span>`).join("")}
          ${cal.slice(0, 14).map(([t, ms]) => `<span>${S.lnk(t)}</span>${S.MESES.map((_, i) => { const w = ms[String(i + 1)] || 0;
            return `<span class="m" title="${t} · ${S.MESES[i]}: ${S.num(w * 100, 0)}% da renda do ano" style="${w ? `background:color-mix(in srgb,var(--verde) ${Math.round(25 + w * 160)}%,transparent)` : ""}"></span>`; }).join("")}`).join("")}</div>
          <div class="aviso" style="--c:var(--verde);margin-top:10px">💡 <b>Renda todo mês:</b> com ${esc.map(S.lnk).join(", ")} você recebe em <b>${cob.size} de 12 meses</b>${cob.size < 12 ? ` (faltam ${S.MESES.filter((_, i) => !cob.has(String(i + 1))).join(", ")})` : ""}.</div></div>`;
      }

      // cotas iguais
      const promo = apr.filter((l) => l["Preço (R$)"] <= l["Preço teto Bazin (R$)"]);
      const vC = S.ok(E.bval) ? E.bval : 20000;
      h += S.sec("⚖️ Carteira em cotas iguais");
      h += S.cap("Bazin dividia o dinheiro em partes iguais entre as ações aprovadas abaixo do preço teto.");
      if (promo.length) {
        const cota = vC / promo.length, ls = promo.map((l) => { const n = Math.floor(cota / l["Preço (R$)"]); return { t: l.Ticker, n, inv: n * l["Preço (R$)"], renda: n * (l["Dividendo médio 3a (R$)"] || 0) }; });
        const inv = S.soma(ls.map((x) => x.inv)), renda = S.soma(ls.map((x) => x.renda));
        h += `<div class="cartao"><div class="form"><label class="campo">Valor (R$)<input type="number" min="0" step="1000" inputmode="decimal" data-in="bval" value="${vC}"></label></div>
          ${S.k([{ r: "Ações", v: promo.length, i: "cota de " + S.brl(cota, 0) }, { r: "Renda por ano", v: S.brl(renda, 0), c: "var(--verde)", i: "média de 3 anos" }, { r: "Por mês, em média", v: S.brl(renda / 12, 0), i: inv ? S.num((renda / inv) * 100, 1) + "% ao ano" : "" }], "3m")}
          <div class="tbw" style="margin:0"><table class="tb"><tr><th>Ação</th><th>Ações</th><th>Investido</th><th>Renda/ano</th></tr>${ls.map((x) => `<tr><td>${S.lnk(x.t)}</td><td><b>${x.n}</b></td><td>${S.brl(x.inv, 0)}</td><td>${S.brl(x.renda, 0)}</td></tr>`).join("")}</table></div></div>`;
      } else h += S.vazio("Nenhuma aprovada está abaixo do preço teto agora.");

      // bola de neve
      const bi = S.ok(E.bi) ? E.bi : 10000, ba = S.ok(E.ba) ? E.ba : 1000, bdy = S.ok(E.bdy) ? E.bdy : (S.ok(dyAp) ? Math.round(dyAp * 10) / 10 : dy), bc = S.ok(E.bc) ? E.bc : 4, bn = S.clip(S.ok(E.bn) ? E.bn : 20, 1, 50);
      const bn_ = bolaDeNeve(bi, ba, bdy, bc, bn), fS = bn_.sim[bn_.sim.length - 1], fN = bn_.nao[bn_.nao.length - 1];
      h += S.sec("❄️ Bola de neve: reinvestir os dividendos");
      h += S.cap("Simulação mês a mês: o preço e o dividendo crescem juntos (yield constante). Compara reinvestir os dividendos com sacá-los.");
      const anoAtual = +hoje.slice(0, 4), datas = bn_.sim.map((x) => `${anoAtual + x.ano}-01-01`);
      h += `<div class="cartao"><div class="form"><label class="campo">Valor inicial (R$)<input type="number" min="0" step="1000" data-in="bi" value="${bi}"></label>
        <label class="campo">Aporte por mês (R$)<input type="number" min="0" step="100" data-in="ba" value="${ba}"></label>
        <label class="campo">Dividend yield (% a.a.)<input type="number" min="0" max="30" step="0.5" data-in="bdy" value="${bdy}"></label>
        <label class="campo">Crescimento dos dividendos (% a.a.)<input type="number" min="-10" max="30" step="0.5" data-in="bc" value="${bc}"></label>
        <label class="campo">Anos<input type="number" min="1" max="50" data-in="bn" value="${bn}"></label></div>
        ${S.k([{ r: `Reinvestindo, em ${bn} anos`, v: S.brlc(fS.pat), i: `renda de ${S.brlc(fS.renda)}/mês`, c: "var(--verde)" }, { r: "Sacando os dividendos", v: S.brlc(fN.pat), i: `+ ${S.brlc(fN.caixa)} sacados` },
          { r: "Você aplicou", v: S.brlc(fS.inv), i: `${S.num(fS.pat / fS.inv, 1)}× o que aplicou` }], "3m")}
        ${S.grafLinhas({ datas, series: [{ nome: "Reinvestindo", cor: "var(--verde)", v: bn_.sim.map((x) => x.pat), area: true, base: 0 }, { nome: "Sacando", cor: "var(--azul)", v: bn_.nao.map((x) => x.pat) },
          { nome: "Aplicado", cor: "var(--cinza)", v: bn_.sim.map((x) => x.inv), tracejado: true }], ymin: 0, fmt: (v) => S.brlc(v).replace("R$ ", ""), fmtTip: S.brlc, fmtFim: (v) => S.brlc(v).replace("R$ ", ""), h: 230, padL: 58,
          extraTip: (i) => `· ano ${bn_.sim[i].ano}`, rotulo: "Bola de neve" })}</div>`;

      // viver de dividendos
      const rm = S.ok(E.brm) ? E.brm : 5000, cap = (rm * 12) / (bdy / 100);
      let anos = null;
      for (let i = 0; i < bn_.sim.length; i++) if (bn_.sim[i].renda >= rm) { anos = bn_.sim[i].ano; break; }
      h += S.sec("🎯 Viver de dividendos");
      h += `<div class="cartao"><div class="form"><label class="campo">Renda que você quer por mês (R$)<input type="number" min="0" step="500" data-in="brm" value="${rm}"></label></div>
        ${S.k([{ r: "Patrimônio necessário", v: S.brlc(cap), i: `com yield de ${S.num(bdy, 1)}% ao ano`, c: "var(--roxo)" },
          { r: "Com o plano da bola de neve", v: anos ? `${anos} ${anos === 1 ? "ano" : "anos"}` : `mais de ${bn} anos`, i: anos ? `em ${anoAtual + anos}` : "aumente o aporte ou o prazo" }], 2)}
        <p class="peq mut" style="margin:0">Conta de Bazin: renda anual ÷ yield. Os dividendos variam com o lucro das empresas; não é garantia de renda.</p></div>`;
      return h;
    },
  };
})();
