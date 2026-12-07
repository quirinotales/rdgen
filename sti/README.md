# Somos STI Acesso Remoto - programa cliente

Este repositório é um fork do [rdgen](https://github.com/bryangerlach/rdgen), o gerador de clientes
RustDesk com marca própria. Aqui ele compila o programa **Somos STI Acesso Remoto** direto no
GitHub Actions, sem o servidor web do rdgen e sem token.

O servidor e o painel ficam em outro repositório: `quirinotales/somos-sti-acesso-remoto`.

## Como está organizado

| Onde | O que é |
|---|---|
| `sti/config/cliente.json` | Toda a configuração do programa: servidor, chave **pública**, painel, nome, cores e travas de segurança |
| `sti/marca/` | `icon.png` (ícone) e `logo.png` (logo da tela inicial) |
| `sti/VERSAO` | Número da versão da STI. Mudar este arquivo dispara a compilação |
| `sti/gerar_workflows.py` | Gera os workflows `sti-*.yml` a partir dos originais do rdgen |
| `sti/empacotar.py` | Entrega a configuração aos workflows no formato que eles esperam |
| `sti/emulador.py` | Responde, dentro da máquina do GitHub, às chamadas que iriam para o servidor do rdgen |
| `.github/workflows/sti-*.yml` | Workflows gerados (não edite à mão) |

Os arquivos originais do rdgen não são alterados e o branch `master` fica igual ao projeto de origem.
Tudo da STI está no branch **`sti`**.

## Gerar uma versão

```bash
git checkout sti
echo 2026.12.2 > sti/VERSAO        # sempre um número maior
git commit -am "Versão 2026.12.2" && git push origin sti
```

O GitHub Actions compila (30 a 45 minutos) e publica a release `sti-cliente-v2026.12.2` com o
instalador `.exe`, o `.msi` e o arquivo `SHA256SUMS-windows.txt`.

## Mudar a configuração

Edite `sti/config/cliente.json` (por exemplo, uma trava em `custom.override-settings`), aumente
`sti/VERSAO` e faça push. Nada ali é segredo: a chave é a pública do servidor.

## Receber atualizações do rdgen

1. No GitHub, **Sync fork** no branch `master`.
2. `git checkout sti && git merge master`
3. `python3 sti/gerar_workflows.py` — refaz os `sti-*.yml`. Se o projeto de origem tiver mudado um
   trecho de que dependemos, o script para e diz qual, em vez de gerar um workflow errado.

## Licença

O rdgen é GPL-3.0 e o RustDesk é AGPL-3.0. Este repositório precisa continuar público.

## Nome do programa

O nome (`appname` e `app-name` em `sti/config/cliente.json`) não pode ter espaço nem acento:
desde o RustDesk 1.5.3 o instalador recusa nomes assim, porque o nome entra em scripts que rodam
como administrador. Por isso o programa se chama `SomosSTI-AcessoRemoto`. O `sti/empacotar.py`
confere isso antes de compilar.
