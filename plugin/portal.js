() => {
  if (window.__gs && !window.__gs.fim) return 'rodando';
  const pedido = __PEDIDO__;
  const g = window.__gs = {feitos: 0, total: 0, fim: false, erro: '', faltas: [], dados: {empregados: [], folha: [], decimo: [], guias: [], ferias: []}};
  const txt = e => (e ? e.textContent || '' : '').replace(/\s+/g, ' ').trim();
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const pega = async (url, corpo) => {
    const r = await fetch(url, corpo ? {method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: corpo, signal: AbortSignal.timeout(150000)} : {signal: AbortSignal.timeout(150000)});
    if (r.url.includes('login')) throw new Error('SESSAO');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const h = await r.text();
    g.feitos++;
    return {h, d: new DOMParser().parseFromString(h, 'text/html')};
  };
  const tabela = (d, campos) => {
    for (const t of [...d.querySelectorAll('table')].reverse()) {
      const linhas = [...t.rows];
      for (let i = 0; i < linhas.length; i++) {
        const cab = [...linhas[i].cells].map(c => norm(txt(c)));
        const pos = {};
        for (const k in campos) pos[k] = cab.findIndex(c => campos[k].some(n => c.startsWith(n)));
        if (Object.keys(campos).some(k => pos[k] < 0)) continue;
        return linhas.slice(i + 1).filter(l => l.cells.length >= cab.length - 1 && l.cells.length > 2).map(l => {
          const o = {};
          for (const k in pos) o[k] = txt(l.cells[pos[k]]);
          return o;
        });
      }
    }
    return null;
  };
  const parte = async (nome, f) => {
    try { await f(); } catch (e) {
      if (e.message === 'SESSAO') throw e;
      g.faltas.push(nome + ': ' + String(e.message).slice(0, 80));
    }
  };
  (async () => {
    g.total = pedido.anos.length + pedido.meses.length + pedido.anos13.length + 3;
    const contratos = new Set();
    for (const u of ['/portal/Home/Inicial?tipoEmpregador=EMPREGADOR_DOMESTICO', '/portal/Trabalhador/ConsultaDomestico?origem=ADMISSAO']) {
      await parte('empregados', async () => {
        const p = await pega(u);
        for (const m of p.h.matchAll(/idContrato=(\d+)/g)) contratos.add(m[1]);
        const l = tabela(p.d, {matricula: ['matricula'], situacao: ['situacao'], admissao: ['data de admissao']});
        if (l) g.dados.empregados = l;
      });
    }
    g.total += Math.max(0, contratos.size - 1);
    for (const comp of pedido.meses) {
      await parte('folha ' + comp, async () => {
        const p = await pega('/portal/FolhaPagamento/Listagem/ListarPagamentos?competencia=' + comp);
        const l = tabela(p.d, {nome: ['nome'], venc: ['vencimentos'], desc: ['descontos'], liq: ['liquido'], data: ['data']});
        const s = /[Ss]itua\S+ da [Ff]olha\s*:?\s*([A-ZÀ-Ú][a-zà-ú]+)/.exec(txt(p.d.body));
        if (!l && !s) throw new Error('tela diferente da esperada');
        g.dados.folha.push({comp, situacao: s ? s[1] : '', linhas: l || []});
      });
    }
    for (const ano of pedido.anos13) {
      await parte('13o ' + ano, async () => {
        const p = await pega('/portal/FolhaPagamento/Listagem/ListarPagamentos?competencia=' + ano);
        const l = tabela(p.d, {nome: ['nome'], total: ['total'], adiantamento: ['adiantamento'], desc: ['descontos'], liq: ['liquido']});
        if (l) g.dados.decimo.push({ano, linhas: l});
      });
    }
    for (const ano of pedido.anos) {
      await parte('guias ' + ano, async () => {
        const p = await pega('/portal/FolhaPagamento/Listagem/Competencias', 'MostrarFormFiltro=False&AnoFiltrado=' + ano);
        const l = tabela(p.d, {competencia: ['competencia'], vencimento: ['vencimento'], situacao: ['situacao'], declarado: ['declarado'], pago: ['pago']});
        if (!l) throw new Error('tela diferente da esperada');
        g.dados.guias.push({ano, linhas: l.filter(x => x.competencia)});
      });
    }
    if (!contratos.size) g.faltas.push('ferias: contrato não encontrado');
    for (const c of contratos) {
      await parte('ferias', async () => {
        const p = await pega('/portal/Ferias/Filtrar/Index?idContrato=' + c);
        const l = tabela(p.d, {aquisitivo: ['periodo aquisitivo'], direito: ['total de dias'], concedidos: ['dias concedidos'], disponiveis: ['dias disponiveis'], programados: ['periodos ja programados', 'periodos programados']});
        if (!l) throw new Error('tela diferente da esperada');
        g.dados.ferias.push({contrato: c, texto: txt(p.d.body).slice(0, 3000), linhas: l});
      });
    }
    g.fim = true;
  })().catch(e => { g.erro = String(e.message || e); g.fim = true; });
  return 'comecou';
}
