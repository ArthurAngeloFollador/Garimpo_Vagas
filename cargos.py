"""Cargos (cargos.txt), estados (estados.tsv) e cidades (cidades.tsv) para o perfil de busca.

Uso: python3 cargos.py --teste
"""
import difflib
import sys
from collections import namedtuple
from pathlib import Path

from curriculo import norm

PASTA = Path(__file__).resolve().parent
Cargo = namedtuple('Cargo', 'nome area termos remoto')  # remoto: a área costuma ter vaga remota


def _linhas(arquivo):
    texto = (PASTA / arquivo).read_text(encoding='utf-8')
    return [linha for linha in texto.splitlines() if linha.strip() and not linha.startswith('#')]


def _ler_cargos():
    area, remoto, cargos = '', True, []
    for linha in _linhas('cargos.txt'):
        if linha.startswith('['):
            area, _, marca = linha[1:].partition(']')
            remoto = marca.strip() != 'presencial'
            continue
        nome, _, termos = linha.partition('|')
        cargos.append(Cargo(nome.strip(), area, [t.strip() for t in termos.split(',') if t.strip()], remoto))
    return cargos


CARGOS = _ler_cargos()
POPULARES = [c for i, c in enumerate(CARGOS) if i == 0 or CARGOS[i - 1].area != c.area]  # o 1º de cada área
ESTADOS = [tuple(linha.split('\t')) for linha in _linhas('estados.tsv')]  # [(UF, nome)]
_CIDADES = {}
for _linha in _linhas('cidades.tsv'):
    _uf, _nome, *_ = _linha.split('\t')
    _CIDADES.setdefault(_uf, []).append(_nome)


def cidades(uf):
    return _CIDADES.get(uf, [])


def achar(texto):
    """O cargo da lista com esse nome (ou com esse termo), ou None."""
    t = norm(texto).strip()
    return (next((c for c in CARGOS if norm(c.nome) == t), None)
            or next((c for c in CARGOS if t in map(norm, c.termos)), None))


def sugerir(texto, n=12):
    """Cargos para o que a pessoa está digitando: começo do nome, começo de palavra, trecho
    e, se faltar, nomes parecidos (erro de digitação: "vendedro" -> Vendedor)."""
    t = norm(texto).strip()
    if not t:
        return POPULARES
    achados = []
    for i, c in enumerate(CARGOS):
        nomes = [norm(c.nome)] + [norm(x) for x in c.termos]
        if nomes[0].startswith(t):
            achados.append((0, i))
        elif any(f' {t}' in f' {x}' for x in nomes):
            achados.append((1, i))
        elif any(t in x for x in nomes):
            achados.append((2, i))
    saida = [CARGOS[i] for _, i in sorted(achados)]
    if len(saida) < n:
        por_nome = {norm(c.nome): c for c in CARGOS}
        saida += [por_nome[m] for m in difflib.get_close_matches(t, por_nome, n, 0.75) if por_nome[m] not in saida]
    return saida[:n]


def teste():
    assert len(ESTADOS) == 27 and ('RS', 'Rio Grande do Sul') in ESTADOS
    assert 'Erechim' in cidades('RS') and len(cidades('MG')) > 800
    assert sugerir('vend')[0].nome == 'Vendedor', sugerir('vend')
    assert 'Promotor de vendas' in [c.nome for c in sugerir('vend')]
    assert sugerir('vendedro')[0].nome == 'Vendedor'              # erro de digitação
    assert sugerir('enfermagem')[0].nome == 'Técnico de enfermagem'  # começo de palavra
    assert achar('programador').nome == 'Desenvolvedor' and achar('Motorista').area == 'Logística e transporte'
    assert achar('astronauta') is None
    assert achar('Vendedor').area == 'Vendas e comércio' and not achar('Vendedor').remoto and achar('Redator').remoto
    assert POPULARES[0].nome == 'Desenvolvedor' and len(POPULARES) == len({c.area for c in CARGOS})
    print('ok')


if __name__ == '__main__':
    teste() if sys.argv[1:] == ['--teste'] else sys.exit(__doc__)
