# Currículo

O app trabalha com currículo em Markdown, um arquivo de texto simples. PDF e Word não entram: se o seu currículo
está num desses, crie a versão em Markdown pelo tutorial ou copie o texto para um arquivo `.md`.

## Adaptador (`curriculo.py`)

O adaptador recebe o seu currículo e a descrição de uma vaga e devolve uma cópia ajustada mais um relatório.

### Palavras-chave

As palavras-chave do currículo são:

- os itens das listas, como "React, Node.js e Git." ou "Tecnologias utilizadas: MySQL, APIs REST";
- nas seções de habilidades, também os itens de linhas com rótulo, mesmo em minúscula, como
  "Atendimento: negociação, vendas e pós-venda";
- os termos conhecidos (lista `CONHECIDOS`) que aparecem no currículo. A lista cobre tecnologia e outras áreas:
  Excel, Power BI, SAP, Totvs, AutoCAD, Canva, CNH, NR-10, NR-35, Libras, inglês, espanhol, folha de pagamento,
  nota fiscal, controle de estoque, Lean, ISO 9001 e outros.

Sinônimos ficam em `SINONIMOS` (JS e JavaScript, Inglês e English, CNH e carteira de habilitação). Algumas
palavras comuns em inglês, como "rest", "go" e "lean", só contam quando a vaga as escreve com maiúscula.

### O que muda na cópia

1. As palavras-chave do currículo passam a ser escritas como a vaga escreve: se a vaga diz "React" e o currículo
   diz "React.js", a cópia diz "React". Endereços e textos entre parênteses não mudam. Uma palavra que a vaga
   escreve toda em minúscula conta como presente, mas a grafia do currículo fica.
2. Os itens das listas de habilidades e de "Tecnologias utilizadas" são reordenados na ordem em que a vaga cita.
3. As subseções de Habilidades e de Projetos são reordenadas: a que tem mais termos da vaga vem primeiro.

O adaptador nunca acrescenta nada. Uma habilidade que a vaga pede e você não tem aparece só no relatório, como
"A vaga pede e o CV não tem (adicione só se for verdade)".

### Relatório

- Aderência: quantas palavras-chave da vaga o currículo tem, com a porcentagem.
- Em comum: quais são.
- O que a vaga pede e o currículo não tem.
- No app, também os avisos do guia de currículo (os mesmos da revisão do tutorial).

### Pela linha de comando

```sh
python3 curriculo.py CURRICULO.md VAGA.txt -o cv-adaptado.md
python3 curriculo.py CURRICULO.md https://endereco-da-vaga -o cv-adaptado.md
```

Com um endereço do LinkedIn, do Programathor ou da Vagas.com.br, o adaptador lê só a descrição da página. Com
outro site, lê o texto da página inteira.

## Tutorial (`guia.py`)

O tutorial segue o resumo do post "Mega Fucking Ultra Compilado de dicas/posts de como fazer/formatar seu
CURRÍCULO/CV", do r/brdev (https://www.reddit.com/r/brdev/comments/10ok5jz/). As regras e os exemplos foram
escritos para o app e servem para qualquer área; os exemplos usam uma vendedora fictícia.

Regras gerais do guia: uma coluna só (sistemas de candidatura leem mal currículo em colunas), sem foto, uma
página de preferência e duas no máximo, e português revisado.

### Passos

| Passo | O que entra |
|---|---|
| Cabeçalho | Nome, cidade e estado, telefone, e-mail e links, sem rótulos |
| Objetivo | Uma linha com o cargo que você busca e onde, ou nada |
| Experiência | "Cargo · Empresa · Período" e um tópico por atribuição, citando as ferramentas da área |
| Projetos | Opcional. Nome e link, e tópicos com o que você fez |
| Formação | "Curso · Instituição · Ano", com a previsão de término se ainda está cursando |
| Cursos | Só os que servem para a vaga; Office e informática básica não entram |
| Habilidades | Agrupadas por tipo ("Sistemas: Totvs, SAP"), sem barrinhas, só o que você sabe explicar |
| Idiomas | Uma linha por idioma ("Inglês: avançado"), do intermediário para cima |
| Revisão | Conferência das regras, prévia e dicas de LinkedIn |

### Revisão

A revisão confere o que dá para conferir no texto:

- cabeçalho sem rótulos ("E-mail:", "Telefone:");
- só cidade e estado, sem rua, número, bairro ou CEP;
- sem CPF, RG, idade, data de nascimento ou estado civil;
- objetivo com até 35 palavras;
- atribuições em tópicos: na experiência e nos projetos, uma linha que não é tópico com mais de 20 palavras, ou
  um tópico com mais de 35, conta como parágrafo;
- cada experiência com pelo menos 2 tópicos;
- nenhum idioma no nível básico;
- nenhum curso de Office ou de informática básica;
- habilidades sem estrelas, barras ou porcentagens;
- tamanho: até 600 palavras cabe em uma página; mais de 1.100 deve passar de duas;
- no currículo em inglês ou espanhol, linhas que ainda parecem estar em outro idioma.

Erros de português ficam de fora: o app não tem dicionário.

### Outros idiomas

O idioma de um texto é reconhecido pela contagem de palavras comuns de cada língua ("the", "and", "with" no
inglês; "y", "el", "con" no espanhol; "e", "da", "com" no português). O app usa isso para escolher o currículo
certo para cada vaga e para apontar linhas não traduzidas.

Ao criar a versão em inglês ou espanhol, o app traduz o que tem tradução fixa:

- os títulos das seções;
- os meses e "atual" ("Mar/2022 – atual" vira "Mar/2022 – present");
- os graus de formação ("Bacharelado em" vira "Bachelor's degree in");
- os nomes e os níveis de idioma ("Inglês: avançado" vira "English: advanced");
- o país no fim da cidade ("Erechim, RS" vira "Erechim, RS, Brazil").

O texto livre (objetivo, atribuições, descrição dos projetos) você traduz.
