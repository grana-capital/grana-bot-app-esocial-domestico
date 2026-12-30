() => {
  if (window.__gs && !window.__gs.finished) return 'running';
  const request = __REQUEST__;
  const g = window.__gs = {done: 0, total: 0, finished: false, error: '', missing: [], data: {employees: [], payroll: [], thirteenth: [], bills: [], vacation: []}};
  const txt = e => (e ? e.textContent || '' : '').replace(/\s+/g, ' ').trim();
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const load = async (url, body) => {
    const r = await fetch(url, body ? {method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: body, signal: AbortSignal.timeout(150000)} : {signal: AbortSignal.timeout(150000)});
    if (r.url.includes('login')) throw new Error('SESSION');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const h = await r.text();
    g.done++;
    return {h, d: new DOMParser().parseFromString(h, 'text/html')};
  };
  const table = (d, fields) => {
    for (const t of [...d.querySelectorAll('table')].reverse()) {
      const rows = [...t.rows];
      for (let i = 0; i < rows.length; i++) {
        const head = [...rows[i].cells].map(c => norm(txt(c)));
        const pos = {};
        for (const k in fields) pos[k] = head.findIndex(c => fields[k].some(n => c.startsWith(n)));
        if (Object.keys(fields).some(k => pos[k] < 0)) continue;
        return rows.slice(i + 1).filter(l => l.cells.length >= head.length - 1 && l.cells.length > 2).map(l => {
          const o = {};
          for (const k in pos) o[k] = txt(l.cells[pos[k]]);
          return o;
        });
      }
    }
    return null;
  };
  const part = async (name, f) => {
    try { await f(); } catch (e) {
      if (e.message === 'SESSION') throw e;
      g.missing.push(name + ': ' + String(e.message).slice(0, 80));
    }
  };
  (async () => {
    g.total = request.years.length + request.months.length + request.years13.length + 3;
    const contracts = new Set();
    for (const u of ['/portal/Home/Inicial?tipoEmpregador=EMPREGADOR_DOMESTICO', '/portal/Trabalhador/ConsultaDomestico?origem=ADMISSAO']) {
      await part('empregados', async () => {
        const p = await load(u);
        for (const m of p.h.matchAll(/idContrato=(\d+)/g)) contracts.add(m[1]);
        const l = table(p.d, {registration: ['matricula'], status: ['situacao'], hired: ['data de admissao']});
        if (l) g.data.employees = l;
      });
    }
    g.total += Math.max(0, contracts.size - 1);
    for (const period of request.months) {
      await part('folha ' + period, async () => {
        const p = await load('/portal/FolhaPagamento/Listagem/ListarPagamentos?competencia=' + period);
        const l = table(p.d, {name: ['nome'], gross: ['vencimentos'], deductions: ['descontos'], net: ['liquido'], date: ['data']});
        const s = /[Ss]itua\S+ da [Ff]olha\s*:?\s*([A-ZÀ-Ú][a-zà-ú]+)/.exec(txt(p.d.body));
        if (!l && !s) throw new Error('tela diferente da esperada');
        g.data.payroll.push({period, status: s ? s[1] : '', rows: l || []});
      });
    }
    for (const year of request.years13) {
      await part('13o ' + year, async () => {
        const p = await load('/portal/FolhaPagamento/Listagem/ListarPagamentos?competencia=' + year);
        const l = table(p.d, {name: ['nome'], total: ['total'], advance: ['adiantamento'], deductions: ['descontos'], net: ['liquido']});
        if (l) g.data.thirteenth.push({year, rows: l});
      });
    }
    for (const year of request.years) {
      await part('guias ' + year, async () => {
        const p = await load('/portal/FolhaPagamento/Listagem/Competencias', 'MostrarFormFiltro=False&AnoFiltrado=' + year);
        const l = table(p.d, {period: ['competencia'], due: ['vencimento'], status: ['situacao'], declared: ['declarado'], paid: ['pago']});
        if (!l) throw new Error('tela diferente da esperada');
        g.data.bills.push({year, rows: l.filter(x => x.period)});
      });
    }
    if (!contracts.size) g.missing.push('ferias: contrato não encontrado');
    for (const c of contracts) {
      await part('ferias', async () => {
        const p = await load('/portal/Ferias/Filtrar/Index?idContrato=' + c);
        const l = table(p.d, {accrual: ['periodo aquisitivo'], entitled: ['total de dias'], taken: ['dias concedidos'], available: ['dias disponiveis'], scheduled: ['periodos ja programados', 'periodos programados']});
        if (!l) throw new Error('tela diferente da esperada');
        g.data.vacation.push({contract: c, text: txt(p.d.body).slice(0, 3000), rows: l});
      });
    }
    g.finished = true;
  })().catch(e => { g.error = String(e.message || e); g.finished = true; });
  return 'started';
}
