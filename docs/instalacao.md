# Instalação

O Garimpo Vagas tem duas partes. A interface (`app.py`) é Python com GTK 4 e libadwaita. A busca (`busca.mjs`) é
um script Node.js que a interface chama. Por isso você precisa de:

- Python 3.10 ou mais novo, com PyGObject;
- GTK 4 e libadwaita 1.7 ou mais nova;
- Node.js 20.11 ou mais novo.

Nenhuma outra biblioteca é necessária. O app não usa `pip` nem `npm install`.

## Instalação rápida

Baixe o projeto (**Code › Download ZIP** no GitHub, e extraia) ou use `git clone`. O instalador fica na pasta:

- **Linux:** `sh instalar.sh`. Instala os pacotes pelo `pacman`, `dnf` ou `apt` (pede a senha do `sudo`), confere
  as versões, roda os auto-testes e cria o atalho em `~/.local/share/applications`.
- **Mac:** com o [Homebrew](https://brew.sh) instalado, `sh instalar.sh`. Instala os pacotes pelo `brew`, roda os
  auto-testes e cria o "Garimpo Vagas" em `~/Applications`, com o ícone padrão do macOS.
- **Windows 10 ou 11:** dois cliques em `instalar.cmd`. Instala o MSYS2 pelo `winget` (o Windows pede permissão
  de administrador), os pacotes pelo `pacman` do MSYS2, roda os auto-testes e cria o atalho no menu Iniciar. Se
  o `winget` não existir no seu Windows, instale o [MSYS2](https://www.msys2.org) pelo site e rode o
  `instalar.cmd` de novo.

Se mudar a pasta de lugar, rode o instalador de novo: o atalho aponta para ela. O instalador não liga a busca em
horários fixos; para isso, veja a seção do seu sistema abaixo.

O instalador do Linux foi testado no Arch, no Fedora, no Debian 13 e no Ubuntu 26.04. O do Mac e o do Windows
ainda não foram testados nesses sistemas. Se der erro, as seções abaixo fazem o mesmo passo a passo.

## Linux

| Sistema | Comando |
|---|---|
| Arch, Manjaro, CachyOS | `sudo pacman -S python-gobject gtk4 libadwaita nodejs` |
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita nodejs` |
| Debian 13, Ubuntu 25.04 ou mais novos | `sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 nodejs` |

O Ubuntu 24.04 vem com libadwaita 1.5 e Node 18, e o Debian 12 com libadwaita 1.2 e Node 18. Nos dois, o app não
abre.

Depois:

```sh
git clone https://github.com/ArthurAngeloFollador/Garimpo_Vagas.git
cd Garimpo_Vagas
python3 app.py
```

### Atalho no menu de aplicativos

O arquivo `app.garimpo.Garimpo.desktop` traz `@PASTA@` no lugar do caminho da pasta. Rode dentro da pasta do
projeto:

```sh
sed "s|@PASTA@|$PWD|g" app.garimpo.Garimpo.desktop > ~/.local/share/applications/app.garimpo.Garimpo.desktop
```

O Garimpo Vagas aparece no menu na hora ou depois de sair e entrar de novo na sessão, conforme o ambiente. Se você
mudar a pasta de lugar, rode o comando de novo. Para tirar do menu, apague o arquivo em
`~/.local/share/applications/`.

### Buscar sozinho (systemd)

O timer roda a busca às 9h, às 13h e às 18h. As vagas novas vão para `vagas.md` e aparece um aviso na área de
trabalho (`notify-send`). Antes, abra o app uma vez e salve o que você procura, para existir o `perfil.json`.

```sh
mkdir -p ~/.config/systemd/user
sed "s|@PASTA@|$PWD|g" systemd/busca-vagas.service > ~/.config/systemd/user/busca-vagas.service
cp systemd/busca-vagas.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now busca-vagas.timer
systemctl --user list-timers busca-vagas.timer   # mostra o próximo horário
journalctl --user -u busca-vagas.service          # mostra a saída das buscas
```

Para desligar: `systemctl --user disable --now busca-vagas.timer`.

O serviço chama `node` pelo `PATH` do systemd. Se o seu Node veio do nvm ou de outro gerenciador, troque
`/usr/bin/env node` no arquivo instalado pelo caminho completo (`which node` mostra qual é).

## Windows

O GTK chega ao Windows pelo [MSYS2](https://www.msys2.org). Instale o MSYS2, abra o terminal "MSYS2 UCRT64" e rode:

```sh
pacman -S git mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-libadwaita mingw-w64-ucrt-x86_64-python-gobject mingw-w64-ucrt-x86_64-nodejs
git clone https://github.com/ArthurAngeloFollador/Garimpo_Vagas.git
cd Garimpo_Vagas
python3 app.py
```

Para abrir com dois cliques, crie um atalho na área de trabalho com este destino (ajuste a pasta):

```
C:\msys64\ucrt64\bin\pythonw.exe C:\Users\<você>\Garimpo_Vagas\app.py
```

O `pythonw.exe` abre o app sem janela de terminal.

Para buscar sozinho, use o Agendador de Tarefas. Este comando, no Prompt de Comando, cria uma busca diária às 9h:

```
schtasks /create /tn GarimpoVagas /sc daily /st 09:00 /tr "C:\msys64\ucrt64\bin\node.exe C:\Users\<você>\Garimpo_Vagas\busca.mjs"
```

No Windows não aparece aviso na área de trabalho: as vagas novas ficam em `vagas.md` e na lista do app.

## Mac

O GTK chega ao Mac pelo [Homebrew](https://brew.sh). No Terminal:

```sh
brew install gtk4 libadwaita pygobject3 node python@3.14
git clone https://github.com/ArthurAngeloFollador/Garimpo_Vagas.git
cd Garimpo_Vagas
python3.14 app.py
```

Use o `python3.14` do Homebrew. O `python3` que vem com o macOS não enxerga as bibliotecas do Homebrew e o app
não abre.

Os atalhos usam ⌘ no lugar de Ctrl (⌘R busca, ⌘F filtra, ⌘, edita a busca, ⌘N cria currículo).

Para buscar sozinho, use o cron. Rode `crontab -e` e acrescente a linha abaixo (ajuste o caminho; em Mac com
processador Intel o Node fica em `/usr/local/bin/node`):

```
0 9,13,18 * * * /opt/homebrew/bin/node /Users/<você>/Garimpo_Vagas/busca.mjs
```

No Mac também não aparece aviso na área de trabalho.

## Conferir a instalação

Os auto-testes rodam sem internet e não mexem nos seus arquivos:

```sh
node busca.mjs --teste
python3 cargos.py --teste
python3 curriculo.py --teste
python3 descricao.py --teste
python3 guia.py --teste
```

Cada um imprime `ok`. Se algum falhar, veja [Problemas comuns](problemas.md).
