---
name: esocial
description: Use when o usuário fala de eSocial, DAE, guia, folha, salário, 13º ou férias de empregada doméstica, babá, cuidador ou caseiro.
---

# App eSocial Doméstico

O usuário instalou este app. A página **eSocial Doméstico** mostra guias, salário e férias (fica direto no menu; ache o link com `listar_paginas`).

## Ler ou atualizar o eSocial

Rode e siga o `state` da resposta:

    /opt/hermes/.venv/bin/python /data/home/plugins/app-esocial-domestico/read_portal.py

- `no_browser`: chame `conectar_navegador`, mande o código e os passos, espere ele dizer que conectou e rode de novo.
- `login`: a aba do eSocial já está aberta no Chrome dele. Peça para entrar com o gov.br ali e avisar. Depois rode de novo. Nunca peça CPF nem senha, não preencha o login e não tente em outro navegador: o gov.br recusa.
- `reading`: diga quanto falta (`done` de `total`) e rode de novo. Peça para não fechar a aba.
- `ready`: mande o link da página e o que está em aberto. Se `missing` não estiver vazio, diga em linguagem simples o que não veio.
- `failed`: a leitura anterior continua valendo. Tente mais uma vez; se repetir, diga que não conseguiu ler agora.

O eSocial é lento: a primeira leitura passa por todos os anos e pode levar vários minutos. Avise antes de começar.

## Responder

- Chame `esocial_data`. `checked_by_user` são as guias que a pessoa marcou como “Já conferi” na página: não cobre essas de novo. `read_at` é a data da leitura; diga essa data ao falar de guia, folha ou férias.
- `paid` é a baixa da Receita. `bank_paid` é uma saída de mesmo valor achada nas contas: prova que o dinheiro saiu, não que a Receita deu baixa, que pode demorar alguns dias.
- Guia com `paid` zero e vencimento futuro não é atraso.
- Todo dia o app procura pagamentos no banco. Guias, folha e férias só mudam com uma leitura nova.

## Limites

- Você só lê. Fechar folha, emitir guia, programar férias ou mudar salário: só com um pedido claro para aquele ato, depois de mostrar exatamente o que será enviado e receber o ok. Fechar a folha tem efeito fiscal.
- Pagamento segue a habilidade `pagamentos`. Nunca pague pelo navegador.
- Dúvida de lei ou dívida antiga: explique o que os dados mostram e recomende um contador.
