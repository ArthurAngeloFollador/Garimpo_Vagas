#!/usr/bin/env python3
"""Tutorial de currículo baseado no "Mega Fucking Ultra Compilado de dicas/posts de como
fazer/formatar seu CURRÍCULO/CV" do r/brdev (reddit.com/r/brdev/comments/10ok5jz).

Sem IA: as dicas são texto fixo, o currículo sai de um modelo em Markdown, títulos, meses,
formação e idiomas mudam de língua por dicionário, e a revisão é feita por regras do guia.
O texto livre (atribuições, objetivo) a pessoa traduz; a revisão aponta o que ficou para trás.

Uso: python3 guia.py --teste
"""
import re
import sys
from collections import Counter

FONTE = 'https://www.reddit.com/r/brdev/comments/10ok5jz/'
IDIOMAS = {'pt': 'Português', 'en': 'English', 'es': 'Español'}
_COLUNA = {'pt': 0, 'en': 1, 'es': 2}

# Regras gerais do guia: página de abertura do tutorial.
REGRAS = [
    'Uma coluna só. Sistemas de candidatura leem mal currículo dividido em colunas. O app monta em uma coluna.',
    'Sem foto. Dependendo de quem lê, ela gera preconceito.',
    'Uma página é o ideal; duas, no máximo.',
    'Revise o português. Erro de escrita pode custar a vaga.',
]
DICAS_IDIOMA = {
    'pt': 'Escreva no idioma da vaga. Para vaga em inglês ou espanhol, crie outra versão depois.',
    'en': 'Em inglês, nada de foto, idade, estado civil ou CPF. Comece cada tópico com um verbo de ação '
          'no passado: Developed, Led, Improved, Reduced, Managed, Sold, Trained.',
    'es': 'Em espanhol, comece cada tópico com um verbo no passado: Desarrollé, Gestioné, Mejoré, Reduje, '
          'Atendí, Vendí, Capacité.',
}
CABECALHO = [('nome', 'Nome completo'), ('cidade', 'Cidade e estado'), ('telefone', 'Telefone'),
             ('email', 'E-mail'), ('links', 'Links (LinkedIn, GitHub, portfólio)')]
PASSOS = [
    dict(chave='cabecalho', titulo='Cabeçalho', dicas=[
        'Sem rótulos: escreva maria@email.com, e não "E-mail: maria@email.com". Vale para telefone, LinkedIn e GitHub.',
        'Só cidade e estado. Endereço completo não precisa, nem em vaga presencial.',
        'Link curto: linkedin.com/in/maria.',
    ]),
    dict(chave='objetivo', titulo='Objetivo', dicas=[
        'O guia chama o "Sobre mim" de lero-lero: ocupa espaço e o recrutador não lê.',
        'Se usar, uma linha com o cargo que você busca e onde. Pode deixar em branco.',
    ], exemplo={
        'pt': 'Busco vaga de vendedora em Erechim, RS, ou remota.',
        'en': 'Seeking a sales associate role in Erechim, Brazil, or remote.',
        'es': 'Busco empleo como vendedora en Erechim, Brasil, o remoto.',
    }),
    dict(chave='experiencia', titulo='Experiência', dicas=[
        'Primeira linha: Cargo · Empresa · Período. Depois, um tópico por atribuição, começando com "- ". '
        'Deixe uma linha em branco entre um emprego e outro.',
        'Cite as ferramentas e os termos da área nos tópicos. É o que a busca dos recrutadores procura.',
        'Saiba se vender nas atribuições. Não economize.',
        'Experiência que não soma para a vaga (aquele emprego de 10 anos atrás em outra área) pode sair.',
    ], exemplo={
        'pt': 'Vendedora · Loja Exemplo · 2022 – atual\n'
              '- Atendimento de 40 clientes por dia, com vendas 15% acima da meta em 2024\n'
              '- Emissão de nota fiscal e controle de estoque no Totvs\n\n'
              'Operadora de caixa · Mercado Exemplo · 2020 – 2022\n'
              '- Fechamento de caixa diário sem diferença em 2 anos\n'
              '- Treinamento de 3 novos operadores',
        'en': 'Sales Associate · Example Store · 2022 – present\n'
              '- Served 40 customers a day, with sales 15% above target in 2024\n'
              '- Issued invoices and managed inventory in Totvs\n\n'
              'Cashier · Example Market · 2020 – 2022\n'
              '- Closed the register daily with no discrepancies for 2 years\n'
              '- Trained 3 new cashiers',
        'es': 'Vendedora · Tienda Ejemplo · 2022 – actual\n'
              '- Atendí 40 clientes por día, con ventas 15% sobre la meta en 2024\n'
              '- Emití facturas y controlé el inventario en Totvs\n\n'
              'Cajera · Supermercado Ejemplo · 2020 – 2022\n'
              '- Cerré la caja todos los días sin diferencias durante 2 años\n'
              '- Capacité a 3 nuevos cajeros',
    }),
    dict(chave='projetos', titulo='Projetos', dicas=[
        'Opcional. Ajuda quem está começando ou faz algo que dá para mostrar: sistemas, design, conteúdo, um negócio próprio.',
        'Mesmo formato da experiência: nome e link na primeira linha, tópicos com o que você fez e com qual ferramenta.',
    ], exemplo={
        'pt': 'Loja virtual de artesanato · instagram.com/exemplo\n'
              '- Fotos, preços e postagens semanais no Instagram, com 2 mil seguidores\n'
              '- Controle de pedidos e estoque em planilha Excel',
        'en': 'Handmade crafts online store · instagram.com/example\n'
              '- Photos, pricing and weekly posts on Instagram, with 2,000 followers\n'
              '- Tracked orders and inventory in Excel',
        'es': 'Tienda online de artesanías · instagram.com/ejemplo\n'
              '- Fotos, precios y publicaciones semanales en Instagram, con 2 mil seguidores\n'
              '- Control de pedidos e inventario en Excel',
    }),
    dict(chave='formacao', titulo='Formação', dicas=[
        'Uma linha por curso: Curso · Instituição · Ano. Se ainda está cursando, escreva a previsão de término.',
    ], exemplo={
        'pt': 'Bacharelado em Administração · UFRGS · Previsão: 12/2027\nTécnico em Informática · IFRS · 2024',
        'en': "Bachelor's degree in Business Administration · UFRGS · Expected: 12/2027\n"
              'Technical degree in Computer Science · IFRS · 2024',
        'es': 'Licenciatura en Administración · UFRGS · Previsto: 12/2027\nTécnico en Informática · IFRS · 2024',
    }),
    dict(chave='cursos', titulo='Cursos', dicas=[
        'Só o que serve para a vaga que você quer. Curso fora da área só toma espaço.',
        'Curso de Office ou de informática básica não entra: todo mundo já espera isso.',
        'Vários cursos pequenos da mesma escola podem virar uma linha.',
    ], exemplo={
        'pt': 'NR-35 Trabalho em Altura · SENAI · 2024\nAtendimento ao Cliente · SEBRAE · 2023',
        'en': 'NR-35 Work at Height · SENAI · 2024\nCustomer Service · SEBRAE · 2023',
        'es': 'NR-35 Trabajo en Altura · SENAI · 2024\nAtención al Cliente · SEBRAE · 2023',
    }),
    dict(chave='habilidades', titulo='Habilidades', dicas=[
        'Sem barrinhas, estrelas ou porcentagem. Na entrevista vão perguntar, e uma barra quase cheia não se sustenta.',
        'Só o que você sabe explicar.',
        'Agrupe por tipo, uma linha cada: "Sistemas: Totvs, SAP".',
    ], exemplo={
        'pt': 'Sistemas: Totvs, Salesforce, Excel avançado\nAtendimento: vendas consultivas, pós-venda, negociação\n'
              'CNH categoria B',
        'en': 'Systems: Totvs, Salesforce, advanced Excel\nCustomer service: consultative selling, after-sales, '
              "negotiation\nDriver's license (category B)",
        'es': 'Sistemas: Totvs, Salesforce, Excel avanzado\nAtención: ventas consultivas, posventa, negociación\n'
              'Licencia de conducir (categoría B)',
    }),
    dict(chave='idiomas', titulo='Idiomas', dicas=[
        'Básico não entra. Só intermediário para cima.',
        'Uma linha por idioma: "Inglês: avançado".',
    ], exemplo={
        'pt': 'Português: nativo\nInglês: avançado\nEspanhol: intermediário',
        'en': 'Portuguese: native\nEnglish: advanced\nSpanish: intermediate',
        'es': 'Portugués: nativo\nInglés: avanzado\nEspañol: intermedio',
    }),
]
REVISAO = ('O app confere o currículo com as regras do guia. Erro de português ele não pega: releia com calma '
           'ou passe no corretor do LibreOffice.')
LINKEDIN = [
    'Foto boa, com fundo e roupa neutros.',
    'Sobre curto. Textão maior que o currículo ninguém lê.',
    'Use os Destaques para projetos e postagens importantes.',
    'No título, a função e as principais ferramentas: "Assistente administrativa | Excel | Totvs".',
]
TITULOS = {
    'pt': dict(objetivo='Objetivo', experiencia='Experiência', projetos='Projetos', formacao='Formação',
               cursos='Cursos', habilidades='Habilidades', idiomas='Idiomas'),
    'en': dict(objetivo='Summary', experiencia='Experience', projetos='Projects', formacao='Education',
               cursos='Courses', habilidades='Skills', idiomas='Languages'),
    'es': dict(objetivo='Objetivo', experiencia='Experiencia', projetos='Proyectos', formacao='Formación',
               cursos='Cursos', habilidades='Habilidades', idiomas='Idiomas'),
}

# ── Montar ──────────────────────────────────────────────────────────


def _topico(linha):
    return '- ' + linha.strip().lstrip('-•*').strip()


def montar(d, lang='pt'):
    """Campos do tutorial -> currículo em Markdown, uma coluna, títulos no idioma escolhido."""
    contato = [d.get(k, '').strip() for k in ('cidade', 'telefone', 'email')]
    contato += re.split(r'[\s,;]+', d.get('links', '').strip())
    md = [f"# {d.get('nome', '').strip() or 'Seu nome'}", '', ' · '.join(filter(None, contato))]
    for chave, titulo in TITULOS[lang].items():
        texto = d.get(chave, '').strip()
        if not texto:
            continue
        md += ['', f'## {titulo}', '']
        if chave == 'objetivo':
            md.append(' '.join(texto.split()))
        elif chave in ('experiencia', 'projetos'):  # blocos: 1ª linha é o título, o resto vira tópico
            for bloco in re.split(r'\n\s*\n', texto):
                linhas = [linha for linha in bloco.splitlines() if linha.strip()]
                if not linhas[0].lstrip().startswith(('-', '•', '*')):
                    md += [f'### {linhas.pop(0).strip()}', '']
                md += [_topico(linha) for linha in linhas] + ['']
        else:
            md += [_topico(linha) for linha in texto.splitlines() if linha.strip()]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(md)).strip() + '\n'

# ── Idioma ──────────────────────────────────────────────────────────


# Palavras comuns que só existem num dos idiomas ("de" e "para" ficam de fora: pt e es usam;
# "do" e "as" também: existem em inglês).
_PALAVRAS = {
    'pt': set('e ou da dos das em na nas nos pelo pela com não uma um os ao à você seu sua são é também mais '
              'experiência'.split()),
    'en': set('the and of to with in for on you your our we is are be will experience skills'.split()),
    'es': set('y el la los las al lo en con del una un su es son también más experiencia conocimientos'.split()),
}


def idioma(texto, padrao='pt'):
    """'pt', 'en' ou 'es' pelas palavras mais comuns; padrao se não der para saber."""
    conta = Counter(re.findall(r'\w+', texto.lower()))
    pontos = {lang: sum(conta[p] for p in ps) for lang, ps in _PALAVRAS.items()}
    melhor = max(pontos, key=pontos.get)
    return melhor if pontos[melhor] >= 2 and list(pontos.values()).count(pontos[melhor]) == 1 else padrao

# ── Traduzir o que é fixo ───────────────────────────────────────────


_MESES = {'pt': 'jan fev mar abr mai jun jul ago set out nov dez'.split(),
          'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),
          'es': 'ene feb mar abr may jun jul ago sep oct nov dic'.split()}
_MESES_LONGOS = {'pt': 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(),
                 'en': 'January February March April May June July August September October November December'.split(),
                 'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()}
_ATUAL = {'pt': ['atual', 'o momento'], 'en': ['present', 'now'], 'es': ['actual', 'presente']}
_PAIS = {'pt': 'Brasil', 'en': 'Brazil', 'es': 'Brasil'}
_GLOSSARIO = {  # campo -> [(pt, en, es)]
    'formacao': [
        ('Bacharelado em', "Bachelor's degree in", 'Licenciatura en'),
        ('Licenciatura em', 'Teaching degree in', 'Profesorado en'),
        ('Tecnólogo em', 'Associate degree in', 'Tecnicatura en'),
        ('Técnico em', 'Technical degree in', 'Técnico en'),
        ('Pós-graduação em', 'Postgraduate degree in', 'Posgrado en'),
        ('Especialização em', 'Specialization in', 'Especialización en'),
        ('Mestrado em', "Master's degree in", 'Maestría en'),
        ('Doutorado em', 'PhD in', 'Doctorado en'),
        ('MBA em', 'MBA in', 'MBA en'),
        ('Ensino Médio', 'High school', 'Bachillerato'),
        ('Ensino Fundamental', 'Elementary school', 'Educación primaria'),
        ('Previsão', 'Expected', 'Previsto'),
        ('cursando', 'in progress', 'en curso'),
        ('concluído', 'completed', 'finalizado'),
        ('trancado', 'on hold', 'suspendido'),
    ],
    'idiomas': [
        ('Português', 'Portuguese', 'Portugués'), ('Inglês', 'English', 'Inglés'), ('Espanhol', 'Spanish', 'Español'),
        ('Francês', 'French', 'Francés'), ('Alemão', 'German', 'Alemán'), ('Italiano', 'Italian', 'Italiano'),
        ('Mandarim', 'Mandarin', 'Mandarín'), ('Japonês', 'Japanese', 'Japonés'),
        ('Libras', 'Brazilian Sign Language (Libras)', 'Lengua de señas brasileña (Libras)'),
        ('nativo', 'native', 'nativo'), ('fluente', 'fluent', 'fluido'), ('avançado', 'advanced', 'avanzado'),
        ('intermediário', 'intermediate', 'intermedio'), ('básico', 'basic', 'básico'),
    ],
}
_GLOSSARIO['cursos'] = _GLOSSARIO['formacao']


def _trocar(texto, pares):
    """Troca palavras inteiras de uma vez só (sem trocar de novo o que já trocou). Maiúscula inicial é mantida."""
    mapa = {de.lower(): para for de, para in pares if de.lower() != para.lower()}
    if not mapa:
        return texto
    padrao = '|'.join(re.escape(de) for de in sorted(mapa, key=len, reverse=True))

    def troca(m):
        para = mapa[m[0].lower()]
        return para[0].upper() + para[1:] if m[0][0].isupper() else para
    return re.sub(rf'(?<!\w)(?:{padrao})(?!\w)', troca, texto, flags=re.I)


def traduzir_dados(d, de, para):
    """Copia os campos de um idioma para outro trocando só o que tem tradução certa: meses, "atual",
    graus de formação, nomes e níveis de idioma, e o país na cidade. O resto a pessoa traduz."""
    i, j = _COLUNA[de], _COLUNA[para]
    novo = dict(d)
    for campo, texto in d.items():
        if campo in ('nome', 'telefone', 'email', 'links') or not isinstance(texto, str):
            continue
        # "mar/2022", "mar. 2022": abreviação só antes de número ("dez clientes" fica como está).
        abrev = dict(zip(map(str.lower, _MESES[de]), _MESES[para]))
        texto = re.sub(rf'(?<!\w)({"|".join(abrev)})(?=\.?\s*/?\s*\d)', lambda m: abrev[m[0].lower()], texto, flags=re.I)
        texto = _trocar(texto, list(zip(_MESES_LONGOS[de], _MESES_LONGOS[para])))
        texto = re.sub(rf'([–—-]\s*)(?:{"|".join(_ATUAL[de])})(?!\w)', rf'\g<1>{_ATUAL[para][0]}', texto, flags=re.I)
        texto = _trocar(texto, [(linha[i], linha[j]) for linha in _GLOSSARIO.get(campo, [])])
        if campo == 'cidade' and texto and para != 'pt' and not re.search(r'(?i)bra[sz]il', texto):
            texto += f', {_PAIS[para]}'
        novo[campo] = texto
    return novo

# ── Revisar pelas regras do guia ────────────────────────────────────


def _secoes(md):
    """(cabeçalho, {chave da seção: texto}) de um Markdown com títulos ## em qualquer idioma."""
    partes = re.split(r'(?m)^## +(.+)$', md)
    chave_de = {titulo.lower(): chave for titulos in TITULOS.values() for chave, titulo in titulos.items()}
    return partes[0], {chave_de.get(t.strip().lower(), t.strip().lower()): c for t, c in zip(partes[1::2], partes[2::2])}


def revisar(md, lang='pt'):
    """[(ok, mensagem)] para cada regra do guia que dá para conferir no texto."""
    cabecalho, sec = _secoes(md)
    regras = []

    def regra(ok, bom, ruim):
        regras.append((ok, bom if ok else ruim))

    regra(not re.search(r'(?i)(?<!\w)(e-?mail|telefone|tel|celular|fone|whatsapp|linkedin|github|endere[cç]o|phone|'
                        r'address|correo|tel[eé]fono)\s*:', cabecalho),
          'Cabeçalho sem rótulos', 'Tire os rótulos do cabeçalho ("E-mail:", "Telefone:"): o próprio texto já mostra o que é.')
    regra(not re.search(r'(?i)\b(rua|avenida|av\.|travessa|bairro|cep|apto|apartamento)\b|\bn[ºo°]\s*\d', cabecalho),
          'Só cidade e estado no endereço', 'Tire o endereço completo (rua, número, bairro, CEP). Cidade e estado bastam.')
    regra(not re.search(r'(?i)\b(cpf|rg|estado civil|casad[oa]|solteir[oa]|divorciad[oa]|data de nascimento|'
                        r'nascid[oa] em|\d{2} anos de idade)\b', md),
          'Sem dados pessoais à toa', 'Tire CPF, RG, idade e estado civil. Ninguém pede e, como a foto, abrem espaço para preconceito.')
    n = len(sec.get('objetivo', '').split())
    regra(n <= 35, 'Objetivo curto (ou nenhum)', f'O objetivo tem {n} palavras. O guia chama isso de lero-lero: uma linha basta.')
    # Parágrafo: linha que não é tópico com mais de 20 palavras, ou tópico com mais de 35.
    paragrafo = [linha for k in ('experiencia', 'projetos') for linha in sec.get(k, '').splitlines()
                 if len(linha.split()) > (35 if linha.lstrip().startswith('-') else 20) and not linha.startswith('#')]
    regra(not paragrafo, 'Atribuições em tópicos', 'Há parágrafo na experiência ou nos projetos. Quebre em tópicos, um por atribuição.')
    poucos = [b.splitlines()[0].strip() for b in re.split(r'(?m)^### ', sec.get('experiencia', ''))[1:]
              if sum(linha.lstrip().startswith('-') for linha in b.splitlines()) < 2]
    regra(not poucos, 'Experiências bem contadas',
          f'"{poucos[0] if poucos else ""}" tem menos de 2 tópicos. Saiba se vender: conte o que você fazia.')
    regra(not re.search(r'(?i)b[aá]sic', sec.get('idiomas', '')), 'Idiomas a partir do intermediário',
          'Idioma básico não entra. Só intermediário para cima.')
    regra(not re.search(r'(?i)pacote office|microsoft office|inform[aá]tica b[aá]sica|\b(word|powerpoint)\b',
                        sec.get('cursos', '')),
          'Cursos que somam', 'Tire curso de Office ou de informática básica: todo mundo já espera isso.')
    regra(not re.search(r'[★☆●○■□▰▱█]|\b\d{1,3}\s?%|\b\d{1,2}\s?/\s?(?:5|10)\b', sec.get('habilidades', '')),
          'Habilidades sem barrinhas', 'Tire estrelas, barras e porcentagens das habilidades.')
    palavras = len(re.findall(r'\w+', md))
    regra(palavras <= 600, 'Cabe em 1 página',
          f'{palavras} palavras: deve passar de 2 páginas. Corte o que não soma para a vaga.' if palavras > 1100 else
          f'{palavras} palavras: deve passar de 1 página. Uma é o ideal; duas, o limite.')
    if lang != 'pt':
        fora = [linha.strip('-#* ') for linha in md.splitlines()[3:] if len(linha.split()) >= 5
                and idioma(linha, None) not in (lang, None)]
        mais = f' e mais {len(fora) - 1} linha(s)' if len(fora) > 1 else ''
        regra(not fora, f'Tudo em {IDIOMAS[lang]}', f'Ainda parece em outro idioma: "{fora[0][:70] if fora else ""}"{mais}.')
    return regras


def teste():
    d = dict(nome='Maria Souza', cidade='Erechim, RS', telefone='(54) 99999-0000', email='maria@email.com',
             links='linkedin.com/in/maria', objetivo='Busco vaga de vendedora em Erechim.',
             experiencia='Vendedora · Loja · mar/2022 – atual\n- Atendimento de dez clientes por hora, com troca e devolução\n'
                         '- Emissão de nota fiscal\n\nCaixa · Mercado · 2020 – 2022\n- Fechamento de caixa\n- Troco',
             formacao='Bacharelado em Administração · UFRGS · Previsão: 12/2027',
             cursos='Atendimento ao Cliente · SEBRAE · 2023', habilidades='Sistemas: Totvs, Excel',
             idiomas='Português: nativo\nInglês: avançado')
    md = montar(d)
    assert md.startswith('# Maria Souza\n\nErechim, RS · (54) 99999-0000 · maria@email.com · linkedin.com/in/maria\n'), md
    assert '## Experiência\n\n### Vendedora · Loja · mar/2022 – atual\n\n- Atendimento' in md, md
    assert '- Troco\n\n## Formação' in md and '## Projetos' not in md, md
    assert all(ok for ok, _ in revisar(md)), [m for ok, m in revisar(md) if not ok]

    ruim = montar(dict(d, cidade='Rua das Flores, 10, Erechim', email='E-mail: maria@email.com', idiomas='Inglês: básico',
                       cursos='Pacote Office', habilidades='Excel ★★★★☆', objetivo='palavra ' * 50,
                       experiencia='Vendedora · Loja\n' + 'fiz muitas coisas importantes na loja ' * 7))
    erros = ' '.join(m for ok, m in revisar(ruim) if not ok)
    for trecho in ('rótulos', 'endereço completo', 'básico', 'Office', 'estrelas', 'lero-lero', 'parágrafo', 'menos de 2 tópicos'):
        assert trecho in erros, (trecho, erros)

    en = traduzir_dados(d, 'pt', 'en')
    assert en['formacao'] == "Bachelor's degree in Administração · UFRGS · Expected: 12/2027", en['formacao']
    assert en['idiomas'] == 'Portuguese: native\nEnglish: advanced', en['idiomas']
    assert en['experiencia'].startswith('Vendedora · Loja · Mar/2022 – present\n- Atendimento de dez'), en['experiencia']
    assert en['cidade'] == 'Erechim, RS, Brazil' and en['nome'] == 'Maria Souza'
    assert traduzir_dados(en, 'en', 'es')['idiomas'] == 'Portugués: nativo\nInglés: avanzado'
    assert '## Experience' in montar(en, 'en')
    fora = [m for ok, m in revisar(montar(en, 'en'), 'en') if not ok]
    assert any('Atendimento de dez clientes' in m for m in fora), fora

    assert idioma('We are looking for a developer with experience in React and Node.') == 'en'
    assert idioma('Buscamos una persona con experiencia en ventas y atención al cliente.') == 'es'
    assert idioma('Buscamos uma pessoa com experiência em vendas e atendimento ao cliente.') == 'pt'
    assert idioma('React, Node') == 'pt' and idioma('React, Node', None) is None
    print('ok')


if __name__ == '__main__':
    teste() if sys.argv[1:] == ['--teste'] else sys.exit(__doc__)
