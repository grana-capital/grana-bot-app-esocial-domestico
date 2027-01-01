"""eSocial Doméstico app. The scripts in this folder are run by the skill and by the app's routines."""
import json

import grana_kit
from hermes_sdk import Plugin

plugin = Plugin()
APP = grana_kit.app(__file__, plugin)


@plugin.tool(toolset="esocial", emoji="🏠")
@APP.answers
def esocial_data() -> dict:
    """Guias, folha, salário e férias da última leitura do eSocial, e as guias que a pessoa marcou como conferidas na página."""
    try:
        d = json.loads((APP.shared / "data.json").read_text("utf-8"))
    except FileNotFoundError:
        d = {"read_at": None}
    try:
        d["checked_by_user"] = sorted(APP.saved().get("conferidas") or {})
    except (RuntimeError, OSError):
        d["checked_by_user"] = None      # unknown, not none
    return d
