#!/usr/bin/env python3
"""Somos STI Acesso Remoto - ajustes visuais no cliente RustDesk.

Insere, na coluna da esquerda da tela inicial (onde aparecem o ID e a senha),
dois botoes de atendimento da STI: WhatsApp e Abrir chamado (leva ao site).
Roda sobre o codigo-fonte ja baixado do RustDesk. Uso: patch_visual.py <raiz-do-rustdesk>
"""
import sys, pathlib

RAIZ = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
alvo = RAIZ / 'flutter/lib/desktop/pages/desktop_home_page.dart'
txt = alvo.read_text(encoding='utf-8')

if 'buildStiAtendimento' in txt:
    print('patch_visual: ja aplicado, nada a fazer'); sys.exit(0)

# 1) insere a chamada do widget logo apos buildTip(context),
anc = '      buildTip(context),\n'
if txt.count(anc) != 1:
    sys.exit(f'patch_visual: ancora buildTip nao encontrada de forma unica ({txt.count(anc)})')
txt = txt.replace(anc, anc + '      buildStiAtendimento(context),\n')

# 2) define o widget antes de buildLeftPane
metodo = r'''  Widget buildStiAtendimento(BuildContext context) {
    Widget botao(IconData ic, String texto, String url, Color cor) {
      return Expanded(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 3),
          child: ElevatedButton.icon(
            style: ElevatedButton.styleFrom(
              backgroundColor: cor,
              foregroundColor: Colors.white,
              elevation: 0,
              padding: const EdgeInsets.symmetric(vertical: 10),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8)),
            ),
            onPressed: () => launchUrl(Uri.parse(url)),
            icon: Icon(ic, size: 15),
            label: Text(texto, style: const TextStyle(fontSize: 11)),
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.fromLTRB(10, 2, 10, 6),
      child: Row(children: [
        botao(Icons.chat_bubble, 'WhatsApp',
            'https://wa.me/5521997650191', const Color(0xFF25D366)),
        botao(Icons.support_agent, 'Chamado',
            'https://www.somossti.com.br', const Color(0xFF157591)),
      ]),
    );
  }

'''
anc2 = '  Widget buildLeftPane(BuildContext context) {\n'
if txt.count(anc2) != 1:
    sys.exit('patch_visual: ancora buildLeftPane nao encontrada de forma unica')
txt = txt.replace(anc2, metodo + anc2)

alvo.write_text(txt, encoding='utf-8')
print('patch_visual: botoes de atendimento inseridos')

# ---------------------------------------------------------------------------
# 3) Exclusao automatica no Windows Defender durante a instalacao.
#    A instalacao ja roda como administrador e ja libera o firewall; aqui so
#    adicionamos a pasta do programa as excecoes do Defender, para o antivirus
#    padrao do Windows nao mandar o programa para a quarentena no cliente.
win = RAIZ / 'flutter/../src/platform/windows.rs'
win = (RAIZ / 'src/platform/windows.rs')
wtxt = win.read_text(encoding='utf-8')
marca = 'Add-MpPreference -ExclusionPath'
if marca not in wtxt:
    anc = '    netsh advfirewall firewall add rule name=\\"{app_name} Service\\" dir=in action=allow program=\\"{exe}\\" enable=yes\n'
    if wtxt.count(anc) != 1:
        sys.exit(f'patch_visual: ancora do firewall nao encontrada de forma unica ({wtxt.count(anc)})')
    linha = '    powershell -NonInteractive -NoProfile -Command \\"try {{ Add-MpPreference -ExclusionPath (Split-Path -Parent \'{exe}\') -ErrorAction SilentlyContinue }} catch {{}}\\"\n'
    wtxt = wtxt.replace(anc, anc + linha)
    win.write_text(wtxt, encoding='utf-8')
    print('patch_visual: excecao do Defender adicionada ao instalador')
else:
    print('patch_visual: excecao do Defender ja presente')
