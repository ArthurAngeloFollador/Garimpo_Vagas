# Problemas comuns

## O app não abre

**`ModuleNotFoundError: No module named 'gi'`.** Falta o PyGObject para o Python que você usou. No Linux, instale
o pacote da [instalação](instalacao.md). No Mac, rode com o `python3.14` do Homebrew, não com o `python3` do
sistema. No Windows, rode pelo terminal "MSYS2 UCRT64".

**`ValueError: Namespace Adw not available`.** Falta a libadwaita (no Debian e no Ubuntu, o pacote
`gir1.2-adw-1`).

**`AttributeError` falando de `WrapBox`, `ToggleGroup` ou `Spinner`.** A libadwaita é anterior à 1.7. Atualize o
sistema; o Ubuntu 24.04 e o Debian 12 não têm versão nova o bastante.

## A busca não roda

**"Não achei o Node.js".** Instale o Node.js 20.11 ou mais novo. No Windows, pelo MSYS2
(`pacman -S mingw-w64-ucrt-x86_64-nodejs`), para o app achar o `node` sem configurar nada.

**"Falta o perfil.json".** Aparece ao rodar `node busca.mjs` antes de salvar o que você procura no app. Abra o app,
preencha a tela "O que você procura?" e salve.

**`TypeError` logo no começo da busca.** O Node é anterior ao 20.11, que é quando apareceu o `import.meta.dirname`
usado pelo `busca.mjs`. Veja a versão com `node --version`.

## A busca roda, mas

**"linkedin: … falhou: HTTP 429".** O LinkedIn recebeu consultas demais do seu endereço e bloqueou por um tempo.
As outras fontes continuam. Espere algumas horas antes de buscar de novo. Se acontecer sempre, diminua
`linkedinTermos` no `config.mjs`.

**Poucas vagas.** Ligue mais termos em cada profissão, aumente a distância, aceite vagas remotas, use o nível
"Qualquer" e confira se "Evitar no título" não está descartando demais. O rodapé da lista mostra quantas vagas o
app leu; se leu muitas e sobraram poucas, os filtros estão apertados.

**Vaga "remota" que é presencial.** Algumas empresas marcam errado no LinkedIn. Desligue "Incluir vagas remotas"
ou acrescente uma palavra que aparece nesses títulos em "Evitar no título".

**Vaga de outro nível.** O nível é decidido pelo título. Uma vaga sênior sem "Sênior" no título passa no filtro
de júnior. Acrescente palavras em "Evitar no título" ou nas listas de `niveis`, no `config.mjs`.

**A descrição não aparece.** Nas vagas do LinkedIn, do Programathor e da Vagas.com.br, a descrição é baixada da
página quando você clica. Se o site bloqueou ou mudou o HTML, aparece "Não deu para baixar a descrição". Use
**Abrir vaga** e, se acontecer com todas as vagas de um site, abra uma issue.

## Outros

**As cores do app estão estranhas.** O app segue o tema do sistema. No Linux, um `~/.config/gtk-4.0/gtk.css`
personalizado (comum em temas e em geradores de cores) muda as cores de todos os apps GTK 4, inclusive deste.

**Quero começar do zero.** Apague o `perfil.json`. Para todas as vagas voltarem a aparecer como novas, apague
também o `historico.tsv`.
