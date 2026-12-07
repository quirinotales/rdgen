#!/usr/bin/env python3
"""Somos STI Acesso Remoto - gera os workflows da STI a partir dos workflows originais do rdgen.

Os workflows originais (generator-*.yml) so funcionam com o servidor web do rdgen no ar e com um
token do GitHub. Este script cria copias "sti-*.yml" que fazem a mesma compilacao sem servidor:

  - a configuracao vem de sti/config/cliente.json (etapa "setup" propria);
  - icone, logo e avisos de andamento sao atendidos por sti/emulador.py em 127.0.0.1;
  - os instaladores viram uma release do repositorio;
  - a compilacao dispara quando sti/VERSAO muda (push no branch "sti"), sem token.

Os arquivos originais NAO sao alterados: da para usar "Sync fork" e depois rodar este script de
novo para refazer as copias. Cada troca abaixo precisa encontrar o seu texto; se o original mudar
e uma troca nao casar, o script para com erro em vez de gerar um workflow errado.

Uso: python3 sti/gerar_workflows.py            (a partir da raiz do repositorio)
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WF = RAIZ / '.github' / 'workflows'
CFG = json.loads((RAIZ / 'sti' / 'config' / 'cliente.json').read_text(encoding='utf-8'))
RUSTDESK = CFG['rustdesk']
ARQUIVO = CFG['build']['filename']

SENHA_ZIP = '${{ github.run_id }}-sti'          # o zip nunca sai da execucao: a senha so precisa ser a mesma nos jobs
EMULADOR = 'http://127.0.0.1:8000'
AVISO = ('# ARQUIVO GERADO por sti/gerar_workflows.py a partir de {origem}.\n'
         '# Nao edite aqui: altere o script (ou a configuracao em sti/config/) e gere de novo.\n')


class Erro(Exception):
    pass


def trocar(texto, antigo, novo, onde, minimo=1):
    n = texto.count(antigo)
    if n < minimo:
        raise Erro(f'{onde}: esperava encontrar {minimo}+ vez(es) e achei {n}: {antigo[:70]!r}')
    return texto.replace(antigo, novo)


def trocar_regex(texto, padrao, novo, onde):
    resultado, n = re.subn(padrao, lambda _m: novo, texto, count=1, flags=re.S | re.M)
    if n != 1:
        raise Erro(f'{onde}: o trecho nao foi encontrado: {padrao[:70]!r}')
    return resultado


def comuns(texto, onde):
    """Trocas que valem para qualquer workflow derivado."""
    texto = trocar(texto, '${{ secrets.ZIP_PASSWORD }}', SENHA_ZIP, onde)
    texto = trocar(texto, '${{ secrets.GENURL }}', EMULADOR, onde)
    return texto


SETUP_STI = '''  setup:
    name: "STI: prepara a configuração"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - name: Empacota sti/config/cliente.json
        shell: bash
        run: |
          pip install pyzipper
          python3 sti/empacotar.py sti/config/cliente.json secrets.zip "''' + SENHA_ZIP + '''"
      - uses: actions/upload-artifact@v7
        with:
          name: encrypted-secrets-zip
          path: secrets.zip
          retention-days: 1
'''

GATILHO_STI = '''on:
  push:
    branches:
      - sti
    paths:
      - sti/VERSAO
  workflow_dispatch:

'''

EMULADOR_WINDOWS = '''      - name: "STI: liga o emulador do gerador"
        shell: pwsh
        run: |
          # Guarda a pasta sti/ fora da area de trabalho (o checkout do RustDesk apaga tudo depois)
          # e liga o emulador, que entrega o icone e o logo e responde aos avisos de andamento.
          $destino = Join-Path $env:RUNNER_TEMP 'sti'
          Copy-Item -Recurse -Force ./sti $destino
          foreach ($f in 'icon.png','logo.png') { if (-not (Test-Path "$destino\\marca\\$f")) { throw "falta sti/marca/$f no repositorio" } }
          $python = (Get-Command python).Source
          Write-Host "Python: $python"
          # No Windows o GitHub encerra, ao fim de cada etapa, tudo o que a etapa iniciou.
          # Criado pelo servico WMI, o emulador fica fora disso e segue no ar ate o fim do job.
          $linha = "cmd.exe /c `"`"$python`" -u `"$destino\\emulador.py`" `"$destino\\marca`" > `"$destino\\emulador.log`" 2>&1`""
          $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $linha; CurrentDirectory = $destino }
          if ($r.ReturnValue -ne 0) { throw "nao foi possivel iniciar o emulador (codigo $($r.ReturnValue))" }
          Write-Host "Emulador iniciado (processo $($r.ProcessId))"
          $ok = $false
          for ($i = 0; $i -lt 30; $i++) {
            try {
              Invoke-WebRequest -UseBasicParsing -Uri "''' + EMULADOR + '''/get_png?filename=icon.png&uuid=sti" -OutFile "$destino\\teste-icone.png" -TimeoutSec 5
              $ok = $true; break
            } catch {
              Write-Host "tentativa $i : $($_.Exception.Message)"
              Start-Sleep -Seconds 1
            }
          }
          if (-not $ok) {
            Write-Host '--- saida do emulador ---'
            Get-Content "$destino\\emulador.log" -ErrorAction SilentlyContinue
            throw 'o emulador nao respondeu'
          }
          Write-Host "Emulador no ar; icone entregue ($((Get-Item "$destino\\teste-icone.png").Length) bytes)."

'''

PUBLICAR_WINDOWS = '''
      - name: "STI: guarda os instaladores na execução"
        uses: actions/upload-artifact@v7
        with:
          name: somos-sti-acesso-remoto-windows
          path: |
            ./SignOutput/''' + ARQUIVO + '''.exe
            ./SignOutput/''' + ARQUIVO + '''.msi
          if-no-files-found: error

      - name: "STI: publica a release"
        shell: bash
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          versao="$(tr -d ' \\r\\n' < "$RUNNER_TEMP/sti/VERSAO")"
          tag="sti-cliente-v$versao"
          cd SignOutput
          arquivos=("''' + ARQUIVO + '''.exe")
          [ -f "''' + ARQUIVO + '''.msi" ] && arquivos+=("''' + ARQUIVO + '''.msi")
          sha256sum "${arquivos[@]}" > SHA256SUMS-windows.txt
          cat SHA256SUMS-windows.txt
          if ! gh release view "$tag" --repo "$GITHUB_REPOSITORY" >/dev/null 2>&1; then
            gh release create "$tag" --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" \\
              --title "Somos STI Acesso Remoto $versao" \\
              --notes "Programa Somos STI Acesso Remoto (RustDesk ''' + RUSTDESK + ''' com a marca e o servidor da STI). Confira o SHA-256 antes de instalar."
          fi
          gh release upload "$tag" --repo "$GITHUB_REPOSITORY" --clobber "${arquivos[@]}" SHA256SUMS-windows.txt
'''


def gerar_topmost():
    origem = 'third-party-RustDeskTempTopMostWindow.yml'
    t = (WF / origem).read_text(encoding='utf-8')
    t = comuns(t, origem)
    (WF / 'sti-topmost.yml').write_text(AVISO.format(origem=origem) + t, encoding='utf-8')


PATCH_VISUAL_WINDOWS = '''      - name: "STI: visual do cliente (botoes de atendimento)"
        shell: pwsh
        run: |
          python "$env:RUNNER_TEMP\\sti\\patch_visual.py" .
'''


def gerar_windows():
    origem = 'generator-windows.yml'
    t = (WF / origem).read_text(encoding='utf-8')
    onde = origem

    # Nome e gatilho: push de sti/VERSAO em vez de disparo pelo servidor do rdgen.
    t = trocar_regex(t, r'^name: .*?\n(run-name: .*?\n)?', 'name: STI - cliente Windows\n', onde)
    t = trocar_regex(t, r'^on:\s*\n.*?(?=^env:)', GATILHO_STI, onde)

    # Sem entradas manuais: a versao do RustDesk vem da configuracao.
    t = trocar(t, '${{ inputs.version }}', RUSTDESK, onde)
    t = trocar(t, "${{ inputs.app_version != '' }}", 'false', onde)
    t = trocar(t, '${{ inputs.app_version }}', '', onde)
    t = trocar(t, '${{ inputs.upload-tag }}', '', onde)

    # A configuracao vem do repositorio, nao do servidor do gerador.
    t = trocar_regex(t, r'^  setup:\n.*?(?=^  [A-Za-z0-9_-]+:\n)', SETUP_STI + '\n', onde)
    t = trocar(t, 'uses: ./.github/workflows/third-party-RustDeskTempTopMostWindow.yml',
               'uses: ./.github/workflows/sti-topmost.yml', onde)
    t = comuns(t, onde)

    # O job de compilacao precisa poder criar a release.
    t = trocar(t, '''  build-for-windows-flutter:
    name: Build Windows
''', '''  build-for-windows-flutter:
    name: Build Windows
    permissions:
      contents: write
''', onde)

    # Liga o emulador logo depois de carregar a configuracao, no job de compilacao.
    ancora = '''      - name: Finalize and Cleanup zip/json
'''
    inicio_job = t.index('  build-for-windows-flutter:')
    pos = t.find(ancora, inicio_job)
    if pos < 0:
        raise Erro(f'{onde}: nao achei onde ligar o emulador')
    t = t[:pos] + EMULADOR_WINDOWS + t[pos:]

    # Aplica o visual da STI logo apos o checkout do codigo do RustDesk.
    ancora_visual = '''      - name: change appname to custom
'''
    iv = t.find(ancora_visual, inicio_job)
    if iv < 0:
        raise Erro(f'{onde}: nao achei onde aplicar o visual')
    t = t[:iv] + PATCH_VISUAL_WINDOWS + t[iv:]

    # Publica os instaladores no fim do job de compilacao (antes do job "cleanup").
    ancora_fim = '\n  cleanup:\n'
    if t.count(ancora_fim) != 1:
        raise Erro(f'{onde}: nao achei o fim do job de compilacao')
    t = t.replace(ancora_fim, PUBLICAR_WINDOWS + ancora_fim)

    sobras = [s for s in ('inputs.', 'secrets.GENURL', 'secrets.ZIP_PASSWORD') if s in t]
    if sobras:
        raise Erro(f'{onde}: ainda ha referencias que dependem do servidor do gerador: {sobras}')
    (WF / 'sti-windows.yml').write_text(AVISO.format(origem=origem) + t, encoding='utf-8')


TESTE_EMULADOR = '''# ARQUIVO GERADO por sti/gerar_workflows.py. Teste rapido do emulador no Windows (cerca de 1 minuto).
name: STI - teste do emulador
on:
  push:
    branches:
      - sti
    paths:
      - sti/emulador.py
      - sti/gerar_workflows.py
  workflow_dispatch:

jobs:
  emulador:
    runs-on: windows-2022
    steps:
      - uses: actions/checkout@v7
''' + EMULADOR_WINDOWS + '''      - name: Pede o logo e envia um arquivo, como o workflow de compilacao faz
        shell: pwsh
        run: |
          Invoke-WebRequest -Uri "''' + EMULADOR + '''/get_png?filename=logo.png&uuid=sti" -OutFile ./logo-teste.png
          Write-Host "logo: $((Get-Item ./logo-teste.png).Length) bytes"
      - name: Envio de arquivo pelo curl do bash
        shell: bash
        run: |
          head -c 2000000 /dev/urandom > grande.bin
          curl -i -X POST -H "Content-Type: multipart/form-data" -H "Authorization: Bearer " -F "file=@./grande.bin" -F "uuid=sti" ''' + EMULADOR + '''/save_custom_client | head -1
'''


def main():
    try:
        (WF / 'sti-teste-emulador.yml').write_text(TESTE_EMULADOR, encoding='utf-8')
        gerar_topmost()
        gerar_windows()
    except Erro as e:
        sys.exit(f'gerar_workflows: {e}')
    print('gerar_workflows: sti-topmost.yml e sti-windows.yml gerados '
          f'(RustDesk {RUSTDESK}, arquivo {ARQUIVO})')


if __name__ == '__main__':
    main()
