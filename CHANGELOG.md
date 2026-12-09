# Mudanças

As versões seguem `MAJOR.MINOR.PATCH`. Enquanto o projeto estiver na versão 0, uma versão nova pode mudar o
formato do `perfil.json` ou o comportamento da busca; quando isso acontecer, fica anotado aqui.

## Não lançado

- Instaladores: `instalar.sh` para Linux e Mac e `instalar.cmd` para Windows. Instalam o que falta, conferem as
  versões, rodam os auto-testes e criam o atalho no menu.

## 0.1.1 - 2026-12-09

Segurança e privacidade.

- O app só abre e só baixa endereços `http` e `https`. Antes, um site podia mandar um endereço `file:` ou de outro
  programa no lugar da vaga.
- As regex que limpam o HTML das descrições ficaram lineares. Uma descrição com muitos `<` sem `>` travava a busca
  e congelava o app.
- Downloads têm limite de tamanho (uns 50 MB na busca e 5 MB por página de vaga).
- Título, empresa e local das vagas são escapados no `vagas.md`, para não virarem link ou HTML.
- Perfil, currículos, histórico e resultados são gravados com permissão `600`; arquivos de versões anteriores
  são fechados na próxima gravação.
- O `historico.tsv` guarda só os últimos 30 dias.
- No Windows, o app procura o `node` a partir da própria pasta, e não da pasta de onde foi aberto.
- Nova seção sobre privacidade, LGPD e termos de uso dos sites em `docs/dados.md`.
- Endereço do repositório corrigido para `Garimpo_Vagas`.

## 0.1.0 - 2026-12-09

Primeira versão pública.

- Busca na Gupy, na Vagas.com.br e no LinkedIn. Para profissões de tecnologia, também no GitHub (frontendbr e
  backend-br), no Programathor, no Remotive e nas páginas de vagas de algumas empresas (Greenhouse e Lever).
- Várias profissões na mesma busca, escolhidas entre 129 sugestões em 19 áreas ou digitadas, com termos parecidos
  para ligar e desligar e tolerância a erro de digitação.
- Filtro por nível, por estado, por cidade e por distância, com as coordenadas dos municípios do IBGE.
- Nota de 0 a 100 por habilidades, nível, distância e data, e marcação das vagas novas.
- Descrição das vagas organizada em títulos, parágrafos e tópicos; leitura da descrição na página da vaga para
  LinkedIn, Programathor e Vagas.com.br.
- Adaptador de currículo em Markdown, que nunca acrescenta nada ao currículo.
- Tutorial de currículo baseado no guia do r/brdev, com revisão automática e versões em português, inglês e
  espanhol.
- Código preparado para Windows (MSYS2) e Mac (Homebrew), ainda sem teste nesses sistemas.
