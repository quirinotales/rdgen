#!/usr/bin/env python3
"""Somos STI Acesso Remoto - empacota a configuracao para os workflows do rdgen.

Os workflows originais do rdgen recebem a configuracao como um zip cifrado com um arquivo
secrets.json, baixado do servidor do gerador. Aqui o mesmo zip e montado a partir de
sti/config/cliente.json, dentro do proprio GitHub Actions, sem servidor nenhum.

Uso: empacotar.py <cliente.json> <saida.zip> <senha>
"""
import base64
import json
import sys

import pyzipper


def main():
    origem, saida, senha = sys.argv[1:4]
    cfg = json.load(open(origem, encoding='utf-8'))
    # O RustDesk 1.5.3 recusa instalar quando o nome tem espaco ou acento (o nome entra em
    # scripts executados como administrador). Barra aqui, antes de gastar 50 minutos compilando.
    import re
    for campo, nome in (('build.appname', cfg['build'].get('appname', '')),
                        ('custom.app-name', cfg['custom'].get('app-name', ''))):
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*', nome):
            sys.exit(f'{campo} = "{nome}": use apenas letras, numeros, hifen e sublinhado, sem espacos.')
    segredos = dict(cfg['build'])
    # O programa le as opcoes (nome, travas de seguranca) de um JSON em base64.
    segredos['custom'] = base64.b64encode(
        json.dumps(cfg['custom'], ensure_ascii=False).encode('utf-8')).decode('ascii')
    vazios = [k for k in ('server', 'key', 'apiServer', 'appname', 'filename') if not segredos.get(k)]
    if vazios:
        sys.exit(f'empacotar: campos obrigatorios vazios em {origem}: {vazios}')
    if len(base64.b64decode(segredos['key'])) != 32:
        sys.exit('empacotar: a chave publica do servidor nao tem 32 bytes')
    with pyzipper.AESZipFile(saida, 'w', compression=pyzipper.ZIP_DEFLATED,
                             encryption=pyzipper.WZ_AES) as zf:
        zf.setpassword(senha.encode())
        zf.writestr('secrets.json', json.dumps(segredos, ensure_ascii=False))
    print(f'empacotar: {len(segredos)} campos em {saida} (RustDesk {cfg["rustdesk"]})')


if __name__ == '__main__':
    main()
