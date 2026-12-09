# Desenvolvimento

## Como o código foi feito

O Garimpo Vagas foi vibecodado: o código foi escrito pelo Claude Code, assistente de programação da Anthropic, a
partir de pedidos, testes e correções do autor. Cada mudança passou pelos auto-testes e foi conferida rodando o
app. O app não chama nenhuma IA: tudo o que ele faz são regras e listas de palavras.

Algumas escolhas guiaram o código:

- Sem dependências além do Python, do GTK e do Node. Nada de `pip install` ou `npm install`.
- A solução mais simples que funciona. Atalhos deliberados levam um comentário `ponytail:` explicando quando
  revisitar.
- Nomes em português, como o resto do app.
- Nunca contornar bloqueio de site: se um site recusa acesso automatizado, ele fica de fora.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `app.py` | A interface (GTK 4 e libadwaita): lista, detalhe, tela do perfil, tutorial, adaptar currículo |
| `busca.mjs` | A busca: consulta as fontes, filtra, dá a nota, marca as novas. O app roda `node busca.mjs --json` numa thread e lê o JSON |
| `config.mjs` | Ajustes da busca que valem para qualquer perfil |
| `cargos.py` | Lê `cargos.txt`, `estados.tsv` e `cidades.tsv`; sugere profissões enquanto você digita |
| `descricao.py` | Organiza a descrição das vagas em títulos, parágrafos e tópicos e lê a descrição das páginas de vaga |
| `curriculo.py` | O adaptador de currículo |
| `guia.py` | O tutorial: regras, passos, exemplos em três idiomas, montagem do Markdown, revisão, detecção de idioma e tradução dos campos fixos |
| `cargos.txt`, `cidades.tsv`, `estados.tsv` | Dados (veja [dados.md](dados.md)) |
| `instalar.sh`, `instalar.cmd` | Instaladores: Linux e Mac, e Windows. O `.cmd` precisa de quebra de linha CRLF (o `.gitattributes` cuida disso) |
| `app.garimpo.Garimpo.desktop` | Modelo do atalho no menu do Linux (`@PASTA@` é trocado na instalação) |
| `systemd/` | Modelos do serviço e do timer da busca automática |

## Testes

Cada módulo tem um auto-teste com casos reais que roda sem internet e sem mexer nos seus arquivos:

```sh
node busca.mjs --teste
python3 cargos.py --teste
python3 curriculo.py --teste
python3 descricao.py --teste
python3 guia.py --teste
```

Todos imprimem `ok`. Rode os cinco antes de mandar uma mudança.

A interface não tem teste automático no repositório. Ela foi conferida rodando o app e por capturas de tela no
Linux. Para testar o app sem estragar os seus dados, faça uma cópia da pasta: a busca grava `historico.tsv`,
`vagas.md` e `ultima-busca.json` na pasta do app.

Para pegar arquivos abertos sem codificação (que quebram no Windows), rode os testes Python com
`python3 -X warn_default_encoding -W error::EncodingWarning arquivo.py --teste`.

## Como mudar

**Uma profissão ou um termo.** Edite `cargos.txt`. Não precisa mexer em código.

**Uma empresa de tecnologia.** Se a empresa usa Greenhouse ou Lever, acrescente o nome e o identificador dela em
`tecnologia.greenhouse` ou `tecnologia.lever`, no `config.mjs`. O identificador é o pedaço do endereço da página
de vagas (`boards.greenhouse.io/<identificador>`).

**Uma fonte nova.** No `busca.mjs`:

1. Escreva uma função no objeto `fontes` que recebe um argumento (um termo, por exemplo) e devolve uma lista de
   `{ empresa, titulo, url, local, data, descricao, tags }`. `data` é uma data ISO; `descricao` é texto, com
   quebras de linha se possível (a função `paragrafos()` converte HTML).
2. Use `naFila('nome-do-site', pausa_em_ms, url)` para as requisições, assim o site recebe uma de cada vez, com
   pausa, e a fila para se ele responder 429 ou 403.
3. Acrescente as tarefas da fonte na lista `tarefas`.
4. Acrescente casos no bloco `--teste`, se a fonte tiver um formato novo de data ou de local.

Se a fonte manda a descrição colada, como a Gupy, acrescente o nome dela onde o `app.py` chama
`descricao.estruturar(..., colado=...)`. Se a descrição precisa ser lida da página da vaga, acrescente o padrão do
HTML em `CONTEUDO`, no `descricao.py`, e o nome da fonte em `PAGINA`, no `app.py`.

**Uma regra do tutorial.** As dicas e os exemplos estão em `PASSOS`, no `guia.py`. As conferências da revisão
estão em `revisar()`.

## Segurança

Três regras que o código segue e que uma mudança precisa manter:

- toda URL que vem de um site passa por `httpUrl()` no `busca.mjs` (só `http` e `https`) e o `baixar()` do
  `curriculo.py` recusa outros esquemas;
- arquivo com dado pessoal é gravado com `gravar()`, que existe no `app.py` e no `busca.mjs` e deixa o arquivo
  com permissão `600`;
- regex sobre HTML usa `[^<>]` dentro das tags, para que uma tag sem `>` não faça a busca varrer o texto inteiro a
  cada `<` (os auto-testes medem isso com HTML hostil).

## Versões

A versão fica em `VERSAO`, no `app.py`, e aparece em "Sobre". A cada versão, atualize as duas coisas: `VERSAO`
e o [CHANGELOG](../CHANGELOG.md).

## Contribuir

Issues e pull requests são bem-vindos. Ao mandar uma mudança:

- rode os cinco auto-testes;
- não inclua os seus arquivos pessoais (`perfil.json`, currículos, histórico); o `.gitignore` já ajuda;
- descreva o que mudou e como você testou. Se testou no Windows ou no Mac, diga: ainda não houve teste nesses
  sistemas.
