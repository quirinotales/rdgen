#!/usr/bin/env python3
"""Somos STI Acesso Remoto - emulador local do servidor do rdgen.

Os workflows originais do rdgen conversam com o servidor do gerador para tres coisas:
baixar o icone e o logo (GET /get_png), avisar o andamento (POST /updategh, /cleanzip) e
devolver os instaladores (POST /save_custom_client).

Este script responde a essas chamadas em 127.0.0.1, dentro da propria maquina do GitHub Actions:
entrega os PNG da pasta de marca e responde "ok" ao resto. Assim os workflows originais rodam
sem alteracao de logica e sem nenhum servidor exposto na internet. Os instaladores sao
publicados depois, por uma etapa propria, como release do repositorio.

Uso: emulador.py <pasta-da-marca> [porta]
"""
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PASTA = os.path.abspath(sys.argv[1])
PORTA = int(sys.argv[2]) if len(sys.argv) > 2 else 8000


class Emulador(BaseHTTPRequestHandler):
    def _responde(self, codigo, corpo=b'{"status":"ok"}', tipo='application/json'):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == '/get_png':
            # So o nome do arquivo, sem pasta: nada fora da pasta de marca pode ser lido.
            nome = os.path.basename(parse_qs(url.query).get('filename', [''])[0])
            caminho = os.path.join(PASTA, nome)
            if nome.lower().endswith('.png') and os.path.isfile(caminho):
                with open(caminho, 'rb') as f:
                    return self._responde(200, f.read(), 'image/png')
            return self._responde(404, b'{"erro":"imagem nao encontrada"}')
        self._responde(200)

    def do_POST(self):
        # Le e descarta o corpo (inclusive o envio dos instaladores) e confirma.
        restante = int(self.headers.get('Content-Length') or 0)
        while restante > 0:
            lido = self.rfile.read(min(restante, 1 << 20))
            if not lido:
                break
            restante -= len(lido)
        self._responde(200)

    def log_message(self, formato, *args):
        sys.stderr.write('emulador: ' + (formato % args) + '\n')


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', PORTA), Emulador).serve_forever()
