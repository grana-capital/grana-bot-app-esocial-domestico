"""eSocial Doméstico app. The scripts in this folder are run by the skill and by the app's routines."""
from pathlib import Path


def register(ctx):
    ctx.register_skill("esocial", Path(__file__).parent / "skills" / "esocial" / "SKILL.md",
                       "Use quando o usuário fala de eSocial, DAE, guia, folha, salário, 13º ou férias de empregada "
                       "doméstica, babá, cuidador ou caseiro.")
