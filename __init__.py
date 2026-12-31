"""eSocial Doméstico app. The scripts in this folder are run by the skill and by the app's routines."""
import json
from pathlib import Path

import grana_kit

APP = grana_kit.app(__file__)


def _data(args, **kw) -> str:
    """What the page shows, plus the bills the person marked there as checked."""
    try:
        d = json.loads((APP.shared / "data.json").read_text("utf-8"))
    except FileNotFoundError:
        d = {"read_at": None}
    try:
        d["checked_by_user"] = sorted(APP.saved().get("conferidas") or {})
    except (RuntimeError, OSError):
        d["checked_by_user"] = None      # unknown, not none
    return json.dumps(d, ensure_ascii=False)


def register(ctx):
    ctx.register_skill("esocial", Path(__file__).parent / "skills" / "esocial" / "SKILL.md",
                       "Use quando o usuário fala de eSocial, DAE, guia, folha, salário, 13º ou férias de empregada "
                       "doméstica, babá, cuidador ou caseiro.")
    ctx.register_tool(name="esocial_data", toolset="esocial", handler=_data, emoji="🏠", schema={
        "name": "esocial_data", "parameters": {"type": "object", "properties": {}},
        "description": "Guias, folha, salário e férias da última leitura do eSocial, e as guias que a pessoa marcou como conferidas na página."})
