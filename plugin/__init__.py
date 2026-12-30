"""Plugin do app eSocial Doméstico. Os scripts desta pasta rodam pela habilidade e pelas rotinas do app."""
from pathlib import Path


def register(ctx):
    ctx.register_skill("esocial", Path(__file__).parent / "skills" / "esocial" / "SKILL.md",
                       "Use quando o usuário fala de eSocial, DAE, guia, folha, salário, 13º ou férias de empregada "
                       "doméstica, babá, cuidador ou caseiro.")
