#!/usr/bin/env python3
"""Garimpo Vagas: você diz o que procura, ele peneira vagas de qualquer área (busca.mjs),
adapta o currículo a cada vaga (curriculo.py) e ensina a montar um do zero (guia.py).
Tudo roda no seu computador, sem IA: só listas de palavras e regras.

GTK4 + libadwaita via PyGObject (no Arch: python-gobject, gtk4, libadwaita).
"""
import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

import gi

os.environ['LANGUAGE'] = 'pt_BR:pt'  # o app é em português: botões prontos do GTK também
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

import cargos  # noqa: E402
import curriculo  # noqa: E402
import descricao  # noqa: E402
import guia  # noqa: E402
from curriculo import norm  # noqa: E402

NOME = 'Garimpo Vagas'
PASTA = Path(__file__).resolve().parent
CACHE = PASTA / 'ultima-busca.json'
PERFIL = PASTA / 'perfil.json'
DADOS_CV = PASTA / 'curriculo-dados.json'
VERSAO = '0.1.1'  # igual ao CHANGELOG.md
SITE = 'https://github.com/ArthurAngeloFollador/Garimpo_Vagas'
TECLA = '⌘' if sys.platform == 'darwin' else 'Ctrl+'  # para os textos; os atalhos usam <Primary> (Cmd no Mac)
NIVEIS = {'qualquer': 'Qualquer nível', 'estagio': 'Estágio', 'junior': 'Júnior', 'pleno': 'Pleno', 'senior': 'Sênior'}
RAIOS = {0: 'Só a cidade', 25: 'Até 25 km', 50: 'Até 50 km', 100: 'Até 100 km'}
PAGINA = ('linkedin', 'programathor', 'vagas')  # sem descrição ou só um resumo: baixa a da página da vaga
IDIOMA_DA_VAGA = {'en': 'inglês', 'es': 'espanhol'}
CSS = """
:root {
  --accent-bg-color: #f0b429;
  --accent-fg-color: rgba(0, 0, 0, 0.85);
}
.nota {
  min-width: 42px; padding: 7px 0; border-radius: 10px;
  font-weight: 800; font-feature-settings: "tnum";
  background: alpha(currentColor, 0.08);
}
.nota.alta { background: var(--accent-bg-color); color: var(--accent-fg-color); }
.nota.media { background: alpha(var(--accent-bg-color), 0.3); }
.nota-grande { font-size: 44px; font-weight: 800; font-feature-settings: "tnum"; }
.selo-nova {
  padding: 2px 9px; border-radius: 99px; font-size: smaller; font-weight: 700;
  background: var(--success-bg-color); color: var(--success-fg-color);
}
.chip { padding: 5px 12px; border-radius: 99px; background: alpha(currentColor, 0.08); }
.sugestao, .termo { padding: 4px 14px; min-height: 0; border-radius: 99px; }
.profissao { padding: 12px 12px 14px 16px; }
.termo:checked { background: var(--accent-bg-color); color: var(--accent-fg-color); }
.dicas { padding: 14px 16px; }
.dica-icone { color: var(--accent-color); }
textview.campo, textview.campo > text { background: none; }
"""


def rotulo(texto='', *classes, **props):
    return Gtk.Label(label=texto, xalign=0, css_classes=list(classes), **props)


def markup(texto):
    """Texto da vaga -> Pango: **negrito** vira negrito, [texto](url) vira só o texto."""
    texto = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', texto)
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', GLib.markup_escape_text(texto))


def faixa(nota):
    return 'alta' if nota >= 50 else 'media' if nota >= 35 else 'baixa'


def data_br(iso):
    return f'{iso[8:10]}/{iso[5:7]}/{iso[:4]}' if len(iso) >= 10 else ''


def ler_json(caminho, padrao):
    try:
        return json.loads(caminho.read_text(encoding='utf-8'))
    except (OSError, ValueError):  # não existe ou corrompido
        return padrao


def gravar(caminho, texto):
    """Grava dado pessoal (perfil, currículo, vagas) só com leitura do dono, 0600 (LGPD, art. 46).
    O chmod antes de escrever também fecha arquivos criados por versões antigas. No Windows vale a pasta do usuário."""
    caminho.touch(0o600)
    caminho.chmod(0o600)
    caminho.write_text(texto, encoding='utf-8')


def contagem(n, palavra):
    return f'{n} {palavra}' + ('s' if n != 1 else '')


def separar(texto):
    return [t.strip() for t in texto.split(',') if t.strip()]


def buscavel(combo):
    """ComboRow com caixa de busca (a lista de cidades tem até 850 nomes)."""
    combo.set_enable_search(True)
    combo.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, 'string'))
    combo.set_search_match_mode(Gtk.StringFilterMatchMode.SUBSTRING)


def cartao_dicas(dicas):
    cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, css_classes=['card', 'dicas'])
    for dica in dicas:
        linha = Gtk.Box(spacing=10)
        linha.append(Gtk.Image(icon_name='object-select-symbolic', valign=Gtk.Align.START, css_classes=['dica-icone']))
        linha.append(rotulo(dica, wrap=True, hexpand=True))
        cartao.append(linha)
    return cartao


def resumo(p):
    """'Vendedor, Caixa · Júnior · Erechim, RS (50 km) + remoto'"""
    if not p:
        return 'Diga o que você procura'
    lugar = (f"{p['cidade']}, {p['uf']}" + (f" ({p['raioKm']} km)" if p.get('raioKm') else '')
             if p.get('cidade') else p.get('uf') or 'Brasil')
    nivel = NIVEIS.get(p.get('nivel')) if p.get('nivel') != 'qualquer' else ''
    return ' · '.join(filter(None, [', '.join(c['cargo'] for c in p.get('cargos', [])), nivel, lugar + (' + remoto' if p.get('remoto') else '')]))


class GarimpoVagas(Adw.Application):
    def __init__(self):
        super().__init__(application_id='app.garimpo.Garimpo')
        self.dados = {'vagas': []}
        self.vaga = None
        self.perfil = ler_json(PERFIL, None)
        self.cv_escolhido = None

    def do_activate(self):
        if self.props.active_window:
            return self.props.active_window.present()
        tela = Gdk.Display.get_default()
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(tela, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.IconTheme.get_for_display(tela).add_search_path(str(PASTA))  # ícone "garimpo" = garimpo.svg
        self.janela = Adw.ApplicationWindow(application=self, title=NOME, icon_name='garimpo',
                                            default_width=1120, default_height=740)

        for nome, funcao, atalho in [('buscar', self.buscar, '<Primary>r'), ('filtrar', lambda: self.filtro.grab_focus(), '<Primary>f'),
                                     ('perfil', self.editar_perfil, '<Primary>comma'), ('curriculo', self.criar_curriculo, '<Primary>n'),
                                     ('sobre', self.sobre, None)]:
            acao = Gio.SimpleAction(name=nome)
            acao.connect('activate', lambda *_, f=funcao: f())
            self.janela.add_action(acao)
            if atalho:
                self.set_accels_for_action(f'win.{nome}', [atalho])
        self.acao_buscar = self.janela.lookup_action('buscar')

        split = Adw.NavigationSplitView(min_sidebar_width=360, max_sidebar_width=480, sidebar_width_fraction=0.4)
        split.set_sidebar(Adw.NavigationPage(title=NOME, child=self.montar_lista()))
        split.set_content(Adw.NavigationPage(title='Vaga', child=self.montar_detalhe()))
        self.split = split
        estreita = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 760sp'))
        estreita.add_setter(split, 'collapsed', True)
        self.janela.add_breakpoint(estreita)
        self.toasts = Adw.ToastOverlay(child=split)
        self.janela.set_content(self.toasts)

        self.carregar(ler_json(CACHE, {'vagas': []}))
        self.janela.present()
        if not self.perfil:  # primeira vez: pergunta o que a pessoa procura
            GLib.idle_add(self.editar_perfil)

    # ── Montagem ───────────────────────────────────────────────────

    def montar_lista(self):
        self.titulo = Adw.WindowTitle(title=NOME)
        cabecalho = Adw.HeaderBar(title_widget=self.titulo)
        self.conteudo_buscar = Adw.ButtonContent(icon_name='view-refresh-symbolic', label='Buscar')
        self.botao_buscar = Gtk.Button(child=self.conteudo_buscar, action_name='win.buscar',
                                       tooltip_text=f'Buscar vagas agora ({TECLA}R)', css_classes=['suggested-action'])
        cabecalho.pack_start(self.botao_buscar)
        menu = Gio.Menu()
        menu.append('Editar busca', 'win.perfil')
        menu.append('Criar currículo', 'win.curriculo')
        menu.append(f'Sobre o {NOME}', 'win.sobre')
        cabecalho.pack_end(Gtk.MenuButton(icon_name='open-menu-symbolic', menu_model=menu, primary=True,
                                          tooltip_text='Menu principal'))
        cabecalho.pack_end(Gtk.Button(icon_name='document-edit-symbolic', action_name='win.perfil',
                                      tooltip_text=f'Editar busca: profissões, nível e cidade ({TECLA},)'))

        self.filtro = Gtk.SearchEntry(placeholder_text='Filtrar vagas', hexpand=True,
                                      tooltip_text=f'Filtra por vaga, empresa, cidade ou habilidade ({TECLA}F)')
        self.filtro.update_property([Gtk.AccessibleProperty.LABEL], ['Filtrar vagas'])
        self.filtro.connect('search-changed', lambda *_: self.lista.invalidate_filter())
        self.mostrar = Adw.ToggleGroup()
        self.mostrar.add(Adw.Toggle(name='todas', label='Todas'))
        self.mostrar.add(Adw.Toggle(name='novas', label='Novas'))
        self.mostrar.set_active_name('todas')
        self.mostrar.connect('notify::active-name', lambda *_: self.lista.invalidate_filter())
        barra = Gtk.Box(spacing=8, margin_start=12, margin_end=12, margin_bottom=8)
        barra.append(self.filtro)
        barra.append(self.mostrar)

        self.lista = Gtk.ListBox(css_classes=['navigation-sidebar'])
        self.lista.set_filter_func(self.passa_no_filtro)
        self.lista.set_placeholder(Adw.StatusPage(icon_name='edit-find-symbolic', title='Nada com esse filtro',
                                                  css_classes=['compact']))
        self.lista.connect('row-selected', self.selecionou)

        self.botao_vazio = Gtk.Button(css_classes=['pill', 'suggested-action'])
        self.botao_vazio.connect('clicked', lambda *_: self.buscar())
        botoes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER)
        botoes.append(self.botao_vazio)
        botoes.append(Gtk.Button(label='Criar currículo', action_name='win.curriculo', css_classes=['pill']))
        self.vazio = Adw.StatusPage(icon_name='garimpo', child=botoes)
        self.pilha_lista = Gtk.Stack()
        self.pilha_lista.add_named(self.vazio, 'vazio')
        self.pilha_lista.add_named(Gtk.ScrolledWindow(child=self.lista, vexpand=True), 'lista')

        self.rodape = rotulo('', 'dim-label', 'caption', margin_start=18, margin_end=18, margin_top=6,
                             margin_bottom=8, ellipsize=3)
        vista = Adw.ToolbarView(content=self.pilha_lista)
        vista.add_top_bar(cabecalho)
        vista.add_top_bar(barra)
        vista.add_bottom_bar(self.rodape)
        return vista

    def montar_detalhe(self):
        self.d_titulo = rotulo('', 'title-1', wrap=True)
        self.d_meta = rotulo('', 'dim-label', wrap=True)
        self.d_nota = rotulo('', 'nota-grande')
        self.d_nova = Gtk.Label(label='Nova', css_classes=['selo-nova'], valign=Gtk.Align.CENTER)
        nota = Gtk.Box(spacing=8)
        nota.append(self.d_nota)
        nota.append(rotulo('/ 100', 'dim-label', valign=Gtk.Align.END, margin_bottom=10))
        nota.append(self.d_nova)

        self.d_skills = Adw.WrapBox(child_spacing=6, line_spacing=6)
        acoes = Gtk.Box(spacing=10)
        adaptar = Gtk.Button(child=Adw.ButtonContent(icon_name='document-edit-symbolic', label='Adaptar currículo'),
                             css_classes=['pill', 'suggested-action'])
        adaptar.connect('clicked', self.adaptar)
        abrir = Gtk.Button(child=Adw.ButtonContent(icon_name='web-browser-symbolic', label='Abrir vaga'), css_classes=['pill'])
        abrir.connect('clicked', lambda *_: Gtk.UriLauncher.new(self.vaga['url']).launch(self.janela, None, None))
        acoes.append(adaptar)
        acoes.append(abrir)
        self.d_descricao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=24, margin_bottom=32,
                        margin_start=24, margin_end=24)
        for parte in [self.d_titulo, self.d_meta, nota, rotulo('Suas habilidades nesta vaga', 'heading', margin_top=8),
                      self.d_skills, acoes, rotulo('Descrição', 'heading', margin_top=12), self.d_descricao]:
            corpo.append(parte)

        self.pilha_detalhe = Gtk.Stack()
        self.pilha_detalhe.add_named(Adw.StatusPage(icon_name='view-list-bullet-symbolic', title='Escolha uma vaga',
                                                    description='Os detalhes e o currículo adaptado aparecem aqui.'), 'nada')
        self.pilha_detalhe.add_named(Gtk.ScrolledWindow(child=Adw.Clamp(maximum_size=760, child=corpo)), 'vaga')
        vista = Adw.ToolbarView(content=self.pilha_detalhe)
        vista.add_top_bar(Adw.HeaderBar(show_title=False))
        return vista

    def linha(self, v):
        nota = Gtk.Label(label=str(v['nota']), css_classes=['nota', faixa(v['nota'])], valign=Gtk.Align.CENTER)
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        textos.append(rotulo(v['titulo'], 'heading', wrap=True, lines=2, ellipsize=3))
        distancia = f"{v['km']} km" if v.get('km') is not None and not v.get('remoto') else ''
        textos.append(rotulo(' · '.join(filter(None, [v['empresa'], v['local'], distancia])), 'dim-label', 'caption', ellipsize=3))
        caixa = Gtk.Box(spacing=12, margin_top=8, margin_bottom=8, margin_start=4, margin_end=4)
        caixa.append(nota)
        caixa.append(textos)
        if v['nova']:
            caixa.append(Gtk.Label(label='Nova', css_classes=['selo-nova'], valign=Gtk.Align.CENTER))
        linha = Gtk.ListBoxRow(child=caixa)
        linha.vaga = v
        return linha

    def atualizar_cabecalho(self):
        self.titulo.set_subtitle(resumo(self.perfil))
        self.titulo.set_tooltip_text(resumo(self.perfil))
        if self.perfil:
            self.vazio.set_title('Nada garimpado ainda')
            self.vazio.set_description('Busca na Gupy, na Vagas.com e no LinkedIn (e em sites de TI, se alguma '
                                       'profissão for de tecnologia) e fica só com o que combina com você.')
            self.botao_vazio.set_label('Buscar vagas')
        else:
            self.vazio.set_title('O que você procura?')
            self.vazio.set_description('Diga as profissões, o nível e a cidade. O resto o Garimpo Vagas faz no seu '
                                       'computador, sem IA.')
            self.botao_vazio.set_label('Começar')

    # ── Dados ──────────────────────────────────────────────────────

    def carregar(self, dados):
        for v in dados['vagas']:  # o JSON omite campos vazios
            for campo in ('titulo', 'empresa', 'local', 'fonte', 'data', 'url', 'descricao'):
                v[campo] = v.get(campo) or ''
            v['titulo'] = ' '.join(v['titulo'].split())  # algumas fontes mandam espaço duplo
            v['skills'] = v.get('skills') or []
            v['nova'] = bool(v.get('nova'))
        self.dados = dados
        self.lista.remove_all()
        for v in dados['vagas']:  # já vêm ordenadas por nota
            self.lista.append(self.linha(v))
        vagas = dados['vagas']
        self.pilha_lista.set_visible_child_name('lista' if vagas else 'vazio')
        self.pilha_detalhe.set_visible_child_name('nada')
        self.atualizar_cabecalho()
        self.rodape.set_label(f"Última busca {dados['quando']} · {dados.get('unicas', 0)} lidas · {contagem(len(vagas), 'vaga')}, "
                              f"{contagem(sum(v['nova'] for v in vagas), 'nova')}" if 'quando' in dados else 'Nenhuma busca ainda')

    def passa_no_filtro(self, linha):
        v = linha.vaga
        if self.mostrar.get_active_name() == 'novas' and not v['nova']:
            return False
        termo = norm(self.filtro.get_text())
        return not termo or termo in norm(' '.join([v['titulo'], v['empresa'], v['local'], v['fonte'], *v['skills']]))

    def selecionou(self, _lista, linha):
        if not linha:
            return
        v = self.vaga = linha.vaga
        self.d_titulo.set_label(v['titulo'])
        publicada = data_br(v['data'])
        distancia = v.get('km') is not None and not v.get('remoto') and f"a {v['km']} km"
        self.d_meta.set_label(' · '.join(filter(None, [v['empresa'], v['local'], distancia, v['fonte'],
                                                        publicada and f'publicada em {publicada}'])))
        self.d_nota.set_label(str(v['nota']))
        self.d_nova.set_visible(v['nova'])
        self.d_skills.remove_all()
        for skill in v['skills'] or ['nenhuma']:
            self.d_skills.append(Gtk.Label(label=skill, css_classes=['chip']))
        self.mostrar_descricao(v)
        self.pilha_detalhe.set_visible_child_name('vaga')
        self.split.set_show_content(True)

    def mostrar_descricao(self, v):
        """Títulos, parágrafos e tópicos (descricao.py) em vez de um bloco só."""
        while filho := self.d_descricao.get_first_child():
            self.d_descricao.remove(filho)
        if v['fonte'] in PAGINA and 'pagina' not in v:
            v['pagina'] = 'baixando'
            threading.Thread(target=self.baixar_pagina, args=(v,), daemon=True).start()
        if v.get('pagina') == 'baixando':
            blocos = [('paragrafo', 'Baixando a descrição da página da vaga…')]
        elif v['descricao']:
            blocos = descricao.estruturar(v['descricao'], colado=v['fonte'] in ('gupy', 'vagas'))
        else:
            blocos = [('paragrafo', 'Não deu para baixar a descrição. Use "Abrir vaga" para ler.')]
        quebra = {'wrap': True, 'wrap_mode': Pango.WrapMode.WORD_CHAR, 'use_markup': True, 'selectable': True}
        for i, (tipo, texto) in enumerate(blocos):
            if tipo == 'titulo':
                parte = rotulo(texto, 'heading', wrap=True, margin_top=14 if i else 0)
            elif tipo == 'topico':
                parte = Gtk.Box(spacing=10, margin_start=4)
                parte.append(Gtk.Label(label='•', valign=Gtk.Align.START, css_classes=['dim-label']))
                parte.append(rotulo(markup(texto), 'body', hexpand=True, **quebra))
            else:
                parte = rotulo(markup(texto), 'body', margin_top=6 if i and blocos[i - 1][0] != 'titulo' else 0, **quebra)
            self.d_descricao.append(parte)

    def baixar_pagina(self, v):
        try:
            texto = descricao.da_pagina(curriculo.baixar(v['url']))
        except (OSError, ValueError):  # sem rede, 429, URL estranha
            texto = ''

        def pronto():
            v['pagina'] = 'ok' if texto else 'falhou'  # falhou: não insiste; fica o "Abrir vaga"
            v['descricao'] = texto or v['descricao']
            if self.vaga is v:  # o usuário pode ter trocado de vaga
                self.mostrar_descricao(v)
        GLib.idle_add(pronto)

    # ── Busca ──────────────────────────────────────────────────────

    def buscar(self):
        if not self.perfil:
            return self.editar_perfil()
        self.acao_buscar.set_enabled(False)
        self.botao_buscar.set_child(Adw.Spinner())
        self.titulo.set_subtitle('Garimpando… pode levar 1 minuto')
        threading.Thread(target=self.rodar_busca, daemon=True).start()

    def rodar_busca(self):
        """Roda numa thread e devolve o resultado (ou a exceção) para a thread da interface."""
        try:
            # utf-8: no Windows o padrão seria cp1252. CREATE_NO_WINDOW: sem janela de console piscando no Windows
            r = subprocess.run(['node', str(PASTA / 'busca.mjs'), '--json'], capture_output=True, encoding='utf-8',
                               timeout=300, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip()[-800:] or f'node saiu com código {r.returncode}')
            resultado = json.loads(r.stdout)
        except FileNotFoundError:
            resultado = RuntimeError('Não achei o Node.js. Instale (nodejs.org) e abra o app de novo.')
        except Exception as e:  # timeout, JSON inválido
            resultado = e
        GLib.idle_add(self.terminou, resultado)

    def terminou(self, resultado):
        self.acao_buscar.set_enabled(True)
        self.botao_buscar.set_child(self.conteudo_buscar)
        if isinstance(resultado, Exception):
            self.carregar(self.dados)
            self.alerta('A busca falhou', str(resultado))
            return False
        resultado['quando'] = datetime.now().strftime('%d/%m %H:%M')
        gravar(CACHE, json.dumps(resultado, ensure_ascii=False))
        self.carregar(resultado)
        vagas, falhas = resultado['vagas'], resultado.get('falhas', [])
        aviso = Adw.Toast(title=f"{contagem(len(vagas), 'vaga')} · {contagem(sum(v['nova'] for v in vagas), 'nova')}", timeout=5)
        if falhas:
            aviso.set_button_label(contagem(len(falhas), 'falha'))
            aviso.connect('button-clicked', lambda *_: self.alerta('Buscas que falharam', '\n'.join(falhas)))
        self.toasts.add_toast(aviso)
        return False

    def alerta(self, titulo, texto):
        dialogo = Adw.AlertDialog(heading=titulo, body=texto)
        dialogo.add_response('ok', 'Fechar')
        dialogo.present(self.janela)

    def abrir_arquivo(self, caminho):
        Gtk.FileLauncher.new(Gio.File.new_for_path(str(caminho))).launch(self.janela, None, None)

    # ── Perfil: o que a pessoa procura ─────────────────────────────

    def editar_perfil(self):
        p = self.perfil or {}
        entrada = Gtk.SearchEntry(placeholder_text='Ex.: vendedora, enfermeiro, motorista, desenvolvedor', hexpand=True)
        entrada.update_property([Gtk.AccessibleProperty.LABEL], ['Adicionar profissão'])
        mais = Gtk.Button(child=Adw.ButtonContent(icon_name='list-add-symbolic', label='Adicionar'), sensitive=False)
        linha_entrada = Gtk.Box(spacing=6)
        linha_entrada.append(entrada)
        linha_entrada.append(mais)
        sugestoes = Adw.WrapBox(child_spacing=6, line_spacing=6)
        escolhidas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=6)
        profs = []  # [{'nome', 'cargo' (cargos.Cargo ou None), 'chips'}], na ordem dos cartões

        nivel = Adw.ComboRow(title='Nível', subtitle='Filtra pelo título da vaga', model=Gtk.StringList.new(list(NIVEIS.values())))
        nivel.set_selected(list(NIVEIS).index(p['nivel']) if p.get('nivel') in NIVEIS else 0)
        ufs = [''] + [uf for uf, _ in cargos.ESTADOS]
        estado = Adw.ComboRow(title='Estado', model=Gtk.StringList.new(
            ['Todo o Brasil'] + [f'{nome} ({uf})' for uf, nome in cargos.ESTADOS]))
        cidade = Adw.ComboRow(title='Cidade')
        buscavel(estado)
        buscavel(cidade)
        raio = Adw.ComboRow(title='Distância', subtitle='Em linha reta a partir da cidade',
                            model=Gtk.StringList.new(list(RAIOS.values())))
        raio.set_selected(list(RAIOS).index(p['raioKm']) if p.get('raioKm') in RAIOS else 2)
        remoto = Adw.SwitchRow(title='Incluir vagas remotas', active=p.get('remoto', True))
        habilidades = Adw.EntryRow(title='Suas habilidades: a nota sobe quando a vaga cita')
        evitar = Adw.EntryRow(title='Evitar no título')
        cv = self.cv_para('pt')
        habilidades.set_text(', '.join(p['skills'] if 'skills' in p else
                                       curriculo.palavras_chave(cv.read_text(encoding='utf-8'))[:20] if cv else []))
        evitar.set_text(', '.join(p.get('evitar', [])))

        def mostrar_profissao(nome, cargo, ligados):
            """Cartão da profissão: nome, área, termos para ligar/desligar e botão de tirar."""
            chips = [Gtk.ToggleButton(label=t, active=norm(t) in map(norm, ligados), css_classes=['termo'])
                     for t in (cargo.termos if cargo else [])]
            cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, css_classes=['card', 'profissao'])
            topo, nomes = Gtk.Box(spacing=8), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            nomes.append(rotulo(nome, 'heading', wrap=True))
            nomes.append(rotulo(cargo.area if cargo else 'Fora da lista: busca só por esse nome', 'dim-label', 'caption'))
            tirar = Gtk.Button(icon_name='window-close-symbolic', valign=Gtk.Align.START, tooltip_text=f'Tirar {nome}',
                               css_classes=['flat', 'circular'])
            topo.append(nomes)
            topo.append(tirar)
            cartao.append(topo)
            if chips:
                caixa = Adw.WrapBox(child_spacing=6, line_spacing=6)
                for chip in chips:
                    caixa.append(chip)
                cartao.append(caixa)
            item = {'nome': nome, 'cargo': cargo, 'chips': chips}
            tirar.connect('clicked', lambda *_: (profs.remove(item), escolhidas.remove(cartao), digitou()))
            profs.append(item)
            escolhidas.append(cartao)

        def adicionar(texto):
            texto = ' '.join(texto.split())
            cargo = cargos.achar(texto)
            nome = cargo.nome if cargo else texto
            if texto and norm(nome) not in {norm(i['nome']) for i in profs}:
                mostrar_profissao(nome, cargo, (cargo.termos[:3] if cargo else []) + [texto])
                # remotas ligadas se alguma profissão costuma ter vaga remota (vendas, saúde etc. não)
                remoto.set_active(any(i['cargo'] is None or i['cargo'].remoto for i in profs))
            entrada.set_text('')
            entrada.grab_focus()

        def digitou(*_):
            texto = entrada.get_text().strip()
            mais.set_sensitive(bool(texto))
            ja = {norm(i['nome']) for i in profs}
            sugestoes.remove_all()
            for c in cargos.sugerir(texto) if texto or not profs else []:  # populares só no começo
                if norm(c.nome) not in ja:
                    botao = Gtk.Button(label=c.nome, css_classes=['sugestao'], tooltip_text=f'Adicionar {c.nome}')
                    botao.connect('clicked', lambda _b, c=c: adicionar(c.nome))
                    sugestoes.append(botao)

        def trocou_estado(*_):
            uf = ufs[estado.get_selected()]
            nomes = cargos.CIDADES.get(uf, [])
            cidade.set_model(Gtk.StringList.new(['Qualquer cidade'] + nomes))
            cidade.set_sensitive(bool(uf))
            atual = p.get('cidade') if p.get('uf') == uf else ''
            cidade.set_selected(nomes.index(atual) + 1 if atual in nomes else 0)

        estado.set_selected(ufs.index(p['uf']) if p.get('uf') in ufs else 0)
        trocou_estado()
        raio.set_sensitive(cidade.get_selected() > 0)
        estado.connect('notify::selected', trocou_estado)
        cidade.connect('notify::selected', lambda *_: raio.set_sensitive(cidade.get_selected() > 0))
        for c in p.get('cargos', []):
            mostrar_profissao(c['cargo'], cargos.achar(c['cargo']), c.get('termos', []))
        digitou()
        entrada.connect('search-changed', digitou)
        entrada.connect('activate', lambda *_: adicionar(entrada.get_text()))  # Enter
        mais.connect('clicked', lambda *_: adicionar(entrada.get_text()))

        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=12, margin_bottom=24,
                        margin_start=24, margin_end=24)
        for parte in (rotulo('Profissões que você quer seguir', 'heading'),
                      rotulo('Adicione quantas quiser: escolha nas sugestões ou digite e aperte Enter. Em cada uma, '
                             'os termos ligados também entram na busca.', 'dim-label', 'caption', wrap=True),
                      linha_entrada, sugestoes, escolhidas):
            corpo.append(parte)
        for titulo, descricao, linhas in [('', '', [nivel]), ('Onde', '', [estado, cidade, raio, remoto]),
                                          ('Refinar', 'Opcional. Separe por vírgula.', [habilidades, evitar])]:
            grupo = Adw.PreferencesGroup(title=titulo, description=descricao, margin_top=14)
            for linha in linhas:
                grupo.add(linha)
            corpo.append(grupo)

        dialogo = Adw.Dialog(title='O que você procura?', content_width=640, content_height=780)

        def salvar(*_):
            if entrada.get_text().strip():  # digitou e não apertou Enter
                adicionar(entrada.get_text())
            if not profs:
                entrada.grab_focus()
                return self.alerta('Falta a profissão', 'Digite uma profissão e escolha nas sugestões. '
                                   'Pode adicionar mais de uma.')
            lista = []
            for i in profs:
                termos = [i['nome']]
                for t in (b.get_label() for b in i['chips'] if b.get_active()):
                    if norm(t) not in map(norm, termos):
                        termos.append(t)
                lista.append({'cargo': i['nome'], 'area': i['cargo'].area if i['cargo'] else '', 'termos': termos})
            uf = ufs[estado.get_selected()]
            self.perfil = dict(
                cargos=lista, nivel=list(NIVEIS)[nivel.get_selected()],
                uf=uf, cidade=cidade.get_selected_item().get_string() if uf and cidade.get_selected() > 0 else '',
                raioKm=list(RAIOS)[raio.get_selected()], remoto=remoto.get_active(),
                skills=separar(habilidades.get_text()), evitar=separar(evitar.get_text()))
            gravar(PERFIL, json.dumps(self.perfil, ensure_ascii=False, indent=2) + '\n')
            self.atualizar_cabecalho()
            dialogo.close()
            self.buscar()

        botao = Gtk.Button(label='Salvar e buscar', css_classes=['suggested-action'])
        botao.connect('clicked', salvar)
        cabecalho = Adw.HeaderBar()
        cabecalho.pack_end(botao)
        vista = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=Adw.Clamp(maximum_size=640, child=corpo),
                                                           hscrollbar_policy=Gtk.PolicyType.NEVER))
        vista.add_top_bar(cabecalho)
        dialogo.set_child(vista)
        dialogo.present(self.janela)
        entrada.grab_focus()
        return False  # GLib.idle_add: roda uma vez só

    # ── Tutorial: criar currículo ──────────────────────────────────

    def criar_curriculo(self):
        salvos = ler_json(DADOS_CV, {})
        lang = {'atual': 'pt' if 'pt' in salvos or not salvos else next(iter(salvos)), 'salvo': False}
        campos, exemplos = {}, {}  # chave -> Adw.EntryRow ou Gtk.TextBuffer; chave -> Gtk.Label

        def coletar():
            return {k: w.get_text() if isinstance(w, Adw.EntryRow) else w.get_text(w.get_start_iter(), w.get_end_iter(), False)
                    for k, w in campos.items()}

        def preencher(d):
            for k, w in campos.items():
                w.set_text(d.get(k, ''))

        def pagina(titulo, dicas, *partes):
            caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=24,
                            margin_start=24, margin_end=24)
            caixa.append(rotulo(titulo, 'title-2'))
            if dicas:
                caixa.append(cartao_dicas(dicas))
            for parte in partes:
                caixa.append(parte)
            return Gtk.ScrolledWindow(child=Adw.Clamp(maximum_size=680, child=caixa), hscrollbar_policy=Gtk.PolicyType.NEVER)

        pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        idioma = Adw.ToggleGroup(halign=Gtk.Align.START)
        for codigo, nome in guia.IDIOMAS.items():
            idioma.add(Adw.Toggle(name=codigo, label=nome))
        dica_idioma = rotulo('', 'dim-label', wrap=True)
        pilha.add_named(pagina('Como montar seu currículo', guia.REGRAS,
                               rotulo('As dicas são do guia de currículo do r/brdev. Cada passo traz as regras e um exemplo; '
                                      'no fim, o app confere tudo e salva o currículo em Markdown.', wrap=True),
                               rotulo('Idioma do currículo', 'heading', margin_top=8), idioma, dica_idioma), 'inicio')

        cabecalho_cv = Adw.PreferencesGroup()
        for chave, titulo in guia.CABECALHO:
            campos[chave] = Adw.EntryRow(title=titulo)
            cabecalho_cv.add(campos[chave])
        primeiro, *passos = guia.PASSOS
        pilha.add_named(pagina(primeiro['titulo'], primeiro['dicas'], cabecalho_cv), primeiro['chave'])

        dica_verbos = rotulo('', 'dim-label', wrap=True)
        for passo in passos:
            chave = passo['chave']
            texto = campos[chave] = Gtk.TextBuffer()
            caixa_texto = Gtk.TextView(buffer=texto, wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, css_classes=['campo'],
                                       top_margin=12, bottom_margin=12, left_margin=12, right_margin=12)
            caixa_texto.update_property([Gtk.AccessibleProperty.LABEL], [passo['titulo']])
            usar = Gtk.Button(label='Usar o exemplo', css_classes=['flat'])
            usar.connect('clicked', lambda _b, t=texto, k=chave: t.set_text(exemplos[k].get_label()))
            texto.connect('changed', lambda t, b=usar: b.set_sensitive(t.get_char_count() == 0))
            topo = Gtk.Box(margin_top=6)
            topo.append(rotulo('Exemplo', 'heading', hexpand=True))
            topo.append(usar)
            exemplos[chave] = rotulo('', 'dim-label', 'monospace', wrap=True, selectable=True)
            extras = [dica_verbos] if chave == 'experiencia' else []
            pilha.add_named(pagina(passo['titulo'], passo['dicas'], *extras,
                                   Gtk.ScrolledWindow(child=caixa_texto, css_classes=['card'],
                                                      min_content_height=90 if chave == 'objetivo' else 220),
                                   topo, exemplos[chave]), chave)

        checagem = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE)
        previa = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, css_classes=['campo'],
                              top_margin=12, bottom_margin=12, left_margin=12, right_margin=12)
        pilha.add_named(pagina('Revisão', [], rotulo(guia.REVISAO, wrap=True), checagem,
                               rotulo('Como vai ficar', 'heading', margin_top=8),
                               Gtk.ScrolledWindow(child=previa, css_classes=['card'], min_content_height=280),
                               rotulo('Bônus: LinkedIn', 'heading', margin_top=8), cartao_dicas(guia.LINKEDIN)), 'revisao')

        def atualizar_idioma():
            atual = lang['atual']
            for chave, exemplo in exemplos.items():
                exemplo.set_label(next(p['exemplo'][atual] for p in passos if p['chave'] == chave))
            dica_idioma.set_label(guia.DICAS_IDIOMA[atual])
            dica_verbos.set_label(guia.DICAS_IDIOMA[atual])
            dica_verbos.set_visible(atual != 'pt')

        banner = Adw.Banner()

        def trocou_idioma(*_):
            novo, velho = idioma.get_active_name(), lang['atual']
            if novo == velho:
                return
            salvos[velho] = coletar()
            if novo in salvos:
                preencher(salvos[novo])
                banner.set_revealed(False)
            elif any(salvos[velho].values()):
                preencher(guia.traduzir_dados(salvos[velho], velho, novo))
                banner.set_title(f'Copiado da versão em {guia.IDIOMAS[velho]}. Títulos, meses, formação e idiomas já '
                                 'foram traduzidos; o resto, traduza você.')
                banner.set_revealed(True)
            lang['atual'] = novo
            atualizar_idioma()

        def revisar():
            md = guia.montar(coletar(), lang['atual'])
            checagem.remove_all()
            for ok, mensagem in guia.revisar(md, lang['atual']):
                linha = Adw.ActionRow(title=mensagem, use_markup=False)
                linha.add_prefix(Gtk.Image(icon_name='emblem-ok-symbolic' if ok else 'dialog-warning-symbolic',
                                           css_classes=['success' if ok else 'warning']))
                checagem.append(linha)
            previa.get_buffer().set_text(md)
            return md

        nomes = [pilha.get_page(p).get_name() for p in pilha]
        titulo = Adw.WindowTitle(title='Criar currículo')
        voltar = Gtk.Button(label='Voltar')
        proximo = Gtk.Button(label='Próximo', css_classes=['suggested-action'])
        posicao = {'i': 0}

        def ir(i):
            posicao['i'] = i
            if nomes[i] == 'revisao':
                revisar()
            pilha.set_visible_child_name(nomes[i])
            titulo.set_subtitle(f'Passo {i} de {len(nomes) - 1}' if i else 'Antes de começar')
            voltar.set_sensitive(i > 0)
            proximo.set_label('Salvar' if nomes[i] == 'revisao' else 'Próximo')

        dialogo = Adw.Dialog(title='Criar currículo', content_width=760, content_height=760)

        def salvar():
            md = revisar()
            salvos[lang['atual']] = coletar()
            gravar(DADOS_CV, json.dumps(salvos, ensure_ascii=False, indent=2))
            destino = PASTA / f"curriculo-{lang['atual']}.md"
            gravar(destino, md)
            lang['salvo'] = True
            dialogo.close()
            aviso = Adw.Toast(title=f'Currículo salvo em {destino.name}', button_label='Abrir', timeout=6)
            aviso.connect('button-clicked', lambda *_: self.abrir_arquivo(destino))
            self.toasts.add_toast(aviso)

        def rascunho(*_):  # fechou no meio: guarda o que foi digitado para a próxima vez
            if not lang['salvo']:
                salvos[lang['atual']] = coletar()
                gravar(DADOS_CV, json.dumps(salvos, ensure_ascii=False, indent=2))

        voltar.connect('clicked', lambda *_: ir(posicao['i'] - 1))
        proximo.connect('clicked', lambda *_: salvar() if nomes[posicao['i']] == 'revisao' else ir(posicao['i'] + 1))
        dialogo.connect('closed', rascunho)

        if salvos:
            preencher(salvos[lang['atual']])
        elif self.perfil and self.perfil.get('uf'):
            p = self.perfil
            campos['cidade'].set_text(f"{p['cidade']}, {p['uf']}" if p.get('cidade') else p['uf'])
        idioma.set_active_name(lang['atual'])
        idioma.connect('notify::active-name', trocou_idioma)
        atualizar_idioma()
        ir(0)

        rodape = Gtk.Box(spacing=12, margin_top=10, margin_bottom=10, margin_start=18, margin_end=18)
        rodape.append(voltar)
        rodape.append(Gtk.Box(hexpand=True))
        rodape.append(proximo)
        vista = Adw.ToolbarView(content=pilha)
        vista.add_top_bar(Adw.HeaderBar(title_widget=titulo))
        vista.add_top_bar(banner)
        vista.add_bottom_bar(rodape)
        dialogo.set_child(vista)
        dialogo.present(self.janela)

    def sobre(self):
        sobre = Adw.AboutDialog(application_name=NOME, application_icon='garimpo', version=VERSAO,
                                license_type=Gtk.License.MIT_X11, website=SITE, issue_url=f'{SITE}/issues',
                                comments='Peneira vagas de qualquer área, adapta o currículo a cada vaga e ensina a montar '
                                         'um. Tudo roda no seu computador, sem IA: só listas de palavras e regras.')
        sobre.add_acknowledgement_section('Fontes', [f'Guia de currículo do r/brdev {guia.FONTE}',
                                                     'Municípios do IBGE via kelvins/municipios-brasileiros (MIT) '
                                                     'https://github.com/kelvins/municipios-brasileiros'])
        sobre.present(self.janela)

    # ── Currículo adaptado à vaga ──────────────────────────────────

    def cv_para(self, lang):
        """O currículo escolhido na mão, senão o do idioma da vaga, senão o em português."""
        if self.cv_escolhido:
            return self.cv_escolhido
        return next((PASTA / n for n in (f'curriculo-{lang}.md', 'curriculo-pt.md', 'cv.md') if (PASTA / n).exists()), None)

    def adaptar(self, *_):
        v = self.vaga
        lang = guia.idioma(f"{v['titulo']} {v['descricao']}")
        escolha = {'cv': self.cv_para(lang)}
        linha_cv = Adw.ActionRow(title='Currículo', subtitle=str(escolha['cv'] or 'Nenhum. Crie em Menu › Criar currículo.'),
                                 use_markup=False)
        trocar = Gtk.Button(label='Escolher…', valign=Gtk.Align.CENTER, css_classes=['flat'])
        trocar.connect('clicked', lambda *_: self.escolher_cv(linha_cv, escolha))
        linha_cv.add_suffix(trocar)
        grupo = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE)
        grupo.append(linha_cv)

        texto = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=12, bottom_margin=12,
                             left_margin=12, right_margin=12, css_classes=['campo'])
        texto.update_property([Gtk.AccessibleProperty.LABEL], ['Descrição da vaga'])
        texto.get_buffer().set_text(v['descricao'] or 'Baixando a descrição da página da vaga…')
        if not v['descricao']:  # LinkedIn e Programathor não trazem descrição: tenta a página
            threading.Thread(target=self.baixar_descricao, args=(v['url'], texto.get_buffer()), daemon=True).start()

        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=6, margin_bottom=18,
                        margin_start=18, margin_end=18)
        corpo.append(grupo)
        if lang in IDIOMA_DA_VAGA and not (escolha['cv'] and escolha['cv'].name == f'curriculo-{lang}.md'):
            corpo.append(rotulo(f'A vaga parece estar em {IDIOMA_DA_VAGA[lang]} e você não tem currículo nesse idioma. '
                                'Crie a versão em Menu › Criar currículo.', 'warning', wrap=True))
        corpo.append(rotulo('Descrição da vaga', 'heading', margin_top=8))
        corpo.append(rotulo('Confira o texto. Se estiver vazio ou incompleto, cole a descrição aqui.', 'dim-label', 'caption'))
        corpo.append(Gtk.ScrolledWindow(child=texto, vexpand=True, css_classes=['card']))

        dialogo = Adw.Dialog(title='Adaptar currículo', content_width=720, content_height=620)
        gerar = Gtk.Button(label='Gerar', css_classes=['suggested-action'])
        gerar.connect('clicked', lambda *_: self.gerar(v, texto.get_buffer(), dialogo, escolha['cv']))
        cabecalho = Adw.HeaderBar()
        cabecalho.pack_end(gerar)
        vista = Adw.ToolbarView(content=corpo)
        vista.add_top_bar(cabecalho)
        dialogo.set_child(vista)
        dialogo.present(self.janela)

    def baixar_descricao(self, url, buffer):
        try:
            texto = curriculo.ler_vaga(url)
        except (OSError, ValueError):  # sem rede, 4xx/5xx, URL estranha
            texto = ''
        GLib.idle_add(buffer.set_text, texto)

    def escolher_cv(self, linha_cv, escolha):
        filtro = Gtk.FileFilter(name='Markdown ou texto')
        filtro.add_suffix('md')
        filtro.add_suffix('txt')
        filtros = Gio.ListStore.new(Gtk.FileFilter)
        filtros.append(filtro)

        def escolhido(dialogo, resultado):
            try:
                self.cv_escolhido = escolha['cv'] = Path(dialogo.open_finish(resultado).get_path())
            except GLib.Error:
                return  # cancelado
            linha_cv.set_subtitle(str(escolha['cv']))

        Gtk.FileDialog(title='Escolha o currículo', filters=filtros).open(self.janela, None, escolhido)

    def gerar(self, v, buffer, dialogo, cv):
        descricao = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)
        if not cv:
            return self.alerta('Falta o currículo', 'Use "Escolher…" para indicar o arquivo .md ou .txt, '
                                                    'ou crie um em Menu › Criar currículo.')
        if not descricao.strip():
            return self.alerta('Falta a descrição', 'Cole a descrição da vaga na caixa de texto.')
        novo, relatorio = curriculo.adaptar(cv.read_text(encoding='utf-8'), descricao)
        avisos = [mensagem for ok, mensagem in guia.revisar(novo, guia.idioma(novo)) if not ok]
        if avisos:
            relatorio += '\n\nPelo guia de currículo:\n' + '\n'.join(f'• {a}' for a in avisos)
        nome = re.sub(r'[^a-z0-9]+', '-', norm(f"{v['empresa']} {v['titulo']}")).strip('-')[:60]
        saida = PASTA / 'curriculos' / f'cv-{nome}.md'
        saida.parent.mkdir(mode=0o700, exist_ok=True)  # os nomes dos arquivos dizem onde você se candidata
        gravar(saida, novo)
        dialogo.close()

        pronto = Adw.AlertDialog(heading='Currículo adaptado', body=f'Salvo em curriculos/{saida.name}')
        pronto.set_extra_child(rotulo(relatorio, 'body', wrap=True, selectable=True))
        pronto.add_response('fechar', 'Fechar')
        pronto.add_response('abrir', 'Abrir arquivo')
        pronto.set_response_appearance('abrir', Adw.ResponseAppearance.SUGGESTED)
        pronto.connect('response', lambda _d, r: r == 'abrir' and self.abrir_arquivo(saida))
        pronto.present(self.janela)


if __name__ == '__main__':
    os.chdir(PASTA)  # o Windows procura o 'node' na pasta atual antes do PATH: a atual passa a ser a do app (CWE-427)
    GarimpoVagas().run()
