TIPOS_PADRAO = (
    {
        "codigo": "servidor",
        "nome": "Servidor",
        "descricao": "Preenche e acompanha a própria declaração de quitação.",
        "declara_quitacao": True,
        "confere_campus": False,
        "confere_todos_campi": False,
        "gerencia_cadastros": False,
        "gerencia_usuarios": False,
    },
    {
        "codigo": "gp_campus",
        "nome": "Gestão de Pessoas do campus",
        "descricao": "Confere declarações e gerencia cadastros do próprio campus.",
        "declara_quitacao": True,
        "confere_campus": True,
        "confere_todos_campi": False,
        "gerencia_cadastros": True,
        "gerencia_usuarios": True,
    },
    {
        "codigo": "gp_reitoria",
        "nome": "Gestão de Pessoas da Reitoria",
        "descricao": "Por padrão vê a Reitoria; pode selecionar outros campi.",
        "declara_quitacao": True,
        "confere_campus": True,
        "confere_todos_campi": True,
        "gerencia_cadastros": True,
        "gerencia_usuarios": True,
    },
    {
        "codigo": "administrador",
        "nome": "Administrador",
        "descricao": "Acesso completo ao sistema, inclusive tipos de usuário.",
        "declara_quitacao": True,
        "confere_campus": True,
        "confere_todos_campi": True,
        "gerencia_cadastros": True,
        "gerencia_usuarios": True,
    },
)


def garantir_tipos_padrao():
    from contas.models import TipoUsuario

    for dados in TIPOS_PADRAO:
        TipoUsuario.objects.update_or_create(
            codigo=dados["codigo"],
            defaults={**dados, "sistema": True, "ativo": True},
        )
