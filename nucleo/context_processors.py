from exercicios.services import obter_exercicio_corrente


def institucional(request):
    atual = obter_exercicio_corrente()
    return {
        "sistema_nome": "VerifySaúde",
        "sistema_orgao": "IFMG",
        "sistema_versao": "1.0.0",
        "exercicio_corrente": atual.ano if atual else "—",
    }
