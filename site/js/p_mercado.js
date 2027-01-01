/* Abas Hoje, Ações em promoção e Sr. Mercado × valor. */
(function () {
  "use strict";
  const S = window.S, E = S.estado;

  // ---------------------------------------------------------------- comuns
  const HUMOR_CURTO = {
    "Eufórico": "Quase tudo subiu. Para Graham, hora de cautela, não de pressa.",
    "Otimista": "Promoções são raras: compre só abaixo do preço máximo.",
    "Indeciso": "As oportunidades aparecem ação por ação.",
    "Pessimista": "Boas empresas começam a aparecer com desconto.",
    "Deprimido": "Para Graham, o melhor momento para quem tem caixa.",
  };
  S.hoje = () => S.agoraSP().iso;
  S.indicadas = () => {
    const uni = new Set(S.tks());
    return S.D.ordem_indicadas.filter((t) => uni.has(t) && S.A(t).indicada);
  };
  S.novasSemana = (dias = 7) => {
    const h = (S.D.alertas || {}).historico || [];
    if (!h.length) return new Set();
    const ult = h.map((x) => x.data).sort().pop().slice(0, 10), corte = S.isoMais(ult, -dias);
    return new Set(h.filter((x) => x.data.slice(0, 10) >= corte && String(x.evento).startsWith("entrou")).map((x) => x.ticker));
  };
  S.proventoFuturo = (tk) => ((S.A(tk) || {}).proventos || []).some((i) => i[0] >= S.hoje());
  S.naMira = () => S.linhas().filter((l) => l.Aprovada && !String(l["Classificação de Graham"]).startsWith("Dados"))
    .map((l) => Object.assign(l, { lim: S.limite(l) }))
    .filter((l) => S.ok(l.lim) && l["Preço (R$)"] > l.lim)
    .map((l) => Object.assign(l, { falta: (1 - l.lim / l["Preço (R$)"]) * 100 }))
    .sort((a, b) => a.falta - b.falta);

  /** Cartão de ação em promoção. */
  S.cartaoPromo = (tk, extra) => {
    const A = S.A(tk), l = A.linha, ind = A.indicada || {}, lim = ind["Comprar até (R$)"] != null ? ind["Comprar até (R$)"] : S.limite(l);
    const folga = ind["Folga %"] != null ? ind["Folga %"] : S.ok(lim) ? (lim / l["Preço (R$)"] - 1) * 100 : NaN;
    return `<div class="cartao ac"><div class="cab">${S.notaHtml(A.notas.Nota)}<div><div>${S.lnk(tk)} <span class="mut peq">${S.esc(S.grupo(tk))}</span></div>
      <div class="nm">${S.esc(A.nome)}</div></div><div class="px"><b>${S.brl(l["Preço (R$)"])}</b><span class="peq ${S.cls(l["Dia %"])}">${S.pct(l["Dia %"])} no dia</span></div></div>
      <div class="meta">${S.selos(l)}</div>${S.regua(l, lim)}
      ${S.k([{ r: "Comprar até", v: S.brl(lim), c: "var(--verde)" }, { r: "Folga", v: S.pct(folga, 0), c: S.cv(folga) },
        { r: "Dividend yield", v: S.ok(l["DY médio 3a %"]) ? S.num(l["DY médio 3a %"], 1) + "%" : "—", i: "média de 3 anos" }], "3m")}
      ${ind.Motivos ? `<div class="mot">${S.esc(String(ind.Motivos).replace(/,(?=[A-Za-zÀ-ú])/g, ", "))}</div>` : ""}${extra || ""}</div>`;
  };

  // ---------------------------------------------------------------- Hoje
  S.paginas.hoje = {
    render() {
      const L = S.linhas(), m = S.D.meta, hoje = S.hoje(), hum = S.U().humor || {};
      const ib = S.D.ibov || {}, nI = (ib.v || []).length;
      const ibV = nI ? ib.v[nI - 1] : NaN, ibD = nI > 1 ? (ib.v[nI - 1] / ib.v[nI - 2] - 1) * 100 : NaN, ibData = nI ? ib.datas[nI - 1] : null;
      const dia = L.map((l) => l["Dia %"]).filter(S.ok), sobem = dia.filter((v) => v > 0.05).length, caem = dia.filter((v) => v < -0.05).length;
      const ind = S.indicadas(), dep = S.D.ordem_deprimidas.filter((t) => S.tks().includes(t));
      const passado = ibData && ibData !== hoje;
      const destaque = ind.slice().sort((a, b) => (S.nota(b) || 0) - (S.nota(a) || 0))[0];
      let frase = S.ok(ibD) ? (passado ? `No último pregão (${S.dm(ibData)}), o Ibovespa ${ibD >= 0 ? "subiu" : "caiu"} ${S.num(Math.abs(ibD), 1)}% e ${sobem} de ${dia.length} ações subiram. `
        : `Dia de **${ibD >= 0.3 ? "alta" : ibD <= -0.3 ? "queda" : "estabilidade"}**: o Ibovespa ${ibD >= 0 ? "sobe" : "cai"} ${S.num(Math.abs(ibD), 1)}% e ${sobem} de ${dia.length} ações sobem. `) : "";
      if (hum.faixa) frase += `O Sr. Mercado está **${hum.faixa.toLowerCase()}** (humor ${Math.round(hum.valor)} de 100). `;
      frase += ind.length ? `**${ind.length}** ${ind.length === 1 ? "ação está" : "ações estão"} em promoção pelos livros; destaque: **${destaque}**.`
        : "Nenhuma ação está em promoção pelos livros: Graham e Bazin esperariam na renda fixa.";
      const [est, txtP] = S.fer.pregao();
      // ---- painel do topo, igual ao do app principal: Ibovespa, humor do Sr. Mercado e as ações do app no dia
      const iv = ib.v || [], idt = ib.datas || [], cD = S.ok(ibD) && ibD < 0 ? "var(--verm)" : "var(--verde)";
      const rel = (k) => (nI > k ? (iv[nI - 1] / iv[nI - 1 - k] - 1) * 100 : NaN);
      const ibMes = rel(21), ibAno = nI > 253 ? rel(252) : NaN, ibMax = nI ? (ibV / Math.max(...iv.slice(-252)) - 1) * 100 : NaN;
      const ptsD = nI > 1 ? iv[nI - 1] - iv[nI - 2] : NaN, rotIb = passado ? "em " + S.dm(ibData) : "hoje";
      const [chipP, ...restoP] = txtP.split(":"), notaP = restoP.join(":").trim();
      const cor = (x) => (S.ok(x) && x < 0 ? "var(--verm)" : "var(--verde)");
      let h = `<div class="ibx" style="--t:${nI ? cD : "var(--cinza)"}"><div class="r1"><span class="lb">Ibovespa</span>
        <span class="pg${est === "aberto" ? " on" : ""}"><i></i>${S.esc(chipP.trim())}</span></div>`;
      if (nI > 22) {
        const PER = [["1M", 22, "Último mês", S.dm, S.dm], ["3M", 63, "Últimos 3 meses", S.dm, S.dm],
          ["1A", 253, "Últimos 12 meses", S.dmyy, S.mesAno], ["5A", 1260, "Últimos 5 anos", S.dmyy, (d) => d.slice(0, 4)]];
        const per = PER.find((x) => x[0] === E.ibper) || PER[1];
        h += `<div class="r2"><span class="ix">${S.num(ibV, 0)}</span><span class="dv" style="background:${cD}">${ibD >= 0 ? "▲" : "▼"} ${S.pct(ibD, 2)}</span>
          <span class="pts" style="color:${cD}">${ptsD >= 0 ? "+" : "−"}${S.num(Math.abs(ptsD), 0)} pts ${rotIb}</span></div>
          <div class="st3"><div><small>1 mês</small><b style="color:${cor(ibMes)}">${S.pct(ibMes, 1)}</b></div>
          <div><small>12 meses</small><b style="color:${S.ok(ibAno) ? cor(ibAno) : "inherit"}">${S.ok(ibAno) ? S.pct(ibAno, 1) : "—"}</b></div>
          <div><small>Da máxima (1 ano)</small><b style="color:${ibMax < -0.05 ? cor(ibMax) : "inherit"}">${ibMax < -0.05 ? S.pct(ibMax, 1) : "na máxima"}</b></div></div>
          <div class="ibt" role="tablist" aria-label="Período do gráfico">${PER.map((x) => `<button type="button" role="tab" aria-selected="${x === per}" class="${x === per ? "on" : ""}" data-st="ibper=${x[0]}">${x[0]}</button>`).join("")}</div>
          ${S.ibGraf(iv.slice(-per[1]), idt.slice(-per[1]), per[2], per[3], per[4])}`;
      } else h += `<div class="r2"><span class="ix">—</span></div><div class="nt">Sem dados do índice agora.</div>`;
      h += `<div class="nt">${S.esc(notaP ? notaP[0].toUpperCase() + notaP.slice(1) : txtP)}${m.ultimo_pregao ? " · última cotação " + S.dmy(m.ultimo_pregao) : ""}</div>`;
      if (hum.faixa) {
        const dif = S.ok(hum.um_mes) ? hum.valor - hum.um_mes : NaN;
        const comp = !S.ok(dif) ? "" : Math.abs(dif) < 1 ? " · igual a 1 mês atrás" : ` · ${dif > 0 ? "▲" : "▼"} ${S.num(Math.abs(dif), 0)} em 1 mês`;
        h += `<div class="sec hu"><div class="gm">${S.medidor(hum.valor, S.D.faixas_humor)}</div><div>
          <div class="lb">Humor do Sr. Mercado</div><div class="hn" style="color:${hum.cor}">${S.esc(hum.faixa)}</div>
          <div class="hv2">${S.num(hum.valor, 0)} de 100${comp}</div><div class="ihl">${S.esc(HUMOR_CURTO[hum.faixa] || "")}</div></div></div>`;
      }
      if (dia.length) {
        const dd = L.filter((l) => S.ok(l["Dia %"])).map((l) => [l.Ticker, l["Dia %"]]).sort((x, y) => x[1] - y[1]);
        const estaveis = dia.length - sobem - caem;
        const quedas = dd.slice(0, 3).filter((x) => x[1] < 0), altas = dd.slice(-3).reverse().filter((x) => x[1] > 0);
        const chips = (rot, l, cls) => l.length ? `<div class="ch"><span>${rot}</span><div>${l.map(([t, v]) => `<a class="${cls}" href="#acao/${encodeURIComponent(t)}">${S.esc(t)} ${S.pct(v, 1)}</a>`).join("")}</div></div>` : "";
        h += `<div class="sec"><div class="sh"><b>Ações do app ${rotIb}</b><span>mediana ${S.pct(S.mediana(dia), 2)}</span></div>
          <div class="am" role="img" aria-label="${sobem} sobem, ${estaveis} ${estaveis === 1 ? "estável" : "estáveis"}, ${caem} caem">${[[sobem, "var(--verde)"], [estaveis, "rgba(128,128,128,.4)"], [caem, "var(--verm)"]]
            .filter(([q]) => q > 0).map(([q, c]) => `<span style="flex:${q} 1 0;background:${c}"></span>`).join("")}</div>
          <div class="aml"><span class="pos">▲ ${sobem} sobem</span><span class="est">${estaveis} ${estaveis === 1 ? "estável" : "estáveis"}</span><span class="neg">▼ ${caem} caem</span></div>
          ${chips("Mais caem", quedas, "dn")}${chips("Mais sobem", altas, "up")}
          <details class="mp"${E.ibmapa ? " open" : ""} data-dobra="ibmapa"><summary>Ver o mapa das ${dd.length} ações <i>▾</i></summary><div class="mpg">${dd.map(([t, v]) => {
            if (Math.abs(v) < 0.05) return `<a href="#acao/${encodeURIComponent(t)}" style="background:rgba(128,128,128,.14)"><b>${S.esc(t)}</b><small>${S.pct(v, 1)}</small></a>`;
            const al = 0.13 + 0.72 * Math.min(Math.abs(v) / 3, 1);
            return `<a href="#acao/${encodeURIComponent(t)}" style="background:color-mix(in srgb,${v > 0 ? "var(--verde)" : "var(--verm)"} ${Math.round(al * 100)}%,transparent);color:${al >= 0.62 ? "#fff" : v > 0 ? "var(--vt)" : "var(--rt)"}"><b>${S.esc(t)}</b><small>${S.pct(v, 1)}</small></a>`;
          }).join("")}</div><div class="mpl"><span>◀ caíram mais</span><span>cor mais forte = variação maior</span><span>subiram mais ▶</span></div></details></div>`;
      }
      const ic = S.ok(ibD) && ibD >= 0.3 ? "📈" : S.ok(ibD) && ibD <= -0.3 ? "📉" : "⚖️";
      const fr = destaque ? S.md(frase).replace(`<b>${S.esc(destaque)}</b>`, `<a href="#acao/${encodeURIComponent(destaque)}">${S.esc(destaque)}</a>`) : S.md(frase);
      h += `<div class="fr"><span class="ifi" aria-hidden="true">${ic}</span><div>${fr}</div></div></div>`;

      const ambos = ind.filter((t) => S.L(t)["Aprovada Graham"] && S.L(t)["Bazin aprovada"]).length;
      const c20 = L.filter((l) => S.ok(l["Da máx. 52s %"]) && l["Da máx. 52s %"] <= -20).length;
      h += S.k([{ r: "🏷️ Em promoção", v: ind.length, i: "indicadas pelos livros", c: "var(--verde)" },
        { r: "📚 Os dois livros", v: ambos, i: "aprovadas por Graham e Bazin", c: "var(--azul)" },
        { r: "🎭 Sr. Mercado deprimido", v: dep.length, i: "caíram e têm valor", c: "var(--roxo)" },
        { r: "📉 Caíram 20% ou mais", v: c20, i: "desde a máxima de 52 semanas", c: "var(--verm)" }], 4);

      // carteira
      const cart = S.cart.carregar();
      if (cart.length) {
        const pos = S.cart.posicoes(cart), ok = pos.filter((p) => p.Veredito !== "Sem dados");
        const val = S.soma(ok.map((p) => p.valor)), custo = S.soma(ok.map((p) => p.custo));
        const diaR = S.soma(ok.map((p) => (S.ok(p.dia) ? p.valor - p.valor / (1 + p.dia / 100) : 0)));
        h += S.sec("💼 Sua carteira");
        h += `<div class="cartao">${S.k([{ r: "Valor hoje", v: S.brlc(val) }, { r: "Resultado", v: S.brlc(val - custo), i: S.pct(custo ? (val / custo - 1) * 100 : NaN), c: S.cv(val - custo) },
          { r: passado ? "Último pregão" : "Hoje", v: S.brlc(diaR), c: S.cv(diaR) }], "3m")}`;
        const at = pos.filter((p) => p.Veredito === "Avaliar venda" || p.Veredito === "Atenção");
        const cm = pos.filter((p) => p.Veredito === "Pode comprar mais");
        h += at.length ? at.map((p) => `<div class="ent"><div class="ico" style="--c:${S.cart.COR[p.Veredito]}">${p.Veredito === "Avaliar venda" ? "🔴" : "🟠"}</div><div class="txt"><b>${S.lnk(p.Ticker)} · ${p.Veredito}</b><small>${S.esc(p.sinais[0] || "")}</small></div></div>`).join("")
          : `<div class="ent"><div class="ico" style="--c:var(--verde)">✅</div><div class="txt"><b>Nenhuma ação pede atenção</b><small>Sem sinal de venda dos livros nas suas ações.</small></div></div>`;
        if (cm.length) h += `<div class="ent"><div class="ico" style="--c:var(--verde)">🟢</div><div class="txt"><b>Podem receber aporte: ${cm.map((p) => S.lnk(p.Ticker)).join(", ")}</b><small>Ainda abaixo do preço máximo dos livros.</small></div></div>`;
        const pv = S.cart.proventos(cart, hoje);
        if (pv.receber.length) h += `<div class="ent"><div class="ico" style="--c:var(--verde)">💵</div><div class="txt"><b>A receber: ${S.brl(S.soma(pv.receber.map((x) => x.tot)))}</b><small>${pv.receber.slice(0, 4).map((x) => `${x.t} ${S.brl(x.tot)} em ${S.dm(x.pg)}`).join(" · ")}</small></div></div>`;
        if (pv.garantir.length) h += `<div class="ent"><div class="ico" style="--c:var(--azul)">📌</div><div class="txt"><b>Data com chegando</b><small>${pv.garantir.slice(0, 4).map((x) => `${x.t}: ${x.tipo} de ${S.brl(x.por, 4)} por ação, data com ${S.dm(x.dc)}`).join(" · ")}</small></div></div>`;
        h += `<div style="margin-top:8px"><a href="#carteira">Abrir a carteira completa ›</a></div></div>`;
      } else {
        h += S.aviso(`💼 Cadastre sua carteira em <a href="#carteira">Minha carteira</a> para ver aqui o que pede atenção, os proventos a receber e quanto ela rendeu contra o CDI e o Ibovespa.`, "var(--roxo)");
      }

      // comprar
      const top = ind.slice().sort((a, b) => (S.nota(b) || 0) - (S.nota(a) || 0)).slice(0, 3);
      h += S.sec("🛒 Para estudar hoje", ind.length);
      h += S.cap("As melhores notas entre as ações que os livros comprariam hoje, abaixo do preço máximo de compra.");
      h += top.length ? `<div class="grade">${top.map((t) => S.cartaoPromo(t)).join("")}</div><a href="#promocao">Ver todas as ações em promoção ›</a>`
        : S.vazio("Nenhuma ação em promoção agora. Veja as que estão na mira, logo abaixo.");
      const mira = S.naMira().slice(0, 4);
      if (mira.length) {
        h += S.sec("🎯 Na mira");
        h += S.cap("Aprovadas pelos livros, mas ainda acima do preço máximo de compra: quanto falta cair.");
        h += `<div class="cartao">${mira.map((l) => `<div class="ent"><div class="ico" style="--c:var(--ambar)">🎯</div><div class="txt"><b>${S.lnk(l.Ticker)} precisa cair ${S.num(l.falta, 1)}%</b><small>${S.brl(l["Preço (R$)"])} hoje · comprar até ${S.brl(l.lim)} · ${S.esc(S.nome(l.Ticker))}</small></div></div>`).join("")}</div>`;
      }

      // agenda
      const uni = new Set(S.tks());
      const ag = (S.D.agenda || []).filter((x) => uni.has(x.Ticker));
      const dc = ag.filter((x) => x["Data com"] >= hoje).sort((a, b) => (a["Data com"] < b["Data com"] ? -1 : 1)).slice(0, 5);
      const pg = ag.filter((x) => S.pgto(x.Pagamento) && x.Pagamento >= hoje).sort((a, b) => (a.Pagamento < b.Pagamento ? -1 : 1)).slice(0, 5);
      if (dc.length || pg.length) {
        h += S.sec("📅 Proventos chegando");
        h += `<div class="grade">`;
        if (dc.length) h += `<div class="cartao"><div class="tit">📌 Ainda dá tempo (data com)</div>${dc.map((x) => `<div class="ent"><div class="ico" style="--c:var(--azul)">${S.dm(x["Data com"])}</div><div class="txt"><b>${S.lnk(x.Ticker)} · ${S.esc(x.Tipo)} de ${S.brl(x["Valor (R$)"], 4)}</b><small>Quem tiver a ação no fim de ${S.dmy(x["Data com"])} recebe${S.pgto(x.Pagamento) ? " em " + S.dmy(x.Pagamento) : ""}.</small></div></div>`).join("")}</div>`;
        if (pg.length) h += `<div class="cartao"><div class="tit">💵 Próximos pagamentos</div>${pg.map((x) => `<div class="ent"><div class="ico" style="--c:var(--verde)">${S.dm(x.Pagamento)}</div><div class="txt"><b>${S.lnk(x.Ticker)} paga ${S.brl(x["Valor (R$)"], 4)} por ação</b><small>${S.esc(x.Tipo)} · data com ${S.dmy(x["Data com"])}</small></div></div>`).join("")}</div>`;
        h += `</div>`;
      }

      // novidades e extremos
      const hist = ((S.D.alertas || {}).historico || []).slice().sort((a, b) => (a.data < b.data ? 1 : -1));
      const nov = hist.filter((x) => x.evento !== "na lista (início)").slice(0, 6);
      const ord = L.filter((l) => S.ok(l["Dia %"])).sort((a, b) => a["Dia %"] - b["Dia %"]);
      h += S.sec(passado ? "⚡ O último pregão" : "⚡ O dia");
      h += `<div class="grade"><div class="cartao"><div class="tit">▼ Maiores quedas</div>${ord.slice(0, 4).map((l) => `<div class="bl" style="margin-top:7px">${S.lnk(l.Ticker)}${S.bar(Math.abs(l["Dia %"]) / Math.max(1, Math.abs(ord[0]["Dia %"])) * 100, "var(--verm)")}<span class="v neg">${S.pct(l["Dia %"])}</span></div>`).join("")}</div>
        <div class="cartao"><div class="tit">▲ Maiores altas</div>${ord.slice(-4).reverse().map((l) => `<div class="bl" style="margin-top:7px">${S.lnk(l.Ticker)}${S.bar(Math.abs(l["Dia %"]) / Math.max(1, Math.abs(ord[ord.length - 1]["Dia %"])) * 100, "var(--verde)")}<span class="v pos">${S.pct(l["Dia %"])}</span></div>`).join("")}</div>
        <div class="cartao"><div class="tit">🔔 Lista do Sr. Mercado (robô de alertas)</div>${nov.length ? nov.map((x) => `<div class="ent"><div class="ico" style="--c:${x.evento === "saiu" ? "var(--cinza)" : "var(--roxo)"}">${x.evento === "saiu" ? "📤" : "📥"}</div><div class="txt"><b>${S.lnk(x.ticker)} ${x.evento === "saiu" ? "saiu da lista" : "entrou na lista"}</b><small>${S.dmy(x.data.slice(0, 10))} · ${S.brl(+x.preco)}${x.selo ? " · " + S.esc(x.selo) : ""}</small></div></div>`).join("")
          : `<p class="mut peq">Sem entradas ou saídas recentes. ${S.plural(Object.keys(((S.D.alertas || {}).estado || {}).lista || {}).length, "ação está", "ações estão")} na lista vigiada.</p>`}</div></div>`;
      return h;
    },
  };

  // ---------------------------------------------------------------- Ações em promoção
  const FILTROS = ["Os dois livros", "Graham aprova", "Bazin aprova", "Sr. Mercado deprimido", "Novas na semana", "Provento anunciado (B3)"];
  const ORDENS = ["Melhor nota", "Maior folga", "Maior dividend yield", "Maior queda desde a máxima"];
  S.acoes.pfiltro = (el) => {
    const f = new Set((E.pf || "").split("|").filter(Boolean)), v = el.dataset.v;
    f.has(v) ? f.delete(v) : f.add(v);
    E.pf = Array.from(f).join("|");
    S.render(true);
  };
  S.paginas.promocao = {
    render() {
      const f = new Set((E.pf || "").split("|").filter(Boolean)), ordem = E.pord || ORDENS[0], setor = E.pset || "";
      const novas = S.novasSemana();
      const todas = S.indicadas();
      let ind = todas.filter((t) => {
        const l = S.L(t);
        if (f.has("Os dois livros") && !(l["Aprovada Graham"] && l["Bazin aprovada"])) return false;
        if (f.has("Graham aprova") && !l["Aprovada Graham"]) return false;
        if (f.has("Bazin aprova") && !l["Bazin aprovada"]) return false;
        if (f.has("Sr. Mercado deprimido") && !S.deprimida(l)) return false;
        if (f.has("Novas na semana") && !novas.has(t)) return false;
        if (f.has("Provento anunciado (B3)") && !S.proventoFuturo(t)) return false;
        if (setor && S.grupo(t) !== setor) return false;
        return true;
      });
      const chave = { "Melhor nota": (t) => -(S.nota(t) || 0), "Maior folga": (t) => -(S.A(t).indicada["Folga %"] || 0),
        "Maior dividend yield": (t) => -(S.L(t)["DY médio 3a %"] || 0), "Maior queda desde a máxima": (t) => S.L(t)["Da máx. 52s %"] || 0 }[ordem];
      ind = ind.sort((a, b) => chave(a) - chave(b));
      const ambos = todas.filter((t) => S.L(t)["Aprovada Graham"] && S.L(t)["Bazin aprovada"]).length;
      const setores = Array.from(new Set(todas.map(S.grupo))).sort();
      let h = S.sec("🏷️ Ações em promoção", todas.length);
      h += S.cap("Passam nos critérios de Graham (defensivo, empreendedor ou net-net) ou de Bazin (6% de dividendos por 3 anos, preço abaixo do teto, sem dívida excessiva) <b>e</b> estão abaixo do preço máximo de compra: o nº de Graham, o teto de Bazin ou o menor dos dois.");
      h += S.k([{ r: "Em promoção", v: todas.length, c: "var(--verde)" }, { r: "Pelos dois livros", v: ambos, c: "var(--roxo)" },
        { r: "Folga mediana", v: S.pct(S.mediana(todas.map((t) => S.A(t).indicada["Folga %"])), 0), i: "até o preço máximo" },
        { r: "Yield mediano", v: S.ok(S.mediana(todas.map((t) => S.L(t)["DY médio 3a %"]))) ? S.num(S.mediana(todas.map((t) => S.L(t)["DY médio 3a %"])), 1) + "%" : "—", i: "média de 3 anos" }], 4);
      h += `<div class="filtros">${FILTROS.map((x) => `<button class="fch ${f.has(x) ? "on" : ""}" data-ac="pfiltro" data-v="${S.esc(x)}">${S.esc(x)}</button>`).join("")}</div>
        <div class="form" style="grid-template-columns:repeat(auto-fill,minmax(190px,1fr))"><label class="campo">Ordenar por<select data-in="pord">${ORDENS.map((o) => `<option ${o === ordem ? "selected" : ""}>${o}</option>`).join("")}</select></label>
        <label class="campo">Setor<select data-in="pset"><option value="">Todos</option>${setores.map((s) => `<option ${s === setor ? "selected" : ""}>${S.esc(s)}</option>`).join("")}</select></label></div>`;
      h += ind.length ? `<div class="grade">${ind.map((t) => S.cartaoPromo(t, novas.has(t) ? `<div style="margin-top:6px">${S.chip("✨ Nova na semana", "var(--ambar)")}</div>` : "")).join("")}</div>`
        : S.vazio(todas.length ? "Nenhuma ação passa nesses filtros. Desligue algum filtro acima." : "Nenhuma ação está em promoção pelos livros agora.");

      const mira = S.naMira();
      h += S.sec("🎯 Na mira: aprovadas, mas ainda caras", mira.length);
      h += S.cap("Boas empresas pelos livros que precisam cair até o preço máximo de compra.");
      h += mira.length ? `<div class="tbw"><table class="tb"><tr><th>Ação</th><th>Preço</th><th>Comprar até</th><th>Falta cair</th><th>Yield 3a</th><th class="l">Livro</th></tr>${mira.map((l) =>
        `<tr><td>${S.lnk(l.Ticker)}</td><td>${S.brl(l["Preço (R$)"])}</td><td>${S.brl(l.lim)}</td><td class="neg"><b>${S.num(l.falta, 1)}%</b></td><td>${S.ok(l["DY médio 3a %"]) ? S.num(l["DY médio 3a %"], 1) + "%" : "—"}</td><td class="l">${S.esc(l.Selo || "")}</td></tr>`).join("")}</table></div>` : S.vazio("Nenhuma aprovada acima do preço máximo.");

      const hist = (S.D.alertas || {}).historico || [];
      if (hist.length) {
        const ult = hist.map((x) => x.data).sort().pop().slice(0, 10), corte = S.isoMais(ult, -30);
        const sai = hist.filter((x) => x.evento === "saiu" && x.data.slice(0, 10) >= corte && S.A(x.ticker));
        if (sai.length) {
          h += S.sec("🚪 Saíram da lista (30 dias)", sai.length);
          h += `<div class="cartao">${sai.map((x) => { const l = S.L(x.ticker), v = (l["Preço (R$)"] / +x.preco - 1) * 100;
            return `<div class="ent"><div class="ico" style="--c:var(--cinza)">📤</div><div class="txt"><b>${S.lnk(x.ticker)} saiu em ${S.dmy(x.data.slice(0, 10))}</b><small>Estava a ${S.brl(+x.preco)}; hoje ${S.brl(l["Preço (R$)"])} (<span class="${S.cls(v)}">${S.pct(v)}</span>). Subiu, perdeu a margem ou deixou de passar nos critérios.</small></div></div>`; }).join("")}</div>`;
        }
      }

      // monte a carteira
      const modos = ["Cotas iguais (Bazin)", "Peso pela nota", "Completar minha carteira"];
      const modo = E.pmodo || modos[0], valor = S.ok(E.pval) ? E.pval : 10000;
      const base = ind.length ? ind : todas, nMax = base.length, qtd = S.clip(S.ok(E.pn) ? E.pn : Math.min(10, nMax), 1, Math.max(1, nMax));
      h += S.sec("🧺 Monte a carteira");
      h += S.cap("Divide um valor entre as ações em promoção da lista acima (com os filtros e a ordem escolhidos). Bazin investe o mesmo valor em cada ação; “Completar” manda o dinheiro primeiro para onde você tem menos.");
      if (base.length) {
        const sel = base.slice(0, qtd), cart = S.cart.carregar(), tenho = {};
        cart.forEach((c) => (tenho[c.t] = (tenho[c.t] || 0) + c.q));
        let linhas = sel.map((t) => ({ t, preco: S.L(t)["Preço (R$)"], div: S.L(t)["Dividendo médio 3a (R$)"] || 0, nota: S.nota(t) || 0, ja: (tenho[t] || 0) * S.L(t)["Preço (R$)"] }));
        if (modo.startsWith("Completar")) {
          let lo = 0, hi = Math.max(...linhas.map((x) => x.ja)) + valor;
          for (let k = 0; k < 60; k++) { const m = (lo + hi) / 2; S.soma(linhas.map((x) => Math.max(m - x.ja, 0))) <= valor ? (lo = m) : (hi = m); }
          linhas.forEach((x) => (x.cota = Math.max(lo - x.ja, 0)));
        } else {
          const sn = S.soma(linhas.map((x) => x.nota));
          linhas.forEach((x) => (x.cota = modo.startsWith("Peso") && sn > 0 ? (valor * x.nota) / sn : valor / linhas.length));
        }
        linhas.forEach((x) => { x.acoes = Math.floor(x.cota / x.preco); x.inv = x.acoes * x.preco; x.renda = x.acoes * x.div; });
        const inv = S.soma(linhas.map((x) => x.inv)), renda = S.soma(linhas.map((x) => x.renda));
        h += `<div class="cartao"><div class="form"><label class="campo">Valor (R$)<input type="number" min="0" step="500" inputmode="decimal" data-in="pval" value="${valor}"></label>
          <label class="campo">Quantas ações (máx. ${nMax})<input type="number" min="1" max="${nMax}" data-in="pn" value="${qtd}"></label>
          <label class="campo">Como dividir<select data-in="pmodo">${modos.map((o) => `<option ${o === modo ? "selected" : ""}>${o}</option>`).join("")}</select></label></div>
          ${S.k([{ r: "Investido", v: S.brl(inv, 0), i: `sobra ${S.brl(valor - inv, 0)}` }, { r: "Dividendos por ano", v: S.brl(renda, 0), i: "se a média de 3 anos se repetir", c: "var(--verde)" },
            { r: "Yield da cesta", v: inv ? S.num((renda / inv) * 100, 1) + "%" : "—" }], "3m")}
          <div class="tbw" style="margin:0"><table class="tb"><tr><th>Ação</th><th>Preço</th><th>Ações</th><th>Investido</th><th>Peso</th><th>Renda/ano</th></tr>${linhas.map((x) =>
            `<tr><td>${S.lnk(x.t)}</td><td>${S.brl(x.preco)}</td><td><b>${x.acoes}</b></td><td>${S.brl(x.inv, 0)}</td><td>${inv ? S.num((x.inv / inv) * 100, 0) + "%" : "—"}</td><td>${S.brl(x.renda, 0)}</td></tr>`).join("")}</table></div></div>`;
      } else h += S.vazio("Sem ações em promoção para montar a carteira.");
      return h;
    },
  };

  // ---------------------------------------------------------------- Sr. Mercado × valor
  const motivoArmadilha = (l) => {
    const c = String(l["Classificação de Graham"] || "");
    if (c.startsWith("Dados")) return "Dados inconsistentes: não dá para saber se há valor.";
    if (c.startsWith("Especulação")) return "Sem lucro consistente: para Graham é especulação, por mais que tenha caído.";
    if (S.ok(l["Margem de Graham %"]) && l["Margem de Graham %"] > 0)
      return `Barata pelo nº de Graham, mas reprovada nos critérios de qualidade (${l["Critérios defensivos"] || 0} de 7).`;
    return "Mesmo depois da queda, o preço ainda está acima do valor pelos dois livros.";
  };
  S.paginas["sr-mercado"] = {
    render() {
      const U = S.U(), hum = U.humor || {}, L = S.linhas(), FX = S.D.faixas_humor;
      let h = S.sec("🌡️ Humor do Sr. Mercado");
      if (hum.faixa) {
        const pr = hum.premio_rf;
        h += `<div class="cartao"><div class="termo"><div>${S.gauge(hum.valor, FX)}<div style="text-align:center;margin-top:-4px"><b style="font-size:1.5rem">${Math.round(hum.valor)}</b> <span class="mut">de 100</span><br>${S.chip(hum.faixa, hum.cor)}</div></div>
          <div><p style="margin:0 0 8px">${S.esc(hum.leitura)}</p>${S.k([{ r: "Abaixo da MM200", v: S.num(hum.abaixo_mm200, 0) + "%", i: "das ações" }, { r: "Queda mediana", v: S.pct(hum.queda_mediana, 0), i: "da máx. de 52 sem." },
            { r: "Ibovespa", v: S.pct(hum.ibov_da_max, 0), i: "da máx. de 52 sem." }], "3m")}
          <p class="peq mut" style="margin:0">Mais deprimido que em <b>${S.num(hum.percentil, 0)}%</b> dos dias desde ${S.dmy(hum.desde)} · há um mês: ${S.num(hum.um_mes, 0)}.
          Rendimento mediano dos lucros: <b>${S.num(hum.rend_lucros, 1)}%</b>, ${S.ok(pr) ? (pr >= 0 ? `${S.num(pr, 1)} p.p. acima` : `${S.num(-pr, 1)} p.p. abaixo`) : "—"} da renda fixa (${S.num(S.D.meta.rf, 1)}%).</p></div></div></div>`;
        const hh = U.humor_hist || [];
        if (hh.length > 10) {
          const faixas = []; let de = 0;
          FX.forEach(([ate, , cor]) => { faixas.push({ de, ate: Math.min(ate, 100), cor }); de = ate; });
          h += `<div class="cartao"><div class="tit">📈 O humor ao longo do tempo</div><p class="cap" style="margin:2px 0 6px">0 = eufórico, 100 = deprimido. As faixas coloridas são as do termômetro.</p>${S.grafLinhas({ datas: hh.map((x) => x[0]),
            series: [{ nome: "Humor", cor: "var(--roxo)", v: hh.map((x) => x[1]) }], ymin: 0, ymax: 100, faixas, h: 210, fmt: (v) => S.num(v, 0),
            extraTip: (i) => (hh[i][2] ? `· Ibovespa ${S.num(hh[i][2], 0)}` : ""), rotulo: "Humor do Sr. Mercado" })}</div>`;
        }
        const dep = U.depois || [];
        if (dep.length) {
          h += `<div class="cartao"><div class="tit">🔮 O que o Ibovespa fez depois de cada humor</div><p class="cap" style="margin:2px 0 8px">Mediana da variação do Ibovespa 6 e 12 meses depois dos dias em cada faixa, desde ${S.dmy(hum.desde)}. Passado não garante futuro.</p>
            <div class="tbw" style="margin:0"><table class="tb"><tr><th>Faixa</th><th>Dias</th><th>6 meses</th><th>12 meses</th><th>Subiu em 12m</th></tr>${dep.map((x) =>
              `<tr><td>${S.chip(x.faixa, x.cor)}</td><td>${x.dias}</td><td class="${S.cls(x.med6)}">${S.pct(x.med6, 1)}</td><td class="${S.cls(x.med12)}">${S.pct(x.med12, 1)}</td><td>${S.ok(x.alta12) ? S.num(x.alta12, 0) + "%" : "—"}</td></tr>`).join("")}</table></div></div>`;
        }
      } else h += S.vazio("Sem histórico suficiente para medir o humor.");

      const dep = S.D.ordem_deprimidas.filter((t) => S.tks().includes(t));
      h += S.sec("🎭 Sr. Mercado deprimido", dep.length);
      h += S.cap("Caíram forte (20% ou mais da máxima, ou pontuação de queda alta) e têm valor por trás segundo Graham ou Bazin. A nota de oportunidade junta margem de segurança, qualidade, intensidade da queda e valor intacto.");
      h += dep.length ? `<div class="grade g2">${dep.map((t) => {
        const A = S.A(t), l = A.linha, d = A.diag || {}, o = d.origem || {}, v = d.valor || {}, desde = (U.lista_desde || {})[t];
        const tot = (o.mercado || 0) + (o.do_setor || 0) + (o.empresa || 0) || 1;
        return `<div class="cartao ac"><div class="cab">${S.notaHtml(d.nota)}<div><div>${S.lnk(t)} <span class="mut peq">${S.esc(S.grupo(t))}</span></div><div class="nm">${S.esc(A.nome)}</div></div>
          <div class="px"><b>${S.brl(l["Preço (R$)"])}</b><span class="peq neg">${S.pct(l["Da máx. 52s %"], 0)} da máxima</span></div></div><div class="meta">${S.selos(l)}</div>
          ${o.tipo ? `<div class="peq" style="margin:6px 0 3px"><b>Por que caiu:</b> ${S.esc(o.tipo)}</div><div class="bar" style="display:flex;height:10px">${[["mercado", "var(--azul)"], ["do_setor", "var(--ambar)"], ["empresa", "var(--verm)"]].map(([k, c]) =>
            `<span style="position:static;width:${((o[k] || 0) / tot) * 100}%;--c:${c};border-radius:0"></span>`).join("")}</div>
          <div class="leg"><span><i style="background:var(--azul)"></i>mercado ${S.num(o.mercado, 0)}%</span><span><i style="background:var(--ambar)"></i>setor ${S.num(o.do_setor, 0)}%</span><span><i style="background:var(--verm)"></i>empresa ${S.num(o.empresa, 0)}%</span></div>` : ""}
          ${v.estado ? `<div class="peq" style="margin-top:7px"><b>${S.esc(v.estado)}:</b> ${S.esc(v.texto || "")}</div>` : ""}
          ${S.k([{ r: "Comprar até", v: S.brl(d.limite), c: "var(--verde)" }, { r: "Folga", v: S.pct(d.folga, 0), c: S.cv(d.folga) }, { r: "Na lista desde", v: desde ? S.dm(String(desde.data).slice(0, 10)) : "—", i: desde && S.ok(desde.preco) ? "a " + S.brl(desde.preco) : "" }], "3m")}</div>`;
      }).join("")}</div>` : S.vazio("Nenhuma ação combina queda forte com valor agora: o Sr. Mercado não está oferecendo pechinchas.");

      const fila = L.filter((l) => l.Aprovada && !S.deprimida(l)).map((l) => Object.assign(l, { lim: S.limite(l) }))
        .map((l) => Object.assign(l, { falta: S.ok(l.lim) ? (l.lim / l["Preço (R$)"] - 1) * 100 : NaN })).sort((a, b) => (S.ok(b.falta) ? b.falta : -1e9) - (S.ok(a.falta) ? a.falta : -1e9));
      h += S.sec("⏳ Na fila: boas empresas que ainda não caíram", fila.length);
      h += S.cap("Aprovadas por Graham ou Bazin, mas o Sr. Mercado ainda não as pôs em liquidação. Negativo = quanto o preço precisa cair até o limite de compra.");
      h += fila.length ? `<div class="tbw"><table class="tb"><tr><th>Ação</th><th>Preço</th><th>Limite</th><th>Distância</th><th>Da máxima</th><th class="l">Livro</th></tr>${fila.map((l) =>
        `<tr><td>${S.lnk(l.Ticker)}</td><td>${S.brl(l["Preço (R$)"])}</td><td>${S.brl(l.lim)}</td><td class="${S.cls(l.falta)}"><b>${S.pct(l.falta, 0)}</b></td><td>${S.pct(l["Da máx. 52s %"], 0)}</td><td class="l">${S.esc(l.Selo || "")}</td></tr>`).join("")}</table></div>` : S.vazio("Nenhuma.");

      const arm = L.filter((l) => (l["Da máx. 52s %"] <= -20 || l["Pontuação de queda"] >= 50) && !l.Aprovada).sort((a, b) => a["Da máx. 52s %"] - b["Da máx. 52s %"]);
      h += S.sec("🪤 Armadilhas: caíram sem valor por trás", arm.length);
      h += S.cap("Graham (cap. 8): a queda só é oportunidade quando há valor por trás. Estas caíram, mas os livros não as comprariam.");
      h += arm.length ? `<div class="cartao">${arm.slice(0, 15).map((l) => `<div class="ent"><div class="ico" style="--c:var(--verm)">🪤</div><div class="txt"><b>${S.lnk(l.Ticker)} <span class="neg">${S.pct(l["Da máx. 52s %"], 0)}</span> da máxima</b><small>${S.esc(motivoArmadilha(l))}</small></div></div>`).join("")}${arm.length > 15 ? `<p class="peq mut">e mais ${arm.length - 15}.</p>` : ""}</div>` : S.vazio("Nenhuma armadilha à vista.");

      const g = {};
      L.forEach((l) => { const k = S.grupo(l.Ticker); (g[k] = g[k] || []).push(l); });
      const se = Object.entries(g).map(([k, ls]) => ({ k, q: S.mediana(ls.map((l) => l["Da máx. 52s %"])), n: ls.length,
        ab: (ls.filter((l) => l["vs MM200 %"] < 0).length / ls.length) * 100, ap: ls.filter((l) => l.Aprovada).length })).sort((a, b) => a.q - b.q);
      const mq = Math.max(...se.map((x) => Math.abs(x.q) || 0), 1);
      h += S.sec("🗺️ Onde o Sr. Mercado está mais deprimido");
      h += `<div class="cartao">${se.map((x) => `<div class="bl" style="margin:6px 0"><span><b>${S.esc(x.k)}</b><br><span class="peq mut">${x.n} ações · ${S.num(x.ab, 0)}% abaixo da MM200 · ${x.ap} aprovadas</span></span>${S.bar((Math.abs(x.q) / mq) * 100, "var(--verm)")}<span class="v neg">${S.pct(x.q, 0)}</span></div>`).join("")}</div>`;
      return h;
    },
  };
})();
