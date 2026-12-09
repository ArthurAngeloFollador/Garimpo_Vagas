<p align="center"><img src="garimpo.svg" width="96" alt="Ícone do Garimpo Vagas"></p>

# Garimpo Vagas

App de desktop que procura vagas de emprego de qualquer área nos sites brasileiros, separa as que combinam com
você e ajuda a montar e adaptar o currículo. Tudo roda no seu computador, sem conta, sem servidor e sem IA.

![Lista de vagas com a nota de cada uma e a descrição organizada](docs/img/lista.png)

## Um projeto vibecodado

O código foi escrito pelo [Claude Code](https://claude.com/claude-code), o assistente de programação da
Anthropic, em conversas comigo: eu dizia o que queria, testava, apontava o que estava errado e pedia de novo. O app em si não usa IA nenhuma. A busca, os filtros, a nota, o adaptador e o tutorial de currículo são
listas de palavras e regras que rodam no seu computador.

Também foi testado. Cada módulo tem um auto-teste que roda sem internet (`--teste`), e cada mudança passou por
eles. As buscas foram feitas de verdade nos sites, com perfis de áreas diferentes (desenvolvedor, vendedor,
auxiliar administrativo), e as telas foram conferidas uma a uma por capturas. O teste foi no Linux. No Windows
e no Mac o código foi preparado (veja [Instalação](docs/instalacao.md)), mas ainda não rodou numa máquina real.

O projeto vai continuar recebendo atualizações. As mudanças de cada versão ficam no [CHANGELOG](CHANGELOG.md).
Se achar um erro ou tiver uma ideia, abra uma issue.

## O que ele faz

- Você escolhe uma ou mais profissões entre 129 sugestões (ou digita outra), o nível, o estado, a cidade e a
  distância. O app sugere termos parecidos para cada profissão, como "programador" e "full stack" para
  Desenvolvedor, e aceita erro de digitação ("vendedro" sugere Vendedor).
- Busca na Gupy, na Vagas.com.br e no LinkedIn. Se uma das profissões for de tecnologia, busca também nos
  repositórios de vagas do GitHub (frontendbr e backend-br), no Programathor, no Remotive e nas páginas de vagas
  de algumas empresas.
- Fica só com as vagas cujo título tem os termos escolhidos, no nível certo e dentro da distância. A distância
  é calculada com as coordenadas dos municípios do IBGE.
- Dá uma nota de 0 a 100 a cada vaga, conforme as suas habilidades, o nível, a distância e a data, e marca as
  que você ainda não viu.
- Mostra a descrição organizada em títulos, parágrafos e tópicos, mesmo quando o site manda tudo colado.
- Adapta o seu currículo em Markdown a cada vaga: usa as palavras que a vaga usa, põe primeiro o que ela pede e
  lista o que ela pede e você não tem. Nunca acrescenta nada que não estava no seu currículo.
- Ensina a montar um currículo do zero, passo a passo, com as regras do guia de currículo do r/brdev, em
  português, inglês ou espanhol.

<p>
  <img src="docs/img/perfil.png" width="49%" alt="Tela de escolha das profissões, do nível e da cidade">
  <img src="docs/img/curriculo.png" width="49%" alt="Tutorial de currículo no passo de experiência">
</p>

## Instalação

Baixe o projeto pelo botão **Code › Download ZIP** e extraia, ou use `git clone`. Depois, dentro da pasta:

| Sistema | Como instalar |
|---|---|
| Linux: Arch, Manjaro, CachyOS, Fedora, Debian 13, Ubuntu 25.04 ou mais novo | `sh instalar.sh` no terminal |
| Mac, com o [Homebrew](https://brew.sh) | `sh instalar.sh` no Terminal |
| Windows 10 ou 11 | dois cliques em `instalar.cmd` |

O instalador baixa o que falta (GTK 4, libadwaita, Python e Node.js), roda os auto-testes e põe o Garimpo Vagas
no menu de aplicativos. No Linux ele pede a senha do `sudo`. O Ubuntu 24.04 e o Debian 12 têm libadwaita e Node
antigos demais, e o instalador avisa.

O instalador do Linux foi testado no Arch, no Fedora, no Debian 13 e no Ubuntu 26.04. O do Mac e o do Windows
ainda não foram testados nesses sistemas. A instalação manual e a busca em horários fixos estão em [docs/instalacao.md](docs/instalacao.md).

## Como usar

1. Na primeira vez, o app pergunta o que você procura: profissões, nível e lugar. Depois dá para mudar pelo
   lápis no cabeçalho.
2. Clique em **Buscar** (Ctrl+R). Leva de 20 segundos a 1 minuto.
3. Clique numa vaga para ver a descrição, as suas habilidades que ela cita e a nota.
4. **Adaptar currículo** gera uma cópia do seu currículo ajustada à vaga, na pasta `curriculos/`.
5. No menu, **Criar currículo** abre o tutorial.

O passo a passo completo está em [docs/uso.md](docs/uso.md).

## Privacidade

O app não tem servidor. As buscas vão direto do seu computador para os sites de vagas, como faria um navegador,
sem login. O que você digita e o que o app gera (perfil, histórico de vagas vistas, currículos) fica na pasta do
app e, no Linux e no Mac, só o seu usuário consegue ler. O histórico guarda só os últimos 30 dias. O `.gitignore`
já deixa esses arquivos fora do git, então eles não vão para o GitHub por engano.

Em [docs/dados.md](docs/dados.md) estão a lista completa do que fica guardado, o que sai do computador, os termos
de uso dos sites, como o app segue a LGPD e o comando para apagar tudo.

## Documentação

- [Instalação](docs/instalacao.md): Linux, Windows, Mac, atalho no menu e busca automática.
- [Uso](docs/uso.md): cada tela do app.
- [Como a busca funciona](docs/busca.md): fontes, filtros, nota e limites.
- [Currículo](docs/curriculo.md): o adaptador e o tutorial.
- [Dados e arquivos](docs/dados.md): o que o app guarda, `perfil.json` e `cargos.txt`.
- [Desenvolvimento](docs/desenvolvimento.md): organização do código, testes e como contribuir.
- [Problemas comuns](docs/problemas.md).

## Limitações conhecidas

- O Indeed ficou de fora porque bloqueia acesso automatizado.
- O LinkedIn às vezes responde "muitas requisições" (erro 429). Quando isso acontece, o app pula o LinkedIn
  naquela busca e segue com as outras fontes. Os termos de uso do LinkedIn proíbem coleta automatizada; para não
  consultar o LinkedIn, ponha `linkedinTermos: 0` no `config.mjs`.
- Algumas vagas que o LinkedIn marca como remotas são presenciais. Em áreas como vendas e saúde, o app já começa
  com "Incluir vagas remotas" desligado por causa disso.
- A descrição das vagas do LinkedIn, do Programathor e da Vagas.com.br é lida da página da vaga. Se um desses
  sites mudar o HTML, a descrição dele deixa de aparecer até o app ser atualizado.
- O tutorial não corrige erros de português e não traduz o texto livre do currículo. Ele traduz só o que tem
  tradução fixa, como títulos, meses e níveis de idioma.

## Créditos

- Dicas de currículo: guia do r/brdev,
  [Mega Fucking Ultra Compilado de dicas/posts de como fazer/formatar seu CURRÍCULO/CV](https://www.reddit.com/r/brdev/comments/10ok5jz/).
- Municípios e coordenadas: [kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros),
  com dados do IBGE (MIT).
- As regras de termos da busca seguem as do [career-ops](https://github.com/career-ops-hq/career-ops).

Detalhes e licenças em [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licença

[MIT](LICENSE).
