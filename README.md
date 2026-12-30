# eSocial Doméstico, app do Grana Bot

Lê o eSocial de quem tem empregado em casa, confere no banco se a guia foi paga e avisa no dia do vencimento. Só leitura.

## Pastas
- `app.json`: o que o app é, o que acessa e as perguntas da instalação.
- `icone.svg`: ícone do menu e do catálogo.
- `plugin/`: plugin do Hermes (`plugin.yaml`, `register(ctx)`, skills e código). Roda na máquina do usuário.
- `paginas/`: páginas que aparecem no menu.
- `testes/`: não vão para a máquina.

## Publicar uma versão
1. Mude `versao` no `app.json` e `version` no `plugin/plugin.yaml` (as duas iguais).
2. Testes verdes e commit na `main`.
3. No `grana-bot`, troque o `commit` deste app em `catalogo.json`. É esse commit fixo que chega ao usuário.

Quem pode ver o app também se define lá, em `so_para`. Nada de segredo nem de dado de pessoa neste repositório.

## Testes
    python3 testes/test_esocial.py    # sem rede, com leitura fictícia
