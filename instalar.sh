#!/bin/sh
# Garimpo Vagas: instala o que falta, confere e põe o app no menu.
# Linux com pacman, dnf ou apt, e Mac com Homebrew. Rode dentro da pasta do app: sh instalar.sh
set -e
PASTA=$(cd "$(dirname "$0")" && pwd)
SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
PY=python3

if [ "$(uname)" = Darwin ]; then
  command -v brew >/dev/null || { echo 'Falta o Homebrew. Instale por https://brew.sh e rode de novo.'; exit 1; }
  brew install gtk4 libadwaita pygobject3 node
  B=$(brew --prefix)
  for PY in "$B/bin/python3" "$B"/bin/python3.1[0-9]; do "$PY" -c 'import gi' 2>/dev/null && break; done
elif command -v pacman >/dev/null; then
  $SUDO pacman -S --needed --noconfirm python-gobject gtk4 libadwaita nodejs
elif command -v dnf >/dev/null; then
  $SUDO dnf install -y python3-gobject gtk4 libadwaita nodejs
elif command -v apt-get >/dev/null; then
  $SUDO apt-get update && $SUDO apt-get install -y python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 nodejs
else
  echo 'Não reconheci o gerenciador de pacotes. Veja a instalação manual em docs/instalacao.md.'; exit 1
fi

ANTIGO='Atualize o sistema (o Ubuntu 24.04 e o Debian 12, por exemplo, são antigos demais) e rode de novo.'
"$PY" -c "
import sys, gi; gi.require_version('Adw', '1'); from gi.repository import Adw
v = Adw.get_major_version(), Adw.get_minor_version()
if v < (1, 7): sys.exit(f'O app precisa da libadwaita 1.7 ou mais nova, e este sistema tem a {v[0]}.{v[1]}.')
" || { echo "$ANTIGO"; exit 1; }
node -e "const [a, b] = process.versions.node.split('.').map(Number); if (a < 20 || (a === 20 && b < 11)) {
  console.error('O app precisa do Node.js 20.11 ou mais novo, e este sistema tem o ' + process.version + '.'); process.exit(1); }" \
  || { echo "$ANTIGO"; exit 1; }

cd "$PASTA"
{ node busca.mjs --teste && for m in cargos curriculo descricao guia; do "$PY" $m.py --teste; done; } >/dev/null \
  || { echo 'Um auto-teste falhou. Veja docs/problemas.md.'; exit 1; }

if [ "$(uname)" = Darwin ]; then
  APP="$HOME/Applications/Garimpo Vagas.app/Contents"
  mkdir -p "$APP/MacOS"
  # Aberto pelo Finder, o app não herda o PATH do Terminal: sem isso não acharia o node do Homebrew.
  printf '#!/bin/sh\nexport PATH="%s/bin:$PATH"\nexec "%s" "%s/app.py"\n' "$B" "$PY" "$PASTA" > "$APP/MacOS/garimpo"
  chmod +x "$APP/MacOS/garimpo"
  printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>' '<plist version="1.0"><dict>' \
    '<key>CFBundleExecutable</key><string>garimpo</string>' \
    '<key>CFBundleIdentifier</key><string>app.garimpo.Garimpo</string>' \
    '<key>CFBundleName</key><string>Garimpo Vagas</string>' \
    '<key>CFBundlePackageType</key><string>APPL</string>' '</dict></plist>' > "$APP/Info.plist"
  echo "Pronto. O Garimpo Vagas está em Aplicativos, na pasta do seu usuário (~/Applications)."
else
  MENU=${XDG_DATA_HOME:-$HOME/.local/share}/applications
  mkdir -p "$MENU"
  sed "s|@PASTA@|$(printf '%s' "$PASTA" | sed 's/[&|\\]/\\&/g')|g" app.garimpo.Garimpo.desktop > "$MENU/app.garimpo.Garimpo.desktop"
  echo 'Pronto. O Garimpo Vagas está no menu de aplicativos (em alguns ambientes, só depois de sair e entrar de novo).'
fi
