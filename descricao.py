#!/usr/bin/env python3
"""Organiza a descrição de uma vaga em títulos, parágrafos e tópicos, sem IA.

Cada fonte manda a descrição de um jeito:
- GitHub: Markdown.
- Greenhouse, Remotive e Lever: HTML que o busca.mjs vira texto com quebras ("## Título", "• tópico").
- Gupy e Vagas.com.br: texto sem quebra nenhuma, com os blocos colados ("manutenção.Nossa equipe",
  "atribuiçõesResponsabilidades:Atuar"). Para essas, colado=True separa os blocos antes.
- LinkedIn, Programathor e Vagas.com.br (completa): da_pagina() tira da página da vaga.

estruturar() devolve [(tipo, texto)], com tipo 'titulo', 'paragrafo' ou 'topico'.

Uso: python3 descricao.py --teste
"""
import html
import re
import sys
import unicodedata

MAIUSC, MINUSC = 'A-ZÀ-ÖØ-Þ', 'a-zß-öø-ÿ'
# Títulos fixos das páginas de vaga da Gupy.
TITULOS_GUPY = ['Descrição da vaga', 'Responsabilidades e atribuições', 'Requisitos e qualificações',
                'Informações adicionais', 'Etapas do processo']
# ponytail: nomes com maiúscula no meio depois de 5+ minúsculas, que não são dois blocos colados;
# ampliar se aparecer outro partido ao meio
INTEIROS = {'elasticsearch', 'tensorflow', 'servicenow', 'successfactors', 'mercadolivre', 'mercadopago',
            'coffeescript', 'actionscript', 'virtualbox', 'activecampaign', 'sentinelone'}
# Onde fica a descrição nas páginas das fontes que não a mandam na busca.
# ponytail: muda se o site mudar o HTML; aí o app mostra "Use Abrir vaga"
CONTEUDO = [r'show-more-less-html__markup[^>]*>(.*?)</div>',              # LinkedIn
            r'<div class="line-height-2-4">(.*?)<div class="hidden-xs',   # Programathor
            r'data-testid="JobDescription"[^>]*>(.*?)</div>']             # Vagas.com.br
ROTULO = re.compile(r'^([^:*.]{3,60}):\s')  # "Sustentação de sistemas: Atuar como..." -> rótulo em negrito
MARCADOR = re.compile(r'^(?:[-*•·–▪◦]|\d{1,2}[.)])\s+')
LIMITE = 8000  # caracteres mostrados; o resto fica em "Abrir vaga"


def norm(s):
    """Minúsculas e sem acento."""
    return unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()


def descolar(texto):
    """Separa em linhas os blocos que a Gupy manda colados."""
    texto = re.sub('(' + '|'.join(TITULOS_GUPY) + ')', r'\n\n\1\n', texto)
    texto = re.sub(r'\s+[·•▪]\s+', '\n• ', texto)                                  # "atividades: · Fazer X"
    texto = re.sub(rf'(?<=[{MINUSC}0-9)%][.!?;])(?=[{MAIUSC}])', '\n', texto)      # "manutenção.Nossa"
    texto = re.sub(rf'(?<=[{MINUSC}{MAIUSC}]:)(?=[{MAIUSC}])', '\n', texto)        # "Requisitos:Formação"

    def palavra(m):  # "atribuiçõesPrincipais" -> 2 linhas; "JavaScript", "LinkedIn", "#VemSer" ficam
        p = m[0]
        if p.startswith('#') or p.lower() in INTEIROS:
            return p
        return re.sub(rf'(?<=[{MINUSC}]{{5}})(?=[{MAIUSC}](?:[{MINUSC}]{{2}}|[{MAIUSC}]{{3}}))', '\n', p)
    return re.sub(rf'#?[{MINUSC}{MAIUSC}]+', palavra, texto)


def de_html(h):
    """HTML -> texto com a estrutura: <h*> vira "## ", <li> vira "• ", parágrafo vira linha em branco.
    O mesmo que paragrafos() no busca.mjs. As regex são lineares: [^<>] para no próximo "<" e o script sem
    fechamento vai até o fim (\\Z), então HTML hostil não trava o app (ReDoS)."""
    for padrao, troca in [(r'(?is)<(script|style|svg)\b.*?(?:</\1>|\Z)', ' '),
                          (r'(?i)<p[^<>]*>\s*<(strong|b)>([^<]{1,80})</\1>\s*</p>', r'\n\n## \2\n'),
                          (r'(?i)<h[1-6][^<>]*>', '\n\n## '), (r'(?i)<li[^<>]*>', '\n• '), (r'(?i)<br\s*/?>', '\n'),
                          (r'(?i)</?(p|div|h[1-6]|ul|ol|tr|table|section)\b[^<>]*>', '\n'), (r'<[^<>]+>', '')]:
        h = re.sub(padrao, troca, h)
    linhas = (re.sub(r'[ \t\xa0]+', ' ', l).strip() for l in html.unescape(h).split('\n'))
    texto = '\n'.join(l for l in linhas if l != '##')
    return re.sub(r'\n{3,}', '\n\n', re.sub(r'(?m)^•\n+', '• ', texto)).strip()


def da_pagina(pagina):
    """A descrição de uma página de vaga do LinkedIn ou do Programathor; '' se não achar."""
    m = next((m for p in CONTEUDO if (m := re.search(p, pagina, re.S))), None)
    return de_html(m[1]) if m else ''


def estruturar(texto, colado=False):
    if colado:
        texto = descolar(texto)
    titulos = {norm(t) for t in TITULOS_GUPY}
    blocos, secao = [], False  # secao: já passou um título (na Gupy, linha curta depois dele é tópico)
    for linha in (l.strip() for l in texto.replace('\r', '').split('\n')):
        anterior = blocos[-1] if blocos else (None, '')
        titulo = (re.fullmatch(r'#{1,6}\s+(\S.*?)\s*#*', linha) or re.fullmatch(r'\*\*([^*]+)\*\*:?', linha))
        if not linha or re.fullmatch(r'#+', linha):                     # vazia ou título vazio
            blocos.append((None, ''))
        elif norm(linha).strip('#*: ') in ('descricao', 'descricao da vaga'):
            continue                                                    # o app já tem o título "Descrição"                                   # fim de parágrafo
        elif titulo or norm(linha.rstrip(':')) in titulos or (linha.endswith(':') and len(linha.split()) <= 8):
            blocos.append(('titulo', (titulo[1] if titulo else linha).strip('*: ')))
            secao = True
        elif (anterior[0] in ('paragrafo', 'topico') and re.match(f'[{MINUSC}]', linha)
              and not re.search(r'[.!?:;]$', anterior[1])):
            blocos[-1] = (anterior[0], f'{anterior[1]} {linha}')        # "Estamos em busca de\num(a) Analista"
        elif MARCADOR.match(linha):
            blocos.append(('topico', MARCADOR.sub('', linha)))
        elif colado and secao and (len(linha.split()) <= 30 or ROTULO.match(linha)):
            blocos.append(('topico', linha))
        elif not colado and anterior[0] == 'paragrafo' and not re.search(r'[.!?:]$', anterior[1]):
            blocos[-1] = ('paragrafo', f'{anterior[1]} {linha}')        # quebra de linha no meio da frase
        else:
            blocos.append(('paragrafo', linha))
    blocos = [b for b in blocos if b[0]]
    for i, (tipo, t) in enumerate(blocos[:-1]):  # "O Que Você Vai Fazer" logo antes de tópicos é título
        if tipo == 'paragrafo' and blocos[i + 1][0] == 'topico' and len(t.split()) <= 8 and not re.search(r'[.!?,;]$', t):
            blocos[i] = ('titulo', t.strip('*'))
    blocos = [('topico', ROTULO.sub(r'**\1:** ', t)) if tipo == 'topico' else (tipo, t) for tipo, t in blocos]
    saida, total = [], 0
    for tipo, t in blocos:
        if tipo and total < LIMITE:
            saida.append((tipo, t[:LIMITE - total]))
        total += len(t)
    if total > LIMITE:
        saida.append(('paragrafo', '[…] Descrição cortada. Use "Abrir vaga" para ler tudo.'))
    return saida


def teste():
    gupy = ('A expertise da Actemium abrange todo o ciclo, desde o projeto até a manutenção.Nossa experiência '
            'nos permite desenvolver soluções. Em todos eles, buscamos eficiência.Junte-se a nós! #VemSerActemium '
            '#VenhaTrabalharConoscoResponsabilidades e atribuiçõesResponsabilidades:Atuar no desenvolvimento de '
            'aplicações em JavaScript e TypeScript.Segurança e compliance: Atuar como ponto focal de segurança e '
            'hardening de sistemas, garantindo conformidade com políticas corporativas e proteção de dados '
            'transacionais sensíveis em todas as etapas do ciclo de vida das aplicações financeiras da empresa.Implementar APIs no LinkedIn e WhatsApp.\n\nRequisitos e '
            'qualificaçõesRequisitos desejáveis:Domínio avançado em ASP.NET:Forte experiência com PostgreSQL'
            'Informações adicionaisBolsa auxílioVale transporte')
    assert estruturar(gupy, colado=True) == [
        ('paragrafo', 'A expertise da Actemium abrange todo o ciclo, desde o projeto até a manutenção.'),
        ('paragrafo', 'Nossa experiência nos permite desenvolver soluções. Em todos eles, buscamos eficiência.'),
        ('paragrafo', 'Junte-se a nós! #VemSerActemium #VenhaTrabalharConosco'),
        ('titulo', 'Responsabilidades e atribuições'),
        ('titulo', 'Responsabilidades'),
        ('topico', 'Atuar no desenvolvimento de aplicações em JavaScript e TypeScript.'),
        ('topico', '**Segurança e compliance:** Atuar como ponto focal de segurança e hardening de sistemas, '
                   'garantindo conformidade com políticas corporativas e proteção de dados transacionais sensíveis '
                   'em todas as etapas do ciclo de vida das aplicações financeiras da empresa.'),
        ('topico', 'Implementar APIs no LinkedIn e WhatsApp.'),
        ('titulo', 'Requisitos e qualificações'),
        ('titulo', 'Requisitos desejáveis'),
        ('titulo', 'Domínio avançado em ASP.NET'),
        ('topico', 'Forte experiência com PostgreSQL'),
        ('titulo', 'Informações adicionais'),
        ('topico', 'Bolsa auxílio'),
        ('topico', 'Vale transporte'),
    ], estruturar(gupy, colado=True)
    assert estruturar('Responsabilidades e atribuições\nEstamos em busca de\num(a) Analista para\nintegrar o time.'
                      '\nBuscamos um\nprofissional com Java.', colado=True) == [
        ('titulo', 'Responsabilidades e atribuições'), ('topico', 'Estamos em busca de um(a) Analista para integrar o time.'),
        ('topico', 'Buscamos um profissional com Java.')]
    assert estruturar('Principais atividades: · Desenvolver APIs. · Apoiar o time.', colado=True) == [
        ('titulo', 'Principais atividades'), ('topico', 'Desenvolver APIs.'), ('topico', 'Apoiar o time.')]
    markdown = ('**Atualização:** vaga reaberta.\n\n### Sobre a empresa\n\nSomos uma startup que\nfaz '
                'contabilidade.\nCrescemos rápido.\n\n- Node.js\n- 2 anos de **React**\n\n## Benefícios ##\n1. VR')
    assert estruturar(markdown) == [
        ('paragrafo', '**Atualização:** vaga reaberta.'), ('titulo', 'Sobre a empresa'),
        ('paragrafo', 'Somos uma startup que faz contabilidade.'), ('paragrafo', 'Crescemos rápido.'),
        ('topico', 'Node.js'), ('topico', '2 anos de **React**'), ('titulo', 'Benefícios'), ('topico', 'VR'),
    ], estruturar(markdown)
    assert estruturar('Vendas.\nRua X') == [('paragrafo', 'Vendas.'), ('paragrafo', 'Rua X')]
    assert estruturar('##\n#VemSer junto.') == [('paragrafo', '#VemSer junto.')]  # hashtag não é título
    assert estruturar(de_html('<br><b>Descrição</b>: <p>Vaga em SP.</p><p>Requisitos:</p><p>Excel</p>'), colado=True) == [
        ('paragrafo', 'Vaga em SP.'), ('titulo', 'Requisitos'), ('topico', 'Excel')]
    assert de_html('<p><strong>About us</strong></p><p>We <b>build</b>.<br>Fast &amp; well.</p>'
                   '<ul><li><p>One</p></li><li>Two</li></ul><svg><title>x</title></svg>') == (
        '## About us\n\nWe build.\nFast & well.\n\n• One\n\n• Two')
    linkedin = ('<div class="show-more-less-html__markup relative">Somos a X.<br><br><strong>Requisitos:</strong>'
                '<br><ul><li>Excel</li></ul></div><div>rodapé</div>')
    assert estruturar(da_pagina(linkedin)) == [('paragrafo', 'Somos a X.'), ('titulo', 'Requisitos'),
                                               ('topico', 'Excel')], estruturar(da_pagina(linkedin))
    assert estruturar('Senior Dev na X\n\nO Que Você Vai Fazer\n\n• APIs.\n\nNa X, você cresce.\n• Y') == [
        ('paragrafo', 'Senior Dev na X'), ('titulo', 'O Que Você Vai Fazer'), ('topico', 'APIs.'),
        ('paragrafo', 'Na X, você cresce.'), ('topico', 'Y')]
    assert da_pagina('<html>sem descrição</html>') == ''
    import time
    inicio = time.time()
    for hostil in ('<' * 200_000, '<script ' * 50_000, '<p<li' * 50_000):  # antes: minutos; agora: linear
        de_html(hostil)
        estruturar(hostil, colado=True)
    assert time.time() - inicio < 2, time.time() - inicio
    longo = estruturar(('palavra ' * 199 + 'fim.\n') * 10)   # 10 parágrafos de 1600 caracteres
    assert len(longo) == 7 and 'cortada' in longo[-1][1], len(longo)  # 5 inteiros, 1 cortado e o aviso
    assert len(estruturar('x' * 9000)[0][1]) == LIMITE
    print('ok')


if __name__ == '__main__':
    teste() if sys.argv[1:] == ['--teste'] else sys.exit(__doc__)
