---
name: esocial
description: Use when o usuário fala de eSocial, DAE, guia, folha, salário, 13º ou férias de empregada doméstica, babá, cuidador ou caseiro.
---

# App eSocial Doméstico

O usuário instalou este app. A página **eSocial Doméstico** mostra guias, salário e férias (fica direto no menu; ache o link com `listar_paginas`).

## Ler ou atualizar o eSocial

Rode e siga o `estado` da resposta:

    /opt/hermes/.venv/bin/python /data/home/plugins/app-esocial-domestico/ler_portal.py

- `sem_navegador`: chame `conectar_navegador`, mande o código e os passos, espere ele dizer que conectou e rode de novo.
- `login`: a aba do eSocial já está aberta no Chrome dele. Peça para entrar com o gov.br ali e avisar. Depois rode de novo. Nunca peça CPF nem senha, não preencha o login e não tente em outro navegador: o gov.br recusa.
- `lendo`: diga quanto falta (`feitos` de `total`) e rode de novo. Peça para não fechar a aba.
- `pronto`: mande o link da página e o que está em aberto. Se `faltas` não estiver vazio, diga em linguagem simples o que não veio.
- `falhou`: a leitura anterior continua valendo. Tente mais uma vez; se repetir, diga que não conseguiu ler agora.

O eSocial é lento: a primeira leitura passa por todos os anos e pode levar vários minutos. Avise antes de começar.

## Responder

- Leia `/data/home/exportar/apps/esocial-domestico/dados.json`. `lido_em` é a data da leitura; diga essa data ao falar de guia, folha ou férias.
- `pago` é a baixa da Receita. `pago_banco` é uma saída de mesmo valor achada nas contas: prova que o dinheiro saiu, não que a Receita deu baixa, que pode demorar alguns dias.
- Guia com `pago` zero e vencimento futuro não é atraso.
- Todo dia o app procura pagamentos no banco. Guias, folha e férias só mudam com uma leitura nova.

## Limites

- Você só lê. Fechar folha, emitir guia, programar férias ou mudar salário: só com um pedido claro para aquele ato, depois de mostrar exatamente o que será enviado e receber o ok. Fechar a folha tem efeito fiscal.
- Pagamento segue a habilidade `pagamentos`. Nunca pague pelo navegador.
- Dúvida de lei ou dívida antiga: explique o que os dados mostram e recomende um contador.
