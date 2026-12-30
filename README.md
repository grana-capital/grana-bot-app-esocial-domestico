# eSocial Doméstico, a Grana Bot app

Reads the eSocial of people who employ someone at home, checks the bank for the payment and warns on the due date. Read only.

This repository is a Hermes plugin. Grana Bot copies it, unchanged, to `plugins/app-esocial-domestico/` on the user's machine.

## Layout
- `plugin.yaml`, `__init__.py`, `skills/` and the code: the plugin. `version` lives only in `plugin.yaml`.
- `grana_app/`: what is specific to Grana Bot. `app.json` (manifest), `icon.svg` and `pages/` (shown in the menu).
- `tests/`

Structure and code are in English; everything the person reads, and the skills, are in Portuguese.
The person's data never lives here: it goes to `app-data/esocial-domestico/` (answers in `config.json`) and `exportar/apps/esocial-domestico/`.

## Releasing
1. Bump `version` in `plugin.yaml`.
2. Green tests, commit on `main`.
3. In `grana-bot`, change this app's `commit` in `catalogo.json`. That fixed commit is what reaches users.

Who can see the app is also set there (`so_para`). No secrets and no personal data in this repository.

## Tests
    python3 tests/test_esocial.py    # no network, made-up reading
