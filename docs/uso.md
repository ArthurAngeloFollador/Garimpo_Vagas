# Uso

## O que você procura

Na primeira vez que o app abre, ele pergunta o que você procura. Depois, essa tela abre pelo lápis no cabeçalho,
pelo menu (Editar busca) ou com Ctrl+, (⌘, no Mac).

![Tela de escolha das profissões](img/perfil.png)

**Profissões.** Digite e clique numa das sugestões, ou digite e aperte Enter. As sugestões vêm da lista de 129
profissões do `cargos.txt` e aceitam erro de digitação. Uma profissão que não está na lista também serve: o app
busca só pelo nome que você digitou. Dá para adicionar quantas quiser, e o "x" no cartão tira uma.

**Termos de cada profissão.** O cartão de cada profissão mostra termos parecidos, como "programador", "full stack"
e "back-end" para Desenvolvedor. Os três primeiros já vêm ligados; toque para ligar ou desligar. Os termos ligados
entram na busca, e uma vaga só aparece se o título tiver um termo de alguma das suas profissões.

**Nível.** Qualquer, estágio, júnior, pleno ou sênior. O nível filtra pelo título: no júnior, por exemplo, caem
vagas com "Sênior", "Pleno", "Coordenador" ou "Gerente" no título. Os detalhes estão em [busca.md](busca.md).

**Onde.** Estado, cidade e distância (só a cidade, 25, 50 ou 100 km em linha reta). Sem estado, a busca é no
Brasil todo. "Incluir vagas remotas" já vem desligado em áreas onde vaga marcada como remota costuma ser loja ou
trabalho de campo (vendas, saúde, indústria, logística e outras).

**Refinar.** As suas habilidades, separadas por vírgula, aumentam a nota das vagas que as citam. Na primeira vez
elas vêm preenchidas com as palavras-chave do seu currículo, se você já tiver um. "Evitar no título" descarta
vagas com essas palavras.

**Salvar e buscar** grava tudo em `perfil.json` e começa a busca.

## A lista de vagas

![Lista de vagas](img/lista.png)

**Buscar** (Ctrl+R) roda a busca. Ela leva de 20 segundos a 1 minuto, porque o app espera entre uma requisição e
outra para não sobrecarregar os sites.

Cada linha mostra a nota (0 a 100), o título, a empresa, o local e o selo "Nova" nas vagas que você ainda não
tinha visto. Vagas presenciais mostram a distância até a sua cidade. A lista vem da nota mais alta para a mais
baixa.

Acima da lista, o filtro (Ctrl+F) procura por título, empresa, cidade, fonte ou habilidade, e "Novas" esconde as
que você já viu. No rodapé ficam a hora da última busca, quantas vagas o app leu nos sites e quantas sobraram.

## Uma vaga

Clique numa vaga para ver:

- título, empresa, local, distância, fonte e data de publicação;
- a nota e quais das suas habilidades a vaga cita;
- a descrição, organizada em títulos, parágrafos e tópicos.

O LinkedIn e o Programathor não mandam a descrição junto com a busca, e a Vagas.com.br manda só um resumo. Nessas
vagas, o app baixa a descrição da página da vaga quando você clica, uma vez só. Se não conseguir, use **Abrir
vaga**, que abre a página no navegador.

Em janela estreita, a lista e a vaga viram uma tela só, com um botão de voltar.

## Adaptar currículo

**Adaptar currículo** abre uma janela com:

- o currículo que será usado. O app escolhe o do idioma da vaga (`curriculo-en.md` para vaga em inglês, por
  exemplo) e, se não tiver, o `curriculo-pt.md`. **Escolher…** usa outro arquivo `.md` ou `.txt`;
- um aviso, se a vaga estiver em inglês ou espanhol e você não tiver currículo nesse idioma;
- a descrição da vaga, que você pode corrigir ou colar se estiver vazia.

**Gerar** grava a cópia adaptada em `curriculos/cv-<empresa>-<vaga>.md` e mostra um relatório: a aderência
(quantas palavras-chave da vaga o seu currículo tem), quais são, quais a vaga pede e o currículo não tem, e os
avisos do guia de currículo. O seu currículo
original não muda. Como o adaptador funciona está em [curriculo.md](curriculo.md).

## Criar currículo

No menu, **Criar currículo** (Ctrl+N) abre o tutorial.

![Tutorial de currículo](img/curriculo.png)

A primeira tela, "Antes de começar", traz as regras gerais do guia e a escolha do idioma: português, inglês ou
espanhol. Depois vêm nove passos:

1. Cabeçalho: nome, cidade, telefone, e-mail e links.
2. Objetivo, experiência, projetos, formação, cursos, habilidades e idiomas, um por passo (do 2 ao 8). Cada um
   traz as dicas do guia e um exemplo. **Usar o exemplo** copia o exemplo para a caixa de texto quando ela está
   vazia.
3. Revisão (passo 9): confere o texto com as regras do guia, mostra a prévia e as dicas de LinkedIn.

**Salvar** grava `curriculo-pt.md`, `curriculo-en.md` ou `curriculo-es.md`. O que você digitou fica em
`curriculo-dados.json`, inclusive se fechar a janela no meio.

Para fazer a versão em outro idioma, abra o tutorial e troque o idioma no primeiro passo. Se a versão ainda não
existe, o app copia a que você já tem e traduz o que tem tradução fixa (títulos das seções, meses, graus de
formação, nomes e níveis de idioma, país). O resto você traduz; a revisão aponta as linhas que ainda parecem estar
no idioma antigo.

## Atalhos

| Ação | Linux e Windows | Mac |
|---|---|---|
| Buscar | Ctrl+R | ⌘R |
| Filtrar a lista | Ctrl+F | ⌘F |
| Editar a busca | Ctrl+, | ⌘, |
| Criar currículo | Ctrl+N | ⌘N |

## Sem o app

A busca também roda no terminal, usando o `perfil.json` que o app salvou:

```sh
node busca.mjs           # busca, grava as vagas novas em vagas.md e avisa na área de trabalho (Linux)
node busca.mjs --todas   # mostra tudo que passa nos filtros, sem gravar nada
node busca.mjs --json    # grava como o modo normal e imprime JSON (é o que o app usa)
```

E o adaptador de currículo:

```sh
python3 curriculo.py curriculo-pt.md vaga.txt -o cv-adaptado.md   # a vaga pode ser um arquivo ou uma URL
```
