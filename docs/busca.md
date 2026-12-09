# Como a busca funciona

A busca é o `busca.mjs`. Ele lê o `perfil.json`, consulta os sites, junta tudo, descarta o que não serve, dá uma
nota ao que sobrou e marca as vagas que você ainda não viu. Os ajustes que valem para qualquer perfil ficam em
`config.mjs`.

## Termos

Cada profissão do perfil tem uma lista de termos: o nome dela e os termos que você ligou no app. A busca usa até
8 termos no total (`maxTermos`), intercalando as profissões. Com "Desenvolvedor, programador, full stack" e
"Auxiliar administrativo, assistente administrativo", a ordem fica Desenvolvedor, Auxiliar administrativo,
programador, assistente administrativo, full stack. Assim, se o limite cortar alguma coisa, o nome de cada
profissão já entrou.

Todos os termos, mesmo os que ficaram fora do limite, valem no filtro de título.

## Fontes

| Fonte | Quando | Como |
|---|---|---|
| Gupy | sempre | Página de busca do portal da Gupy. Com cidade: o termo na cidade. Com estado: o termo e o termo com o nível ("vendedor júnior") no estado e, se você aceita remoto, em vagas remotas. Sem estado: o Brasil todo |
| Vagas.com.br | sempre | Página de busca, 40 vagas por termo, no Brasil e no seu estado. Uma requisição por segundo |
| LinkedIn | sempre | Busca pública, sem login, das vagas dos últimos 7 dias. Só os 3 primeiros termos (`linkedinTermos`). Duas consultas por termo: presenciais ou híbridas perto da sua cidade (ou no seu estado) e, se você aceita remoto, remotas no Brasil. Uma requisição a cada 5 segundos |
| GitHub | profissão de tecnologia | Issues abertas dos repositórios [frontendbr/vagas](https://github.com/frontendbr/vagas) e [backend-br/vagas](https://github.com/backend-br/vagas) |
| Programathor | profissão de tecnologia | Algumas páginas de vagas (júnior, JavaScript, React, Node.js, TypeScript) |
| Remotive | profissão de tecnologia | Vagas remotas de desenvolvimento do mundo todo, filtradas depois para as que aceitam o Brasil |
| Greenhouse e Lever | profissão de tecnologia | Páginas públicas de vagas de algumas empresas, listadas em `config.mjs` |

Uma profissão é de tecnologia quando a área dela em `cargos.txt` é Tecnologia.

Cada site tem a sua fila, e o app espera entre uma requisição e outra. Se um site responde 429 ("muitas
requisições") ou 403 ("proibido"), o resto da fila dele é pulado naquela busca e as outras fontes continuam.
O app nunca tenta contornar um bloqueio.

A mesma vaga pode vir de várias consultas. O app fica com a primeira e descarta as outras pelo endereço ou pelo
par empresa e título.

## Filtros

Uma vaga precisa passar por três filtros.

### Título

O título (mais as etiquetas, nas fontes que têm) precisa ter todas as palavras de um dos seus termos, em qualquer
ordem. Para isso:

- maiúsculas e acentos não contam;
- "o", "a", "os" e "as" no fim de palavras com mais de 4 letras não contam, então "auxiliar administrativo" pega
  "Auxiliar Administrativa" e "vendedor" pega "Vendedores";
- palavras de até 3 letras precisam aparecer inteiras: "TI" não casa com "TIM";
- palavras de ligação (de, da, do, e, em, para, com, of, and, the…) e de nível (júnior, pleno, sênior, estágio,
  trainee) são ignoradas no termo;
- hífens são ignorados: "front-end" casa com "frontend".

Depois vem o nível, com as listas de `config.mjs`:

| Nível | O título precisa ter | O título não pode ter |
|---|---|---|
| Qualquer | nada | nada |
| Estágio | "estagi…", "intern" ou "internship" | nada |
| Júnior | nada | Sênior, Pleno, Especialista, Coordenador, Gerente, Supervisor, Líder, Head, Diretor, Staff, Principal, Manager, II, III e variações |
| Pleno | nada | Sênior, Júnior, Estágio, Trainee, Aprendiz, Gerente, Diretor, Head |
| Sênior | nada | Júnior, Pleno, Estágio, Trainee, Aprendiz, Auxiliar, Assistente |

As palavras de "Evitar no título" do perfil também descartam a vaga.

### Local

- Vaga num país de fora (lista `foraDoBrasil`) cai, a não ser que cite também Brasil, América Latina ou
  "worldwide".
- Vaga remota (o local ou o título diz remoto, home office, anywhere, worldwide…) passa se você aceita remoto.
  Uma vaga "remota" que cita outro estado no título, como "Vendedor Externo - SALVADOR/BA", cai: costuma ser
  trabalho de campo lá.
- Vaga presencial passa se a cidade dela está dentro da distância escolhida. O app procura cada pedaço do local
  ("Passo Fundo, RS", "São Paulo/SP") na lista de municípios do IBGE e calcula a distância em linha reta. Se há
  cidades com o mesmo nome em estados diferentes, vale a do estado citado ou, sem estado, a mais perto.
- Se você escolheu estado mas não cidade, passa a vaga do estado.
- Se você não escolheu estado, passa qualquer vaga no Brasil.
- Vaga com local que o app não reconhece passa, para não perder vaga por causa de um nome escrito de outro jeito.

### Idade

Vaga publicada há mais de 60 dias (`maxIdadeDias`) cai.

## Nota

A nota vai de 0 a 100 e só conta palavras:

- +10 por habilidade sua que aparece no título, ou +4 se aparece só na descrição, até 40 no total;
- +20 se o título tem uma palavra do nível escolhido (por exemplo "Júnior", "Jr", "Trainee", "Auxiliar" no
  júnior);
- +15 se a vaga é remota e você aceita remoto, ou se está dentro da distância;
- +10 se foi publicada nos últimos 7 dias.

## Vagas novas e histórico

O `historico.tsv` guarda o endereço de cada vaga já vista e a data. Uma vaga é "Nova" se nunca apareceu ou se
apareceu há mais de 30 dias (`rechecarAposDias`). Por isso a busca tira do arquivo as linhas mais velhas que
isso. Apagar o `historico.tsv` faz tudo parecer novo de novo.

No modo normal (`node busca.mjs`), as vagas novas também vão para o topo do `vagas.md`, numa seção com a data e a
hora da busca.

## Descrição das vagas

Cada site manda a descrição de um jeito, e o `descricao.py` organiza tudo em títulos, parágrafos e tópicos:

- GitHub manda Markdown;
- Greenhouse, Remotive e Lever mandam HTML, que o `busca.mjs` converte em texto mantendo títulos e listas;
- Gupy e Vagas.com.br mandam o texto colado ("manutenção.Nossa equipe", "atribuiçõesResponsabilidades:Atuar").
  O app separa os blocos por regras: ponto seguido de maiúscula, dois-pontos seguido de maiúscula, palavra
  minúscula colada numa maiúscula, os títulos fixos da Gupy;
- LinkedIn, Programathor e Vagas.com.br (completa) vêm da página da vaga, quando você clica nela.

Descrições com mais de 8 mil caracteres são cortadas, com um aviso para ler o resto em "Abrir vaga".
