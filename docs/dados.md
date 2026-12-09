# Dados e arquivos

## O que o app guarda

Tudo fica na pasta do app. Nenhum desses arquivos vai para o git: o `.gitignore` já os exclui.

| Arquivo | O que é |
|---|---|
| `perfil.json` | O que você procura: profissões, nível, lugar, habilidades e palavras a evitar |
| `ultima-busca.json` | O resultado da última busca, que o app mostra ao abrir |
| `historico.tsv` | Endereço e data de cada vaga já vista, para marcar as novas |
| `vagas.md` | As vagas novas de cada busca, a mais recente no topo |
| `curriculo-pt.md`, `curriculo-en.md`, `curriculo-es.md` | Os currículos salvos pelo tutorial |
| `curriculo-dados.json` | Os campos do tutorial, inclusive o rascunho se você fechou no meio |
| `curriculos/` | As cópias adaptadas a cada vaga |
| `cv.md` | Opcional. Se existir e não houver `curriculo-pt.md`, o app usa como currículo em português |

Para começar do zero, apague o `perfil.json` (o app volta a perguntar o que você procura) e, se quiser que todas
as vagas apareçam como novas, o `historico.tsv`.

## O que sai do seu computador

O app não tem servidor e não manda dados para o projeto. Ele faz requisições direto aos sites de vagas, sem login,
como um navegador faria:

- na busca, os termos das suas profissões, o nível e a sua cidade ou estado vão no endereço das consultas à Gupy,
  à Vagas.com.br e ao LinkedIn;
- ao abrir uma vaga do LinkedIn, do Programathor ou da Vagas.com.br, o app baixa a página daquela vaga.

O seu nome, o seu currículo e as suas habilidades não saem do computador. As habilidades servem só para calcular
a nota, depois que as vagas chegam.

## `perfil.json`

O app cria e edita este arquivo. Para usar o `busca.mjs` sem o app, escreva um assim:

```json
{
  "cargos": [
    {"cargo": "Vendedor", "area": "Vendas e comércio", "termos": ["Vendedor", "consultor de vendas"]},
    {"cargo": "Operador de caixa", "area": "Vendas e comércio", "termos": ["Operador de caixa", "caixa de loja"]}
  ],
  "nivel": "junior",
  "uf": "SP",
  "cidade": "Campinas",
  "raioKm": 25,
  "remoto": false,
  "skills": ["Excel", "CNH"],
  "evitar": ["Telemarketing"]
}
```

| Campo | Valores |
|---|---|
| `cargos` | Lista de profissões. `cargo` é o nome, `area` é a área em `cargos.txt` (vazia para profissão fora da lista) e `termos` são as palavras buscadas, começando pelo nome |
| `nivel` | `qualquer`, `estagio`, `junior`, `pleno` ou `senior` |
| `uf` | Sigla do estado, ou `""` para o Brasil todo |
| `cidade` | Nome do município como no IBGE, ou `""` para o estado todo |
| `raioKm` | `0` (só a cidade), `25`, `50` ou `100` |
| `remoto` | `true` para incluir vagas remotas |
| `skills` | Suas habilidades, que aumentam a nota |
| `evitar` | Palavras que descartam a vaga se estiverem no título. `word:X` exige a palavra inteira |

O nível, o lugar e as habilidades valem para todas as profissões. Se alguma profissão é da área Tecnologia, a busca
inclui as fontes de tecnologia.

## `cargos.txt`

A lista de profissões que o app sugere. Edite à vontade:

```
[Vendas e comércio] presencial
Vendedor | consultor de vendas, vendedor externo, representante comercial
Operador de caixa | caixa, operador de loja
```

- `[Área]` abre um grupo. A palavra `presencial` depois da área faz o app começar com "Incluir vagas remotas"
  desligado para essas profissões.
- Cada linha é `Profissão | termos parecidos, separados por vírgula`.
- Não precisa repetir feminino e plural: "vendedor" já pega "Vendedora" e "Vendedores".
- A primeira profissão de cada área aparece entre as sugestões da tela inicial.

Hoje são 129 profissões em 19 áreas.

## `cidades.tsv` e `estados.tsv`

Os 5.571 municípios da lista do IBGE e os 27 estados, com a latitude e a longitude de cada município, usados para reconhecer o
local das vagas e calcular a distância. Vêm de
[kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros), com dados do IBGE (licença MIT,
veja [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)).

Formato: uma linha por município, separada por tabulação (`UF`, `nome`, `latitude`, `longitude`). Linhas que
começam com `#` são comentários.

## `config.mjs`

Ajustes da busca que valem para qualquer perfil:

| Ajuste | Padrão | O que faz |
|---|---|---|
| `maxIdadeDias` | 60 | Vaga mais velha que isso é descartada |
| `rechecarAposDias` | 30 | Vaga já vista volta a aparecer como nova depois disso |
| `maxTermos` | 8 | Quantos termos, somando as profissões, vão para a Gupy e a Vagas.com.br |
| `linkedinTermos` | 3 | Quantos termos vão para o LinkedIn, que bloqueia quando recebe muitas consultas |
| `niveis` | | O que cada nível exige, descarta e premia no título |
| `foraDoBrasil` | | Países cujas vagas são descartadas |
| `tecnologia` | | Repositórios do GitHub, páginas do Programathor, categoria do Remotive e empresas no Greenhouse e no Lever |
