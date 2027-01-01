/* Minha carteira (site): guardada só neste navegador, no mesmo formato do app (TICKER:qtd:preço médio[:data]).
   Veredito, saúde, aporte e proventos seguem carteira.py; o comparativo com CDI e Ibovespa segue o do app. */
(function () {
  "use strict";
  const S = window.S;
  const C = (S.cart = {});
  C.CHAVE = "qb3_carteira";
  C.ORDEM = { "Avaliar venda": 0, "Atenção": 1, "Pode comprar mais": 2, "Manter": 3, "Sem dados": 4 };
  C.COR = { "Avaliar venda": "var(--verm)", "Atenção": "#d07a00", "Pode comprar mais": "var(--verde)", "Manter": "var(--azul)",
    "Sem dados": "var(--cinza)" };

  C.normalizar = (t) => String(t || "").trim().toUpperCase().replace(".SA", "");
  C.valido = (t) => /^[A-Z]{4}[0-9]{1,2}$/.test(C.normalizar(t));
  C.dataIso = (v) => {
    v = String(v || "").trim();
    if (!v) return null;
    let m = v.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) return `${m[1]}-${m[2]}-${m[3]}`;
    m = v.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/);
    if (m) return `${m[3].length === 2 ? "20" + m[3] : m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
    return null;
  };
  C.ler = (txt) => {
    const out = [];
    String(txt || "").split("|").forEach((p) => {
      const a = p.split(":");
      if (a.length !== 3 && a.length !== 4) return;
      const t = C.normalizar(a[0]), q = parseFloat(a[1]), pm = parseFloat(a[2]);
      const d = a.length === 4 ? C.dataIso(a[3]) : null;
      if (C.valido(t) && q > 0 && pm > 0) out.push({ t, q, pm, d });
    });
    return out;
  };
  const g = (v) => String(+(+v).toFixed(6));
  C.escrever = (cart) => cart.map((c) => `${c.t}:${g(c.q)}:${g(+c.pm.toFixed(4))}` + (c.d ? ":" + c.d : "")).join("|");
  C.carregar = () => { try { return C.ler(localStorage.getItem(C.CHAVE)); } catch (e) { return []; } };
  C.salvar = (cart) => localStorage.setItem(C.CHAVE, C.escrever(cart));
  const dataMedia = (d1, v1, d2, v2) => {
    if (!d1 || !d2 || v1 + v2 <= 0) return null;
    const o1 = new Date(d1 + "T12:00:00Z").getTime(), o2 = new Date(d2 + "T12:00:00Z").getTime();
    return new Date((o1 * v1 + o2 * v2) / (v1 + v2)).toISOString().slice(0, 10);
  };
  C.juntar = (cart, t, q, pm, d) => {
    t = C.normalizar(t);
    const novo = cart.map((c) => Object.assign({}, c));
    const c = novo.find((x) => x.t === t);
    if (c) {
      const tot = c.q + q;
      c.d = dataMedia(c.d, c.q * c.pm, d, q * pm);
      c.pm = (c.q * c.pm + q * pm) / tot;
      c.q = tot;
      return novo;
    }
    return novo.concat([{ t, q, pm, d: d || null }]);
  };
  C.paraCsv = (cart) => "\ufeffTicker;Quantidade;Preço médio (R$);Comprou em\n" +
    cart.map((c) => [c.t, S.num(c.q, c.q % 1 ? 2 : 0).replace(/\./g, ""), S.num(c.pm, 4).replace(/\./g, ""), c.d || ""].join(";")).join("\n");
  C.deCsv = (txt) => {
    const linhas = String(txt || "").replace(/^\ufeff/, "").split(/\r?\n/).filter((l) => l.trim());
    if (!linhas.length) return [];
    const sep = linhas[0].includes(";") ? ";" : ",";
    const num = (v) => {
      v = String(v || "").replace(/R\$|\s/g, "");
      if (v.includes(",")) v = v.replace(/\./g, "").replace(",", ".");
      return parseFloat(v);
    };
    let cart = [];
    linhas.slice(/[a-z]/i.test(linhas[0].split(sep)[1] || "") ? 1 : 0).forEach((l) => {
      const c = l.split(sep), t = C.normalizar(c[0]), q = num(c[1]), pm = num(c[2]);
      if (C.valido(t) && q > 0 && pm > 0) cart = C.juntar(cart, t, q, pm, C.dataIso(c[3]));
    });
    return cart;
  };

  // ---------------------------------------------------------------- veredito pelos livros
  C.lerLivros = (l, b, lim, dyMin, resPct) => {
    const preco = l["Preço (R$)"], bons = [], sinais = [];
    const crit = {};
    (b._bazin || []).forEach(([n, v]) => (crit[n.split(" ")[0]] = v));
    const divs = b._divs || [], ys = b._ys || [], anos = b._anos || [];
    if (l["Aprovada Graham"]) bons.push("Graham aprova: passa nos critérios de " + String(l["Classificação de Graham"] || "").split(":")[0].toLowerCase());
    if (l["Bazin aprovada"]) bons.push(`Bazin aprova: dividendos de pelo menos ${S.num(dyMin, 0)}% nos últimos 3 anos`);
    if (S.ok(lim) && preco <= lim) bons.push(`Abaixo do preço máximo de compra (${S.brl(lim)}): ainda está em promoção`);
    if (divs.length && divs.every((d) => d <= 0))
      sinais.push(["venda", "Não pagou dividendos nos últimos 3 anos: para Bazin, ação sem dividendo 'não existe'"]);
    else if (ys.length >= 2 && ys.slice(-2).every((y) => S.ok(y) && y < dyMin) && !l["Bazin aprovada"])
      sinais.push(["venda", `Bazin: yield abaixo de ${S.num(dyMin, 0)}% em ${anos[anos.length - 2]} (${S.num(ys[ys.length - 2], 1)}%) e ${anos[anos.length - 1]} (${S.num(ys[ys.length - 1], 1)}%), a regra de venda dele`]);
    if (crit.Empresa === false) sinais.push(["venda", "A empresa teve prejuízo: dividendo sólido só sai de lucro"]);
    if (crit.Endividamento === false) sinais.push(["atencao", "Dívida de longo prazo maior que o patrimônio: Bazin vende quando a empresa se endivida demais"]);
    const gn = l["Nº de Graham (R$)"];
    if (S.ok(gn) && gn > 0 && preco > 1.5 * gn)
      sinais.push(["atencao", `Preço ${S.num((preco / gn - 1) * 100, 0)}% acima do nº de Graham (${S.brl(gn)}): a margem de segurança acabou`]);
    const venda = sinais.some((s) => s[0] === "venda");
    if (S.ok(resPct) && resPct <= -15 && !venda)
      bons.push(`Caiu ${S.num(Math.abs(resPct), 0)}% desde a compra, mas sem sinal de venda dos livros: Graham e Bazin não vendem só porque o preço caiu`);
    let v;
    if (venda) v = "Avaliar venda";
    else if (sinais.length) v = "Atenção";
    else if (S.ok(lim) && preco <= lim) v = "Pode comprar mais";
    else {
      v = "Manter";
      if (!(l["Aprovada Graham"] || l["Bazin aprovada"])) bons.push("Hoje não passa nos critérios dos livros, mas também não há sinal de venda");
      else if (S.ok(lim)) bons.push(`Aprovada, mas acima do preço máximo de compra (${S.brl(lim)}): segure e não aumente`);
    }
    return [v, bons, sinais.map((s) => s[1])];
  };

  C.posicoes = (cart) => {
    const dyMin = S.D.meta.dy;
    const out = cart.map((c) => {
      const base = { Ticker: c.t, q: c.q, pm: c.pm, d: c.d, custo: c.q * c.pm };
      const A = S.A(c.t);
      if (!A) return Object.assign(base, { Veredito: "Sem dados", favor: [], sinais: [(S.app ? "Sem cotação no app: confira o código " + c.t + "." : "Sem cotação no site: confira o código ou gere os dados com --extras " + c.t)], Setor: "—" });
      const l = A.linha, preco = l["Preço (R$)"], valor = c.q * preco, res = (preco / c.pm - 1) * 100;
      const lim = S.limite(l);
      const [v, bons, sinais] = C.lerLivros(l, A.bazin || {}, lim, dyMin, res);
      const div = S.ok(l["Dividendo médio 3a (R$)"]) ? l["Dividendo médio 3a (R$)"] : 0;
      return Object.assign(base, { Setor: l.Setor, preco, valor, res: valor - base.custo, resPct: res, dia: l["Dia %"],
        divAno: c.q * div, yoc: (div / c.pm) * 100, lim, nota: (A.notas || {}).Nota, gOk: !!l["Aprovada Graham"],
        bOk: !!l["Bazin aprovada"], Veredito: v, favor: bons, sinais });
    });
    const tot = S.soma(out.map((p) => p.valor));
    out.forEach((p) => (p.peso = tot && S.ok(p.valor) ? (p.valor / tot) * 100 : NaN));
    return out.sort((a, b) => C.ORDEM[a.Veredito] - C.ORDEM[b.Veredito] || (b.peso || 0) - (a.peso || 0));
  };

  C.saude = (pos, dyMin) => {
    const ok = pos.filter((p) => p.Veredito !== "Sem dados"), itens = [];
    if (!ok.length) return { nota: NaN, itens };
    const valor = S.soma(ok.map((p) => p.valor)), n = ok.length;
    itens.push([n >= 10 && n <= 30 ? "ok" : n >= 5 ? "alerta" : "ruim", `${S.plural(n, "ação", "ações")} na carteira`,
      n < 10 ? "Graham pede de 10 a 30 ações para diluir o risco de uma empresa ir mal." : n <= 30 ? "Dentro da faixa de Graham (10 a 30)." :
        "Mais de 30 ações: fica difícil acompanhar todas, e o ganho de diversificação é pequeno."]);
    const se = {};
    ok.forEach((p) => (se[p.Setor] = (se[p.Setor] || 0) + p.valor));
    const [nomeS, vS] = Object.entries(se).sort((a, b) => b[1] - a[1])[0];
    const mx = (vS / valor) * 100;
    itens.push([mx <= 40 ? "ok" : "alerta", `Maior setor: ${nomeS} com ${S.num(mx, 0)}%`, mx <= 40 ? "Nenhum setor passa de 40%." :
      "Acima de 40%: um problema no setor (regulação, preço de commodity, juros) afetaria quase tudo de uma vez."]);
    const cota = 100 / n, maior = ok.reduce((a, b) => (b.peso > a.peso ? b : a)), lim = Math.max(2 * cota, 20);
    itens.push([maior.peso <= lim ? "ok" : "alerta", `Maior posição: ${maior.Ticker} com ${S.num(maior.peso, 0)}%`,
      `A cota igual seria ${S.num(cota, 0)}%. ` + (maior.peso <= lim ? "Nenhuma ação pesa demais." :
        "Bazin investe o mesmo valor em cada ação: concentrar aumenta o estrago se ela cair.")]);
    const apr = (S.soma(ok.filter((p) => p.gOk || p.bOk).map((p) => p.valor)) / valor) * 100;
    itens.push([apr >= 60 ? "ok" : apr >= 30 ? "alerta" : "ruim", `${S.num(apr, 0)}% em ações aprovadas pelos livros`,
      apr >= 60 ? "A maior parte do dinheiro está em empresas que passam em Graham ou Bazin." :
        "Boa parte do dinheiro está em ações que hoje não passam nos critérios de nenhum dos dois."]);
    const custo = S.soma(ok.map((p) => p.custo)), y = custo ? (S.soma(ok.map((p) => p.divAno)) / custo) * 100 : 0;
    itens.push([y >= dyMin ? "ok" : y >= dyMin * 0.6 ? "alerta" : "ruim", `Yield sobre o custo: ${S.num(y, 1)}%`,
      `Bazin quer pelo menos ${S.num(dyMin, 0)}% ao ano em dividendos sobre o que você pagou.` + (y >= dyMin ? "" : " A carteira rende menos que isso.")]);
    const vd = ok.filter((p) => p.Veredito === "Avaliar venda"), pv = (S.soma(vd.map((p) => p.valor)) / valor) * 100;
    itens.push([vd.length ? "ruim" : "ok", vd.length ? `Sinal de venda em ${vd.map((p) => p.Ticker).join(", ")} (${S.num(pv, 0)}%)` : "Nenhum sinal de venda",
      vd.length ? "Regra de venda de Bazin (yield abaixo do mínimo por 2 anos, sem dividendos) ou prejuízo. Leia o cartão da ação antes de decidir." :
        "Nenhuma ação bateu na regra de venda de Bazin nem deu prejuízo."]);
    const pts = { ok: 1, alerta: 0.5, ruim: 0 };
    return { nota: (S.soma(itens.map((i) => pts[i[0]])) / itens.length) * 100, itens };
  };

  /** Cotas iguais (Bazin): completa quem pode receber aporte e inclui as melhores em promoção até ter 10 ações. */
  C.aporte = (pos, valor, nMin = 10) => {
    const ok = pos.filter((p) => p.Veredito !== "Sem dados");
    if (!(valor > 0) || !pos.length) return [];
    const tem = new Set(pos.map((p) => p.Ticker));
    let cands = ok.filter((p) => p.Veredito === "Pode comprar mais").map((p) => ({ t: p.Ticker, preco: p.preco, valor: p.valor, setor: p.Setor, sit: "Já tem" }));
    const novas = S.D.ordem_indicadas.filter((t) => S.A(t) && !tem.has(t)).sort((a, b) => (S.nota(b) || 0) - (S.nota(a) || 0))
      .slice(0, Math.max(nMin - ok.length, 0)).map((t) => ({ t, preco: S.L(t)["Preço (R$)"], valor: 0, setor: S.L(t).Setor, sit: "Nova" }));
    cands = cands.concat(novas);
    if (!cands.length) return [];
    const total = S.soma(ok.map((p) => p.valor)) + valor, alvo = total / (ok.length + novas.length);
    let gap = cands.map((c) => Math.max(alvo - c.valor, 0));
    if (S.soma(gap) <= 0) gap = cands.map(() => 1);
    const sg = S.soma(gap);
    cands.forEach((c, i) => (c.acoes = Math.floor((valor * gap[i]) / sg / c.preco)));
    let sobra = valor - S.soma(cands.map((c) => c.acoes * c.preco));
    for (let k = 0; k < 200; k++) {
      let melhor = null, mf = 0;
      cands.forEach((c) => { const f = alvo - (c.valor + c.acoes * c.preco); if (c.preco <= sobra && f > mf) { mf = f; melhor = c; } });
      if (!melhor) break;
      melhor.acoes++; sobra -= melhor.preco;
    }
    cands.forEach((c) => (c.comprar = c.acoes * c.preco));
    return cands.filter((c) => c.acoes > 0).sort((a, b) => b.comprar - a.comprar);
  };

  /** Proventos anunciados na B3 aplicados às quantidades de hoje. */
  C.proventos = (cart, hoje) => {
    const ini = S.isoMeses(hoje, -12), receber = [], garantir = [], meses = {};
    cart.forEach((c) => {
      ((S.A(c.t) || {}).proventos || []).forEach((i) => {
        const dc = i[0], v = +i[1], tipo = i[2], pg = S.pgto(i[3]) || "", tot = v * c.q;
        const it = { t: c.t, dc, pg, tipo, por: v, tot };
        if (dc > hoje) garantir.push(it);
        else if (pg && pg > hoje) receber.push(it);
        const ref = pg || dc;
        if (ini < ref && ref <= hoje) meses[ref.slice(0, 7)] = (meses[ref.slice(0, 7)] || 0) + tot;
      });
    });
    const agrupar = (lst, k) => {
      const g = {};
      lst.forEach((x) => {
        const ch = x.t + "|" + x[k];
        if (g[ch]) { g[ch].tot += x.tot; g[ch].por += x.por; if (!g[ch].tipo.includes(x.tipo)) g[ch].tipo += " e " + x.tipo; }
        else g[ch] = Object.assign({}, x);
      });
      return Object.values(g);
    };
    const serie = [];
    for (let k = 11; k >= 0; k--) { const m = S.isoMeses(hoje.slice(0, 7) + "-01", -k).slice(0, 7); serie.push([m, meses[m] || 0]); }
    return { receber: agrupar(receber, "pg").sort((a, b) => (a.pg < b.pg ? -1 : 1)),
      garantir: agrupar(garantir, "dc").sort((a, b) => (a.dc < b.dc ? -1 : 1)), meses: serie };
  };

  // ---------------------------------------------------------------- valorização × CDI × Ibovespa
  function ffillEm(datasFonte, valores, datasAlvo) {
    const out = new Array(datasAlvo.length).fill(null);
    let j = -1;
    for (let i = 0; i < datasAlvo.length; i++) {
      while (j + 1 < datasFonte.length && datasFonte[j + 1] <= datasAlvo[i]) j++;
      out[i] = j >= 0 ? valores[j] : null;
    }
    return out;
  }
  C.vsCdi = (cart) => {
    const qtd = {};
    cart.forEach((c) => (qtd[c.t] = (qtd[c.t] || 0) + c.q));
    const datas = S.D.cot.datas, P = {}, fora = [];
    Object.keys(qtd).forEach((t) => {
      const s = S.D.cot.acoes[t];
      if (!s || !S.A(t) || s.filter(S.ok).length < 20) { fora.push(t); return; }
      const v = s.slice();
      for (let i = 1; i < v.length; i++) if (!S.ok(v[i]) && S.ok(v[i - 1])) v[i] = v[i - 1];
      v[v.length - 1] = S.L(t)["Preço (R$)"];
      P[t] = v;
    });
    const tks = Object.keys(P);
    if (!tks.length) return null;
    const n = datas.length, fim = datas[n - 1];
    const D = {};
    tks.forEach((t) => {
      D[t] = new Array(n).fill(0);
      (S.A(t).div_datas || []).forEach(([dc, v]) => {
        if (dc < datas[0]) return;
        let k = datas.findIndex((d) => d >= dc);
        if (k >= 0) D[t][k] += +v;
      });
    });
    const cdi = S.D.cdi || [];
    let acc = 1;
    const cIdx = cdi.map(([, r]) => (acc *= 1 + r / 100));
    const Cs = ffillEm(cdi.map((x) => x[0]), cIdx, datas);
    const ib = S.D.ibov && S.D.ibov.datas ? ffillEm(S.D.ibov.datas, S.D.ibov.v, datas) : null;
    const janela = (i0) => {
      const ok = tks.filter((t) => S.ok(P[t][i0]));
      if (!ok.length || !S.ok(Cs[i0])) return null;
      const v0 = S.soma(ok.map((t) => P[t][i0] * qtd[t]));
      const cum = {};
      ok.forEach((t) => (cum[t] = 0));
      const cartS = [], cdiS = [], ibS = [], ds = [];
      let prov = 0;
      for (let i = i0; i < n; i++) {
        let val = 0;
        prov = 0;
        ok.forEach((t) => { if (i > i0) cum[t] += D[t][i]; val += P[t][i] * qtd[t]; prov += cum[t] * qtd[t]; });
        ds.push(datas[i]);
        cartS.push(((val + prov) / v0) * 100 - 100);
        cdiS.push((Cs[i] / Cs[i0]) * 100 - 100);
        ibS.push(ib && S.ok(ib[i0]) && S.ok(ib[i]) ? (ib[i] / ib[i0]) * 100 - 100 : null);
      }
      return { ini: datas[i0], v0, datas: ds, cart: cartS, cdi: cdiS, ib: ib && S.ok(ib[i0]) ? ibS : null, prov, n: ok.length,
        fora: tks.filter((t) => !ok.includes(t)) };
    };
    const alvos = [["1M", "1 mês", S.isoMeses(fim, -1)], ["3M", "3 meses", S.isoMeses(fim, -3)], ["6M", "6 meses", S.isoMeses(fim, -6)],
      ["12M", "12 meses", S.isoMeses(fim, -12)], ["No ano", "No ano", (+fim.slice(0, 4) - 1) + "-12-31"]];
    const jan = {};
    alvos.forEach(([cod, nome, alvo]) => {
      let i0 = -1;
      for (let i = n - 1; i >= 0; i--) if (datas[i] <= alvo) { i0 = i; break; }
      if (i0 >= 0 && S.dias(datas[i0], alvo) <= 7) {
        const j = janela(i0);
        if (j && j.cart.length > 1) jan[cod] = Object.assign(j, { nome });
      }
    });
    return { jan, fora };
  };
})();
