#!/usr/bin/env python3
"""Adapta um currículo em Markdown a uma vaga, sem IA.

1. Reescreve as palavras-chave do CV como a vaga escreve (React.js -> React, APIs REST -> APIs RESTful).
2. Reordena as listas de habilidades e tecnologias e as subseções de Habilidades e Projetos:
   o que a vaga pede vem primeiro, na ordem em que a vaga cita.
3. Lista o que a vaga pede e o CV não tem. Nunca adiciona nada ao CV.

Palavras-chave do CV = itens das listas ("React, Node.js e Git.", "Tecnologias utilizadas: ...")
mais os termos de CONHECIDOS que aparecem no CV. Grafia toda em minúscula na vaga ("react")
conta como presença, mas não é copiada: o CV mantém a própria grafia.

Uso: python3 curriculo.py CV.md VAGA.txt|URL [-o SAIDA.md]
     python3 curriculo.py --teste
"""
import html
import re
import sys
import urllib.request
from collections import Counter

import descricao
from descricao import norm

# Grafias que a chave() não unifica sozinha. Cada string é um grupo de sinônimos.
SINONIMOS = [
    'javascript js', 'typescript ts', 'react reactjs', 'node nodejs',
    'vue vuejs', 'express expressjs', 'tailwind tailwindcss', 'postgresql postgres',
    'mongodb mongo', 'html html5', 'css css3',
    'rest restful apirest apisrest restapi restapis apirestful apisrestful',
    'poo oop orientacaoaobjetos programacaoorientadaaobjetos',
    'ingles english', 'espanhol spanish espanol',
    'cnh carteiradehabilitacao carteirademotorista',
]
GRUPO = {k: set(g.split()) for g in SINONIMOS for k in g.split()}
# ponytail: lista fixa de palavras comuns em inglês; trocar por checagem de contexto se der falso positivo
AMBIGUAS = {'rest', 'express', 'spring', 'swift', 'go', 'lean'}  # em minúscula na vaga não contam
# Procurados na vaga para avisar o que falta no CV: ferramentas, sistemas, certificações e idiomas.
CONHECIDOS = [t.strip() for t in '''
    JavaScript, TypeScript, Python, Java, C#, C++, Rust, PHP, Ruby, Kotlin, Swift, Dart, SQL, NoSQL,
    PostgreSQL, MySQL, MongoDB, Redis, React, Angular, Vue, Next.js, Node.js, Express, NestJS, Django,
    Flask, FastAPI, Spring, .NET, Laravel, Flutter, Docker, Kubernetes, AWS, Azure, GCP, Linux, Git,
    GitHub, CI/CD, Jest, Cypress, GraphQL, Redux, Tailwind, Sass, HTML, CSS, REST, Scrum, Kanban, Figma,
    Excel, Power BI, SAP, ERP, CRM, Salesforce, HubSpot, Totvs, Protheus, AutoCAD, Revit, SolidWorks,
    SketchUp, Photoshop, Illustrator, InDesign, CorelDRAW, Premiere, Canva, Google Ads, Meta Ads,
    Google Analytics, SEO, CNH, NR-10, NR-12, NR-33, NR-35, Libras, Inglês, Espanhol, Primeiros Socorros,
    Empilhadeira, Folha de Pagamento, Departamento Pessoal, eSocial, Contas a Pagar, Contas a Receber,
    Conciliação Bancária, Nota Fiscal, Faturamento, Controle de Estoque, Telemarketing, Lean, Six Sigma,
    ISO 9001, PMP, ITIL
'''.split(',')]
SECAO_HABILIDADES = re.compile(r'habilidad|skill|compet|tecnolog|conhecimento|ferrament')
SECAO_ORDENAVEL = re.compile(SECAO_HABILIDADES.pattern + r'|projet|project|proyect')
ROTULO_LISTA = re.compile(r'tecnolog|stack|ferrament|skill|habilidad')
TOKEN = re.compile(r'\w[\w.+#-]*[\w+#]|\w')
SEPARADOR = re.compile(r'(?:,\s*|\s+(?:e|and)\s+)(?![^(]*\))')  # fora de parênteses
URL = re.compile(r'https?://\S+|www\.\S+|\]\([^)]*\)')            # URLs e alvos de link


def chave(s):
    """'Node.js' -> 'nodejs', 'Front-end' -> 'frontend', 'C++' -> 'c++'."""
    return re.sub(r'[^a-z0-9+#]', '', norm(s))


def variantes(termo):
    k = chave(termo)
    return GRUPO.get(k, {k})


def indice(texto, n_max=4):
    """chave -> [(início, fim, trecho)] de todo trecho de 1 a n_max palavras seguidas."""
    idx, toks = {}, list(TOKEN.finditer(texto))
    for i in range(len(toks)):
        for j in range(i, min(i + n_max, len(toks))):
            if j > i and not re.fullmatch(r'[\s/-]+', texto[toks[j - 1].end():toks[j].start()]):
                break
            ini, fim = toks[i].start(), toks[j].end()
            idx.setdefault(chave(texto[ini:fim]), []).append((ini, fim, texto[ini:fim]))
    return idx


def grafia(achados, original):
    """Grafia da vaga mais parecida com a original: mesmo nº de palavras, depois a mais frequente."""
    formas = Counter(t for _, _, t in achados if not t.islower())
    n = len(original.split())
    return min(formas, key=lambda f: (abs(len(f.split()) - n), -formas[f])) if formas else None


# ponytail: lista = itens curtos (até 5 palavras) que começam com maiúscula, ou qualquer item curto
# numa linha com rótulo da seção de habilidades. Bullets com frases longas não são reordenados
def lista(frase, livre=False):
    """'Rótulo: A, B e C.' -> (rótulo, [A, B, C], conjunção, ponto), ou None se não for lista.
    livre: com rótulo, aceita itens em minúscula ("Atendimento: vendas, pós-venda e negociação").
    Sem rótulo, "Montagem e manutenção de computadores." continua sendo frase."""
    rotulo, corpo, ponto = re.match(r'(\**[^:,*\n]{1,40}:\**\s+)?(.*?)(\.?)$', frase).groups()
    itens = SEPARADOR.split(corpo)
    minuscula_ok = livre and rotulo
    if len(itens) < 2 or any(not i or len(i.split()) > 5 or not (minuscula_ok or i[0].isupper() or i[0] in '.0123456789')
                             for i in itens):
        return None
    conj = re.search(r'\s(e|and)\s(?![^(]*\))', corpo)
    return rotulo or '', itens, conj and conj[1], ponto


def mexer_nas_listas(cv, mexer):
    """Aplica mexer(itens) -> itens em cada lista do CV. Listas sem rótulo só valem nas seções de habilidades."""
    saida, habilidades = [], False
    for linha in cv.split('\n'):
        if linha.startswith('## '):
            habilidades = bool(SECAO_HABILIDADES.search(norm(linha)))
        elif linha.strip() and not linha.startswith('#'):
            marcador = re.match(r'\s*(?:[-*]\s+)?', linha)[0]
            frases = []
            for frase in re.split(r'(?<=\.)\s+', linha[len(marcador):]):
                partes = lista(frase, habilidades)
                if partes and (habilidades or ROTULO_LISTA.search(norm(partes[0]))):
                    rotulo, itens, conj, ponto = partes
                    itens = mexer(itens)
                    corpo = f'{", ".join(itens[:-1])} {conj} {itens[-1]}' if conj else ', '.join(itens)
                    frase = rotulo + corpo + ponto
                frases.append(frase)
            linha = marcador + ' '.join(frases)
        saida.append(linha)
    return '\n'.join(saida)


def sem_parenteses(item):
    return re.sub(r'\s*\(.*?\)', '', item).strip(' *')


def palavras_chave(cv):
    """Palavras-chave do CV, sem repetir sinônimo: itens das listas e termos de CONHECIDOS presentes."""
    itens = []
    mexer_nas_listas(cv, lambda i: itens.extend(i) or i)
    idx = indice(cv)
    vistos, saida = set(), []
    for t in [sem_parenteses(i) for i in itens] + [t for t in CONHECIDOS if any(v in idx for v in variantes(t))]:
        grupo = frozenset(variantes(t))
        if t and grupo not in vistos:
            vistos.add(grupo)
            saida.append(t)
    return saida


def adaptar(cv, vaga):
    """Devolve (cv_adaptado, relatório)."""
    idx_vaga = indice(URL.sub(' ', vaga))
    idx_cv = indice(cv)

    def na_vaga(k):
        return sorted(a for v in GRUPO.get(k, {k}) for a in idx_vaga.get(v, [])
                      if not (a[2].islower() and v in AMBIGUAS))

    def posicao(termo):
        return min((a[0] for a in na_vaga(chave(sem_parenteses(termo)))), default=float('inf'))

    termos = palavras_chave(cv)
    chaves = set().union(*map(variantes, termos))

    # 1. Reescrever: cada ocorrência de palavra-chave no CV ganha a grafia da vaga.
    # Trechos maiores ganham dos menores ("React Router" fica inteiro). URLs e parênteses nunca mudam.
    candidatos = [(m.start(), m.end(), m[0]) for m in re.finditer(URL.pattern + r'|\([^)\n]*\)', cv)]
    candidatos += sorted(((ini, fim, grafia(na_vaga(k), orig) or orig)
                          for k in chaves for ini, fim, orig in idx_cv.get(k, [])),
                         key=lambda c: c[0] - c[1])
    aceitos = []
    for ini, fim, nova in candidatos:
        if all(fim <= a or ini >= b for a, b, _ in aceitos):
            aceitos.append((ini, fim, nova))
    trocadas, novo = {}, cv
    for ini, fim, nova in sorted(aceitos, reverse=True):
        if novo[ini:fim] != nova:
            trocadas[novo[ini:fim]] = nova
            novo = novo[:ini] + nova + novo[fim:]

    # 2. Reordenar: itens das listas pela ordem da vaga; subseções por quantas palavras-chave da vaga têm.
    novo = mexer_nas_listas(novo, lambda itens: sorted(itens, key=posicao))
    achadas = {k for k in chaves if na_vaga(k)}

    def pontos(bloco):  # grupos de sinônimos distintos: "REST" e "APIs REST" contam 1
        return len({frozenset(GRUPO.get(k, {k})) for k in achadas & indice(bloco).keys()})
    secoes = re.split(r'(?m)^(?=## )', novo)
    for i, sec in enumerate(secoes):
        if SECAO_ORDENAVEL.search(norm(sec.split('\n', 1)[0])):
            intro, *subs = re.split(r'(?m)^(?=### )', sec)
            subs.sort(key=pontos, reverse=True)
            secoes[i] = intro + ''.join(s.rstrip('\n') + '\n\n' for s in subs)
    novo = ''.join(secoes).rstrip('\n') + '\n'

    # 3. Relatório.
    encontrados, grupos = [], set()
    for t in sorted(termos, key=posicao):
        g = frozenset(variantes(t))
        if posicao(t) < float('inf') and g not in grupos:
            grupos.add(g)
            encontrados.append(grafia(na_vaga(chave(t)), t) or t)
    faltando = [t for t in CONHECIDOS
                if na_vaga(chave(t)) and not any(v in idx_cv for v in variantes(t))]
    total = len(encontrados) + len(faltando)
    relatorio = '\n'.join([
        f'Aderência: {len(encontrados)} de {total} palavras-chave da vaga ({100 * len(encontrados) // total}%)'
        if total else 'Aderência: nenhuma palavra-chave reconhecida na vaga',
        f'Em comum: {", ".join(encontrados) or "nenhuma"}',
        f'Reescritas como na vaga: {"; ".join(f"{a} -> {b}" for a, b in trocadas.items()) or "nenhuma"}',
        f'A vaga pede e o CV não tem (adicione só se for verdade): {", ".join(faltando) or "nada"}',
    ])
    return novo, relatorio


def baixar(url):
    """Baixa uma página http(s), cortada em 5 MB. Recusa file: e outros esquemas, que o urllib leria do disco."""
    if not re.match(r'https?://', url):
        raise ValueError(f'só endereços http(s): {url[:80]}')
    pedido = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) garimpo-vagas'})
    with urllib.request.urlopen(pedido, timeout=20) as r:
        return r.read(5_000_000).decode('utf-8', 'replace')


def ler_vaga(origem):
    """Texto da vaga a partir de um arquivo ou de uma URL (só a descrição, se a página for conhecida)."""
    if not re.match(r'https?://', origem):
        with open(origem, encoding='utf-8') as f:
            return f.read()
    pagina = baixar(origem)
    if texto := descricao.da_pagina(pagina):
        return texto
    pagina = re.sub(r'(?is)<(script|style|noscript)\b.*?(?:</\1>|\Z)', ' ', pagina)  # lineares, como em descricao.py
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^<>]+>', ' ', pagina))).strip()


def teste():
    cv = ('# Fulano\n\n## Habilidades\n\n### Ferramentas\n\nGit, Docker e Postman.\n\n'
          '### Front-end\n\nTailwind CSS, React.js (React Hooks) e React Router.\n\n'
          '## Projetos\n\nTecnologias utilizadas: MySQL, APIs REST, Node.js.\n\n'
          'Java (IFRS e URI), em nível acadêmico.\n\n**GitHub:** https://github.com/fulano/reactjs\n')
    vaga = 'Dev com Node, ReactJS e APIs RESTful. Diferencial: Tailwind, GitHub e AWS. Get some rest.'
    novo, rel = adaptar(cv, vaga)
    assert 'ReactJS (React Hooks), Tailwind e React Router.' in novo, novo  # reescrito, reordenado, parênteses intactos
    assert 'Tecnologias utilizadas: Node, APIs RESTful, MySQL.' in novo, novo
    assert novo.index('### Front-end') < novo.index('### Ferramentas'), novo
    assert 'https://github.com/fulano/reactjs' in novo, novo         # URL intacta
    assert 'Java (IFRS e URI), em nível acadêmico.' in novo, novo    # prosa intacta
    assert 'não tem (adicione só se for verdade): AWS' in rel, rel
    assert 'Docker' not in rel.split('Em comum:')[1].split('\n')[0], rel
    cv2 = '# Maria\n\n## Habilidades\n\n- Atendimento: vendas, pós-venda e negociação\n- CNH B, Excel avançado\n'
    assert palavras_chave(cv2)[:3] == ['vendas', 'pós-venda', 'negociação'], palavras_chave(cv2)
    novo2, rel2 = adaptar(cv2, 'Vendedora com experiência em negociação e vendas. Inglês intermediário e Totvs.')
    assert 'Atendimento: negociação, vendas e pós-venda' in novo2, novo2
    assert 'não tem (adicione só se for verdade): Totvs, Inglês' in rel2, rel2
    for perigoso in ('file:///etc/passwd', 'ftp://x.com/a', 'data:text/html,oi'):
        try:
            baixar(perigoso)
            raise AssertionError(perigoso)
        except ValueError:
            pass
    print('ok')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--teste']:
        teste()
    elif len(args) == 2 or (len(args) == 4 and args[2] == '-o'):
        with open(args[0], encoding='utf-8') as f:
            novo, relatorio = adaptar(f.read(), ler_vaga(args[1]))
        print(relatorio, file=sys.stderr)
        if len(args) == 4:
            with open(args[3], 'w', encoding='utf-8') as f:
                f.write(novo)
        else:
            print(novo)
    else:
        sys.exit(__doc__)
