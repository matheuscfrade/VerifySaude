from .models import RubricaFolha
from .rubricas import RUBRICA_PER_CAPITA, RUBRICAS_REMUNERATORIAS


def semear_rubricas_oficiais() -> int:
    """Cria ou atualiza a lista institucional sem apagar rúbricas extras."""
    n = 0
    for codigo, nome in RUBRICAS_REMUNERATORIAS.items():
        _, criada = RubricaFolha.objects.update_or_create(
            codigo=codigo,
            defaults={"nome": nome, "papel": RubricaFolha.REMUNERATORIA, "oficial": True},
        )
        n += int(criada)
    _, criada = RubricaFolha.objects.update_or_create(
        codigo=RUBRICA_PER_CAPITA,
        defaults={
            "nome": "PER CAPITA - SAUDE SUPLEMENTAR",
            "papel": RubricaFolha.PER_CAPITA,
            "oficial": True,
        },
    )
    n += int(criada)
    return n


def classificacao_ativa() -> tuple[set[str], set[str]]:
    remuneratorias: set[str] = set()
    per_capita: set[str] = set()
    for item in RubricaFolha.objects.filter(ativo=True).only("codigo", "papel"):
        if item.papel == RubricaFolha.PER_CAPITA:
            per_capita.add(item.codigo)
        else:
            remuneratorias.add(item.codigo)
    if not remuneratorias:
        from .rubricas import CODIGOS_REMUNERATORIOS, RUBRICA_PER_CAPITA as COD_PC

        return set(CODIGOS_REMUNERATORIOS), {COD_PC}
    if not per_capita:
        per_capita.add(RUBRICA_PER_CAPITA)
    return remuneratorias, per_capita
