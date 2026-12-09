#!/usr/bin/env node
// Garimpo Vagas: busca vagas de qualquer área, sem IA. O que buscar vem do perfil.json,
// que o app cria (profissões com seus termos, nível, estado, cidade, raio, remoto, habilidades).
// Uso: node busca.mjs           -> busca, salva as novas em vagas.md e avisa no desktop
//      node busca.mjs --todas   -> mostra tudo que passa nos filtros, sem salvar nada
//      node busca.mjs --json    -> salva como o modo normal, mas imprime JSON com todas
//                                  as aprovadas (campo nova) e não avisa no desktop. Usado pelo app.py
//      node busca.mjs --teste   -> auto-teste dos filtros, sem rede
import { chmodSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { join } from 'node:path';
import cfg from './config.mjs';

const PASTA = import.meta.dirname;
const HISTORICO = join(PASTA, 'historico.tsv');
const SAIDA = join(PASTA, 'vagas.md');
const PERFIL = join(PASTA, 'perfil.json');
const TODAS = process.argv.includes('--todas');
const JSON_OUT = process.argv.includes('--json');
const TESTE = process.argv.includes('--teste');
const DIA = 864e5;
const agora = new Date();
const hoje = agora.toISOString().slice(0, 10);

// ── HTTP e texto ────────────────────────────────────────────────────

async function get(url, json = true) {
  const r = await fetch(url, {
    headers: { 'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) garimpo-vagas', Accept: json ? 'application/json' : 'text/html' },
    signal: AbortSignal.timeout(20000),
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  let corpo = '';
  for await (const pedaco of r.body.pipeThrough(new TextDecoderStream())) {
    if ((corpo += pedaco).length > 50e6) throw new Error('resposta grande demais');  // não esgota a memória
  }
  return json ? JSON.parse(corpo) : corpo;
}

// Sites que bloqueiam rajadas: uma requisição por vez, com pausa. Depois do primeiro
// 429 ou 403 o resto da fila é pulado para não piorar o bloqueio.
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));
const filas = {};
function naFila(site, ms, url) {
  const fila = (filas[site] ??= { fim: Promise.resolve(), bloqueado: false });
  const p = fila.fim.then(async () => {
    if (fila.bloqueado) throw new Error('pulado: o site já recusou uma requisição');
    await pausa(ms);
    try {
      return await get(url, false);
    } catch (e) {
      if (/HTTP (429|403)/.test(e.message)) fila.bloqueado = true;
      throw e;
    }
  });
  fila.fim = p.catch(() => {});
  return p;
}

const ENTIDADES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
  if (e[0] !== '#') return ENTIDADES[e.toLowerCase()] ?? m;
  const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : Number(e.slice(1));
  return n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : m;
});
// Decodifica duas vezes: o Greenhouse manda HTML escapado dentro de JSON.
const texto = (html) => decode(decode(html ?? '').replace(/<[^<>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
// Descrição: mantém a estrutura do HTML como texto. <h*> e <p><strong>X</strong></p> viram "## X",
// <li> vira "• ", parágrafo vira linha em branco. O app (descricao.py) mostra isso organizado.
const paragrafos = (html) => decode(decode(html ?? '')
  .replace(/<p[^<>]*>\s*<(strong|b)>([^<]{1,80})<\/\1>\s*<\/p>/gi, '\n\n## $2\n')
  .replace(/<h[1-6][^<>]*>/gi, '\n\n## ')
  .replace(/<li[^<>]*>/gi, '\n• ')
  .replace(/<br\s*\/?>/gi, '\n')
  .replace(/<\/?(p|div|h[1-6]|ul|ol|tr|table|section)\b[^<>]*>/gi, '\n')
  .replace(/<\/?(strong|b|em|i|u|span|a|font)\b[^<>]*>/gi, '')
  .replace(/<[^<>]+>/g, ' '))  // [^<>]: tag sem ">" não faz a regex varrer o resto (ReDoS)
  .replace(/[ \t\u00a0]+/g, ' ')
  .split('\n').map((l) => l.trim()).filter((l) => l !== '##').join('\n')
  .replace(/^•\n+/gm, '• ')                               // <li><p>texto</p></li>
  .replace(/\n{3,}/g, '\n\n').trim();
const norm = (s) => (s ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
// [[a, b, c], [x, y]] -> [a, x, b, y, c]: com limite de termos, toda profissão entra com o nome dela.
const intercalar = (listas) => [...new Set(listas.flatMap((l, i) => l.map((t, j) => [j, i, t]))
  .sort((a, b) => a[0] - b[0] || a[1] - b[1]).map((x) => x[2]))];
const slug = (s) => norm(s).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
// Só http(s): a URL vai para o navegador e para o vagas.md. Um file:, javascript: ou esquema do sistema
// (ms-msdt:, smb:) vindo de um site abriria outra coisa que não a vaga.
const httpUrl = (u) => (URL.canParse(u) && /^https?:$/.test(new URL(u).protocol) ? new URL(u).href : undefined);
const cel = (s) => String(s ?? '').replace(/\|/g, '/').replace(/\s+/g, ' ').trim();  // célula de tabela ou TSV
const md = (s) => cel(s).replace(/[\\[\]<>]/g, '\\$&');  // texto de site no Markdown: não abre link nem HTML
// vagas.md e historico.tsv são dados pessoais: só o dono lê (0600, LGPD art. 46). Cria já fechado e,
// se o arquivo vem de uma versão antiga, fecha antes de escrever. No Windows vale a pasta do usuário.
function gravar(arquivo, texto) {
  if (existsSync(arquivo)) chmodSync(arquivo, 0o600);
  writeFileSync(arquivo, texto, { mode: 0o600 });
}
const enc = encodeURIComponent;

// ── Lugares (IBGE): estados, cidades e distância ────────────────────

const lerTsv = (arquivo) => readFileSync(join(PASTA, arquivo), 'utf8').split(/\r?\n/)  // \r: git no Windows
  .filter((l) => l && !l.startsWith('#')).map((l) => l.split('\t'));
const ESTADOS = new Map(lerTsv('estados.tsv'));   // UF -> nome
const CIDADES = new Map();                         // nome normalizado -> [{ uf, lat, lon }]
for (const [uf, nome, lat, lon] of lerTsv('cidades.tsv')) {
  const k = norm(nome);
  CIDADES.set(k, [...(CIDADES.get(k) ?? []), { uf, lat: +lat, lon: +lon }]);
}

const RAD = Math.PI / 180;
function km(a, b) {  // distância em linha reta (haversine)
  const h = Math.sin((b.lat - a.lat) * RAD / 2) ** 2
    + Math.cos(a.lat * RAD) * Math.cos(b.lat * RAD) * Math.sin((b.lon - a.lon) * RAD / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
}

// ── Termos (mesma semântica do scan.mjs do career-ops) ──────────────

const LETRA = String.raw`[\p{L}\p{N}_]`;
const escapar = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

// Um termo vira uma função texto -> bool. O texto já chega normalizado.
function termo(kw, palavraInteira = false) {
  let k = norm(kw).trim();
  let inteira = palavraInteira || /^[a-z]{2,3}$/.test(k);
  if (k.startsWith('word:')) [k, inteira] = [k.slice(5).trim(), true];
  if (!k) return () => false;
  if (!inteira) return (s) => s.includes(k);
  const re = new RegExp(`(?<!${LETRA})${escapar(k)}(?!${LETRA})`, 'u');
  return (s) => re.test(s);
}
const algum = (kws = [], palavraInteira) => {
  const fs = kws.map((k) => termo(k, palavraInteira));
  return (s) => fs.some((f) => f(s));
};

// Estado citado no local: sigla em maiúscula ("Ipatinga / MG") ou nome ("Rio Grande do Sul").
// Nomes mais longos primeiro: "Mato Grosso do Sul" antes de "Mato Grosso".
const CASA_ESTADO = [...ESTADOS].sort((a, b) => b[1].length - a[1].length)
  .map(([uf, nome]) => [uf, new RegExp(`\\b${uf}\\b`), termo(nome, true)]);
const ufDe = (bruto) => CASA_ESTADO.find(([, sigla, nome]) => sigla.test(bruto) || nome(norm(bruto)))?.[0];
// No título a sigla só vale depois de "/", "-" ou "(" ("Vendedor Externo - SALVADOR/BA"): "MS Excel" não é estado.
const ufNoTitulo = (t) => [...t.matchAll(/[/(–-]\s*([A-Z]{2})(?![\p{L}])/gu)].map((m) => m[1]).find((uf) => ESTADOS.has(uf))
  ?? CASA_ESTADO.find(([, , nome]) => nome(norm(t)))?.[0];

// Cada pedaço do local ("Passo Fundo, RS", "São Paulo/SP") é procurado na lista de cidades.
// Nome repetido em vários estados: fica a do estado citado ou, sem estado, a mais perto.
function cidadeDe(bruto, uf, centro) {
  const achadas = bruto.split(/[,/|()]| - /).flatMap((p) => CIDADES.get(norm(p).trim()) ?? [])
    .filter((c) => !uf || c.uf === uf);
  if (!centro) return achadas[0];
  return achadas.sort((a, b) => km(a, centro) - km(b, centro))[0];
}

// O título casa com um termo do perfil se tem todas as palavras dele, em qualquer ordem.
// "o"/"a" finais não contam ("auxiliar administrativo" pega "Auxiliar Administrativa").
const LIGA = new Set(['de', 'da', 'do', 'das', 'dos', 'e', 'em', 'para', 'com', 'of', 'and', 'the', 'in', 'to']);
const PALAVRA_DE_NIVEL = /^(junior|jr|pleno|pl|senior|sr|estagio|estagiari[oa]|trainee)$/;
function casaTermo(t) {
  const fs = norm(t).replace(/-/g, '').split(/\s+/)
    .filter((w) => w && !LIGA.has(w) && !PALAVRA_DE_NIVEL.test(w))
    .map((w) => (w.length <= 3 ? termo(w, true) : termo(w.length > 4 ? w.replace(/(os|as|o|a)$/, '') : w)));
  return (s) => fs.length > 0 && fs.every((f) => f(s));
}

// Habilidade: palavra inteira; "Node.js" também casa com "Node".
const casaSkill = (k) => algum([...new Set([k, k.replace(/\.?js$/i, '')])].filter((x) => x.length > 1), true);

// ── Filtros e nota a partir do perfil ───────────────────────────────

const REMOTO = algum(['remoto', 'remota', 'remote', 'home office', 'homeoffice', 'anywhere', 'worldwide', 'teletrabalho'], true);
const FORA = algum(cfg.foraDoBrasil, true);
const BRASIL = algum(['brasil', 'brazil', 'latam', 'latin america', 'america latina', 'americas', 'worldwide', 'anywhere'], true);

function criarFiltros(P) {
  const nivel = cfg.niveis[P.nivel] ?? cfg.niveis.qualquer;
  const titulos = (P.termos ?? []).map(casaTermo);
  const exigir = nivel.exigir?.length ? algum(nivel.exigir) : () => true;
  const evitar = algum([...(nivel.evitar ?? []), ...(P.evitar ?? [])]);
  const bonus = algum(nivel.bonus);
  const skills = (P.skills ?? []).map((k) => [k, casaSkill(k)]);
  const centro = P.cidade ? (CIDADES.get(norm(P.cidade)) ?? []).find((c) => c.uf === P.uf) : null;
  const raio = Math.max(P.raioKm ?? 0, 1);  // 0 = só a cidade

  // Marca v.remoto e v.km (distância até a cidade do perfil). Devolve se o local serve.
  function localOk(v) {
    const bruto = v.local ?? '', local = norm(bruto);
    if (FORA(local) && !BRASIL(local)) return false;
    v.remoto = REMOTO(`${local} ${norm(v.titulo)}`);
    // "Remota" com outro estado no título é vaga de campo (vendedor externo etc.) lá.
    if (v.remoto) {
      const outro = ufNoTitulo(v.titulo);
      return P.remoto !== false && !(P.uf && outro && outro !== P.uf);
    }
    const uf = ufDe(bruto), cidade = cidadeDe(bruto, uf, centro);
    if (cidade && centro) v.km = Math.round(km(cidade, centro));
    if (!P.uf) return true;                           // Brasil todo
    if (v.km !== undefined) return v.km <= raio;
    const ufVaga = uf ?? cidade?.uf;
    return !ufVaga || ufVaga === P.uf;                // local sem cidade/estado reconhecível passa
  }

  // Devolve o motivo da rejeição, ou null se a vaga passa.
  function rejeita(v) {
    const titulo = norm(`${v.titulo} ${(v.tags ?? []).join(' ')}`);
    if (!titulos.some((f) => f(titulo.replace(/-/g, ''))) || evitar(titulo) || !exigir(titulo)) return 'título';
    if (!localOk(v)) return 'local';
    if (v.data && agora - Date.parse(v.data) > cfg.maxIdadeDias * DIA) return 'antiga';
    return null;
  }

  // Nota 0-100: habilidades (até 40) + nível 20 + remoto ou perto 15 + recente 10. Só conta palavras.
  function pontua(v) {
    const titulo = norm(v.titulo), d = norm(v.descricao);
    let n = 0;
    v.skills = [];
    for (const [nome, f] of skills) {
      const pts = f(titulo) ? 10 : f(d) ? 4 : 0;
      if (pts) { n += pts; v.skills.push(nome); }
    }
    n = Math.min(n, 40);
    if (bonus(norm(`${v.titulo} ${(v.tags ?? []).join(' ')}`))) n += 20;
    if ((v.remoto && P.remoto !== false) || (v.km !== undefined && v.km <= raio)) n += 15;
    if (v.data && agora - Date.parse(v.data) < 7 * DIA) n += 10;
    v.nota = n;
  }

  return { rejeita, pontua };
}

// Auto-teste dos filtros com um perfil de exemplo: node busca.mjs --teste
if (TESTE) {
  const { equal, deepEqual, ok } = await import('node:assert/strict');
  const P = {
    termos: ['Vendedor', 'auxiliar administrativo', 'analista de TI'], nivel: 'junior', uf: 'RS',
    cidade: 'Erechim', raioKm: 50, remoto: true, evitar: ['Telemarketing'], skills: ['Excel', 'Node.js'],
  };
  const { rejeita, pontua } = criarFiltros(P);
  const caso = (v, p = rejeita) => p({ titulo: 'Vendedor', local: 'Erechim, RS', ...v });
  equal(caso({}), null);
  equal(caso({ titulo: 'Vendedora Interna' }), null);                          // feminino
  equal(caso({ titulo: 'Auxiliar Administrativa' }), null);                    // todas as palavras, sem o/a final
  equal(caso({ titulo: 'Analista de TI Júnior' }), null);
  equal(caso({ titulo: 'Analista Financeiro' }), 'título');
  equal(caso({ titulo: 'Vendedor Sênior' }), 'título');                        // nível
  equal(caso({ titulo: 'Vendedor de Telemarketing' }), 'título');              // evitar
  equal(caso({ local: 'Getúlio Vargas, Rio Grande do Sul, Brasil' }), null);   // ~20 km
  equal(caso({ local: 'Porto Alegre, RS' }), 'local');                         // ~280 km
  equal(caso({ local: 'Bom Jesus, PI' }), 'local');                            // existe Bom Jesus no RS também
  equal(caso({ local: 'Santa Catarina' }), 'local');                           // outro estado
  equal(caso({ local: 'Rio Grande do Sul' }), null);                           // só o estado: não dá para saber
  equal(caso({ local: 'Presencial' }), null);
  equal(caso({ local: 'Remoto' }), null);
  equal(caso({ local: 'Remote, United States' }), 'local');
  equal(caso({ local: 'Remote, LATAM' }), null);
  equal(caso({ titulo: 'Vendedor Externo - SALVADOR/BA', local: 'Remoto' }), 'local');
  equal(caso({ titulo: 'Vendedor Externo - Passo Fundo/RS', local: 'Remoto' }), null);
  equal(caso({ titulo: 'Vendedor MS Excel', local: 'Remoto' }), null);
  equal(caso({ data: '2020-01-01' }), 'antiga');
  const semRemoto = criarFiltros({ ...P, remoto: false }).rejeita;
  equal(caso({ local: 'Remoto' }, semRemoto), 'local');
  const estagio = criarFiltros({ ...P, nivel: 'estagio', termos: ['administrativo'] }).rejeita;
  equal(caso({ titulo: 'Estágio Administrativo' }, estagio), null);
  equal(caso({ titulo: 'Auxiliar Administrativo' }, estagio), 'título');      // exige estágio
  const brasil = criarFiltros({ ...P, uf: '', cidade: '' }).rejeita;
  equal(caso({ local: 'Manaus, AM' }, brasil), null);
  const v = { titulo: 'Vendedor Júnior', local: 'Erechim, RS', descricao: 'Vendas com Excel e API em Node', data: agora.toISOString() };
  rejeita(v); pontua(v);
  deepEqual(v.skills, ['Excel', 'Node.js']);
  equal(v.nota, 8 + 20 + 15 + 10);
  equal(v.km, 0);
  ok(cidadeDe('São Paulo/SP', 'SP'));
  equal(slug('Técnico de Enfermagem'), 'tecnico-de-enfermagem');
  deepEqual(intercalar([['Dev', 'programador', 'full stack'], ['Suporte', 'help desk'], ['Dev']]),
    ['Dev', 'Suporte', 'programador', 'help desk', 'full stack']);
  equal(paragrafos('&lt;p&gt;&lt;strong&gt;About us&lt;/strong&gt;&lt;/p&gt;&lt;p&gt;We <b>build</b>.<br>Fast.</p><ul><li>One</li><li>Two &amp;amp; three</li></ul>'),
    '## About us\n\nWe build.\nFast.\n\n• One\n• Two & three');
  equal(paragrafos('<ul><li><p>Um</p></li><li><p>Dois</p></li></ul>'), '• Um\n\n• Dois');
  const inicio = Date.now();
  paragrafos('<p<li'.repeat(1e5)); texto('&lt;'.repeat(1e5));                  // HTML hostil: linear, não trava
  ok(Date.now() - inicio < 1000);
  equal(httpUrl('https://x.com/vaga 1'), 'https://x.com/vaga%201');
  for (const u of ['javascript:alert(1)', 'file:///etc/passwd', 'ms-msdt:/id', '//x.com', undefined]) equal(httpUrl(u), undefined);
  equal(md('Dev](https://phish.example) <b>|'), 'Dev\\](https://phish.example) \\<b\\>/');
  console.log('ok');
  process.exit(0);
}

// ── Perfil e fontes ─────────────────────────────────────────────────

if (!existsSync(PERFIL)) {
  console.error('Falta o perfil.json. Abra o app (python3 app.py) e diga o que você procura.');
  process.exit(1);
}
const P = JSON.parse(readFileSync(PERFIL, 'utf8'));
P.cargos ??= [];
P.termos = intercalar(P.cargos.map((c) => c.termos ?? [c.cargo]));
const NIVEL = cfg.niveis[P.nivel] ?? cfg.niveis.qualquer;
const ESTADO = ESTADOS.get(P.uf);
const MODO_GUPY = { remote: 'Remoto', hybrid: 'Híbrido', 'on-site': 'Presencial' };

function dataVagas(s) {  // "01/12/2026", "Há 5 dias", "Ontem", "Hoje"
  const d = s.match(/(\d{2})\/(\d{2})\/(\d{4})/);
  if (d) return `${d[3]}-${d[2]}-${d[1]}`;
  const dias = /ontem/i.test(s) ? 1 : /hoje|hora|minuto/i.test(s) ? 0 : Number(s.match(/(\d+) dias?/)?.[1]);
  return Number.isNaN(dias) ? undefined : new Date(agora - dias * DIA).toISOString();
}

// Cada fonte devolve [{ empresa, titulo, url, local, data, descricao, tags }].
const fontes = {
  // ponytail: só a 1ª página (12 vagas por busca); paginar pela API interna se os termos não bastarem
  async gupy(filtro) {
    const html = await get(`https://portal.gupy.io/job-search/${filtro}`, false);
    const json = html.match(/<script id="__NEXT_DATA__"[^>]*>(.*?)<\/script>/s)?.[1];
    if (!json) throw new Error('página mudou: __NEXT_DATA__ não encontrado');
    return JSON.parse(json).props.pageProps.initialJobList.data.map((v) => ({
      empresa: v.careerPageName,
      titulo: v.name,
      url: v.jobUrl,
      local: [v.city, v.state, MODO_GUPY[v.workplaceType]].filter(Boolean).join(', '),
      data: v.publishedDate,
      descricao: paragrafos(v.description),
    }));
  },

  // Vagas.com.br: 40 vagas por página, todas as áreas. Local no formato "Cidade / UF".
  async vagas(caminho) {
    const html = await naFila('vagas', 1000, `https://www.vagas.com.br/${caminho}`);
    return html.split('<li class="vaga ').slice(1).map((b) => {
      const link = b.match(/class="link-detalhes-vaga"[^>]*?title="([^"]*)"[^>]*?href="([^"]+)"/);
      const campo = (re) => texto(b.match(re)?.[1]);
      return {
        empresa: campo(/class="emprVaga">([\s\S]*?)<\/span>/),
        titulo: texto(link?.[1]),
        url: link && `https://www.vagas.com.br${link[2]}`,
        local: campo(/class="vaga-local">\s*<i[^>]*><\/i>([^<]*)/),
        data: dataVagas(campo(/data-publicacao"><i[^>]*><\/i>([^<]*)/)),
        descricao: campo(/class="detalhes">([\s\S]*?)<\/div>/).replace(/^Descrição:\s*/, ''),
        tags: [campo(/class="nivelVaga">([\s\S]*?)<\/span>/)].filter(Boolean),
      };
    }).filter((v) => v.titulo);
  },

  // Busca pública de visitante do LinkedIn (sem login). Os cards não dizem se a vaga é
  // remota, então busca duas vezes: f_WT=2 (remoto, Brasil todo) e f_WT=1,3 perto da cidade.
  async linkedin(t) {
    const lugar = P.cidade ? `${P.cidade}, ${ESTADO}, Brasil` : ESTADO && `${ESTADO}, Brasil`;
    const milhas = [5, 10, 25, 50, 100].find((m) => m * 1.6 >= (P.raioKm ?? 0)) ?? 100;
    const consultas = [
      ...(P.remoto !== false ? [['geoId=106057199&f_WT=2', 'Remoto']] : []),
      [lugar ? `location=${enc(lugar)}${P.cidade ? `&distance=${milhas}` : ''}&f_WT=1%2C3` : 'geoId=106057199&f_WT=1%2C3', 'Presencial/Híbrido'],
    ];
    const vagas = [];
    for (const [onde, modo] of consultas) {
      let html;
      try {
        html = await naFila('linkedin', 5000, `https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=${enc(t)}&${onde}${NIVEL.linkedin ? `&f_E=${NIVEL.linkedin}` : ''}&f_TPR=r604800`);
      } catch (e) {
        if (vagas.length) break;  // fica com o que já veio
        throw e;
      }
      for (const card of html.split('<li>').slice(1)) {
        const campo = (re) => texto(card.match(re)?.[1]);
        vagas.push({
          empresa: campo(/base-search-card__subtitle">([\s\S]*?)<\/h4>/),
          titulo: campo(/base-search-card__title">([\s\S]*?)<\/h3>/),
          url: card.match(/href="(https:\/\/[^"]*\/jobs\/view\/[^"?]+)/)?.[1],
          local: [campo(/job-search-card__location">([\s\S]*?)<\/span>/), modo].filter(Boolean).join(', '),
          data: card.match(/datetime="([^"]+)"/)?.[1],
        });
      }
    }
    return vagas;
  },

  async github(repo) {
    const issues = await get(`https://api.github.com/repos/${repo}/issues?state=open&per_page=100`);
    return issues.filter((i) => !i.pull_request).map((i) => {
      const tags = i.labels.map((l) => l.name);
      const cidade = i.title.match(/^\s*\[([^\]]+)\]/)?.[1];
      return {
        empresa: i.title.match(/\s(?:na|no|@)\s+([^[\]]+)$/i)?.[1].trim() ?? repo,
        titulo: i.title,
        url: i.html_url,
        local: [...new Set([cidade, ...tags.filter((t) => /remot|alocad|presencial|hibrid|híbrid/i.test(t))])].filter(Boolean).join(', '),
        data: i.created_at,
        descricao: i.body ?? '',
        tags,
      };
    });
  },

  async programathor(caminho) {
    const html = await get(`https://programathor.com.br/${caminho}`, false);
    return html.split('<div class="cell-list ').slice(1).map((bloco) => {
      const campo = (icone) => texto(bloco.match(new RegExp(`${icone}'></i>([^<]*)`))?.[1]);
      const nivel = campo('fa-chart-bar');
      return {
        empresa: campo('fa-briefcase'),
        titulo: texto(bloco.match(/<h3[^>]*>([^<]*)/)?.[1]),
        url: 'https://programathor.com.br' + bloco.match(/href="([^"]+)"/)?.[1],
        local: campo('fa-map-marker-alt'),
        descricao: [...bloco.matchAll(/tag-list[^>]*>([^<]*)/g)].map((m) => m[1]).join(', '),
        tags: nivel ? [nivel] : [],
      };
    }).filter((v) => v.titulo);
  },

  async remotive(categoria) {
    const { jobs } = await get(`https://remotive.com/api/remote-jobs?category=${categoria}`);
    return jobs.map((v) => ({
      empresa: v.company_name,
      titulo: v.title,
      url: v.url,
      local: [v.candidate_required_location, 'Remoto'].filter(Boolean).join(', '),  // a Remotive só tem vaga remota
      data: v.publication_date,
      descricao: paragrafos(v.description),
    }));
  },

  async greenhouse([empresa, slugBoard]) {
    const { jobs } = await get(`https://boards-api.greenhouse.io/v1/boards/${slugBoard}/jobs?content=true`);
    return jobs.map((v) => ({
      empresa,
      titulo: v.title,
      url: v.absolute_url,
      local: v.location?.name,
      data: v.first_published ?? v.updated_at,
      descricao: paragrafos(v.content),
    }));
  },

  async lever([empresa, slugBoard]) {
    const jobs = await get(`https://api.lever.co/v0/postings/${slugBoard}?mode=json`);
    return jobs.map((v) => ({
      empresa,
      titulo: v.text,
      url: v.hostedUrl,
      local: [v.categories?.location, v.workplaceType === 'remote' && 'Remoto'].filter(Boolean).join(', '),
      data: v.createdAt && new Date(v.createdAt).toISOString(),
      descricao: paragrafos([v.description, ...(v.lists ?? []).map((l) => `<h3>${l.text}</h3><ul>${l.content}</ul>`),
        v.additional].join('')),
    }));
  },
};

// ── Execução ────────────────────────────────────────────────────────

// Gupy: termo na cidade; termo e termo + nível no estado e em remoto. Vagas.com: termo, no Brasil e no estado.
const termos = (P.termos ?? []).slice(0, cfg.maxTermos);
const buscas = termos.flatMap((t) => (NIVEL.busca ? [t, `${t} ${NIVEL.busca}`] : [t]));
const tarefas = [
  ...(P.cidade ? termos.map((t) => ({ fonte: 'gupy', arg: `term=${enc(t)}&city=${enc(P.cidade)}&state=${enc(ESTADO)}` })) : []),
  ...buscas.flatMap((b) => (ESTADO
    ? [`term=${enc(b)}&state=${enc(ESTADO)}`, ...(P.remoto !== false ? [`term=${enc(b)}&workplaceTypes[]=remote`] : [])]
    : [`term=${enc(b)}`]).map((arg) => ({ fonte: 'gupy', arg }))),
  ...termos.flatMap((t) => [`vagas-de-${slug(t)}`, ...(P.uf ? [`vagas-de-${slug(t)}-em-${P.uf.toLowerCase()}`] : [])])
    .map((arg) => ({ fonte: 'vagas', arg })),
  ...termos.slice(0, cfg.linkedinTermos).map((arg) => ({ fonte: 'linkedin', arg })),
  ...(P.cargos.some((c) => c.area === 'Tecnologia') ? Object.entries(cfg.tecnologia).flatMap(([fonte, args]) =>
    (Array.isArray(args) ? args : Object.entries(args)).map((arg) => ({ fonte, arg }))) : []),
];
const respostas = await Promise.allSettled(tarefas.map((t) => fontes[t.fonte](t.arg)));

const vistas = new Set();
const brutas = [];
const porFonte = {};
const falhas = [];
respostas.forEach((r, i) => {
  const { fonte, arg } = tarefas[i];
  const nome = `${fonte}: ${decodeURIComponent(Array.isArray(arg) ? arg[1] : arg)}`;
  if (r.status === 'rejected') return falhas.push(`${nome} falhou: ${r.reason?.message ?? r.reason}`);
  porFonte[fonte] = (porFonte[fonte] ?? 0) + r.value.length;
  for (const v of r.value) {
    v.url = httpUrl(v.url);
    const chave = norm(`${v.empresa}|${v.titulo}`);
    if (!v.url || vistas.has(v.url) || vistas.has(chave)) continue;
    vistas.add(v.url).add(chave);
    brutas.push({ ...v, fonte });
  }
});

const { rejeita, pontua } = criarFiltros(P);
const motivos = {};
const aprovadas = brutas.filter((v) => {
  const m = rejeita(v);
  if (m) motivos[m] = (motivos[m] ?? 0) + 1;
  return !m;
});
aprovadas.forEach(pontua);

// Histórico (url, data, ...): só as vistas nos últimos rechecarAposDias. As mais velhas já contam como novas,
// então a linha não serve para nada e sai do arquivo na próxima gravação (LGPD: guardar só o necessário).
const recentes = (existsSync(HISTORICO) ? readFileSync(HISTORICO, 'utf8').split(/\r?\n/) : [])
  .filter((l) => (agora - Date.parse(l.split('\t')[1])) / DIA <= cfg.rechecarAposDias);
const vistasAntes = new Set(recentes.map((l) => l.split('\t')[0]));
aprovadas.forEach((v) => { v.nova = !vistasAntes.has(v.url); });
aprovadas.sort((a, b) => b.nota - a.nota);
const resultado = TODAS ? aprovadas : aprovadas.filter((v) => v.nova);

if (JSON_OUT) {
  console.log(JSON.stringify({ coletadas: porFonte, unicas: brutas.length, rejeitadas: motivos, falhas, vagas: aprovadas }));
} else {
  falhas.forEach((f) => console.error(`⚠ ${f}`));
  console.log(`Coletadas: ${Object.entries(porFonte).map(([f, n]) => `${f} ${n}`).join(', ')} (${brutas.length} únicas)`);
  console.log(`Rejeitadas: ${Object.entries(motivos).map(([m, n]) => `${m} ${n}`).join(', ') || 'nenhuma'}`);
  console.log(`Aprovadas: ${aprovadas.length}. ${TODAS ? 'Mostrando todas' : `Novas: ${resultado.length}`}.\n`);
  for (const v of resultado) {
    const onde = [v.local || '?', v.km !== undefined && `${v.km} km`].filter(Boolean).join(' · ');
    console.log(`${String(v.nota).padStart(3)}  ${v.titulo} · ${v.empresa} · ${onde}\n     ${v.url}`);
  }
}

if (!TODAS) {
  gravar(HISTORICO, [...recentes, ...resultado.map((v) => [v.url, hoje, v.nota, v.fonte, cel(v.empresa), cel(v.titulo)].join('\t'))]
    .map((l) => `${l}\n`).join(''));
}
if (!TODAS && resultado.length) {
  const secao = [
    `## ${hoje} ${agora.toTimeString().slice(0, 5)} — ${resultado.length} vagas novas (${md(P.cargos.map((c) => c.cargo).join(', '))})`,
    '',
    '| Nota | Vaga | Empresa | Local | Fonte | Habilidades |',
    '|---:|---|---|---|---|---|',
    ...resultado.map((v) => `| ${v.nota} | [${md(v.titulo)}](${v.url}) | ${md(v.empresa)} | ${md(v.local)} | ${v.fonte} | ${v.skills.join(', ')} |`),
    '', '',
  ].join('\n');
  const anterior = existsSync(SAIDA) ? readFileSync(SAIDA, 'utf8').replace(/^# .*\n\n/, '') : '';
  gravar(SAIDA, `# Vagas encontradas\n\n${secao}${anterior}`);
  if (!JSON_OUT) execFile('notify-send', ['-a', 'Garimpo Vagas', '-i', join(PASTA, 'garimpo.svg'), 'Garimpo Vagas', `${resultado.length} vagas novas. Melhor: ${resultado[0].titulo} (${resultado[0].nota})`], () => {});
}
