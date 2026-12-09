@echo off
chcp 65001 >nul
rem Garimpo Vagas no Windows: instala o MSYS2 (que traz GTK 4, libadwaita, Python e Node), confere e cria
rem o atalho no menu Iniciar. Extraia o ZIP antes e dê dois cliques neste arquivo.
setlocal
set "MSYS=C:\msys64"
set "BIN=C:\msys64\ucrt64\bin"
set "PASTA=%~dp0"

if not exist "%MSYS%\usr\bin\bash.exe" (
  echo Instalando o MSYS2...
  winget install -e --id MSYS2.MSYS2 --accept-source-agreements --accept-package-agreements || goto erro
)
echo Instalando GTK 4, libadwaita, Python e Node. Pode levar alguns minutos...
"%MSYS%\usr\bin\bash.exe" -lc "pacman -Syu --noconfirm"
"%MSYS%\usr\bin\bash.exe" -lc "pacman -Syu --needed --noconfirm mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-libadwaita mingw-w64-ucrt-x86_64-python-gobject mingw-w64-ucrt-x86_64-nodejs" || goto erro

echo Conferindo...
"%BIN%\python.exe" -c "import gi; gi.require_version('Adw', '1'); from gi.repository import Adw" || goto erro
"%BIN%\node.exe" "%PASTA%busca.mjs" --teste >nul || goto erro
for %%m in (cargos curriculo descricao guia) do "%BIN%\python.exe" "%PASTA%%%m.py" --teste >nul || goto erro

rem Caminhos pelas variáveis de ambiente: uma pasta com espaço ou apóstrofo não quebra o comando.
powershell -NoProfile -Command "$a = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Programs') + '\Garimpo Vagas.lnk'); $a.TargetPath = $env:BIN + '\pythonw.exe'; $a.Arguments = '\"' + $env:PASTA + 'app.py\"'; $a.WorkingDirectory = $env:PASTA; $a.Save()" || goto erro
echo.
echo Pronto. Abra o Garimpo Vagas pelo menu Iniciar.
pause
exit /b 0

:erro
echo.
echo A instalação parou num erro. Veja a instalação manual em docs\instalacao.md.
pause
exit /b 1
