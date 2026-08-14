from datetime import date

from .models import Exercicio


class ExercicioIndisponivel(Exception):
    pass


def sugerir_ano(hoje: date | None = None) -> int:
    """Sugestão de ano ao cadastrar: ano civil corrente menos um."""
    hoje = hoje or date.today()
    return hoje.year - 1


def obter_exercicio_corrente() -> Exercicio | None:
    return Exercicio.objects.filter(aberto=True).order_by("-ano").first()


def ano_exercicio_corrente(hoje: date | None = None):
    atual = obter_exercicio_corrente()
    if atual:
        return atual.ano
    return None


def obter_ou_abrir_exercicio(hoje: date | None = None) -> Exercicio:
    atual = obter_exercicio_corrente()
    if not atual:
        raise ExercicioIndisponivel(
            "Nenhum exercício está aberto. O administrador precisa abrir o período."
        )
    return atual


def abrir_exercicio(exercicio: Exercicio) -> Exercicio:
    Exercicio.objects.exclude(pk=exercicio.pk).filter(aberto=True).update(aberto=False)
    if not exercicio.aberto:
        exercicio.aberto = True
        exercicio.save(update_fields=["aberto", "atualizado_em"])
    return exercicio


def fechar_exercicio(exercicio: Exercicio) -> Exercicio:
    if exercicio.aberto:
        exercicio.aberto = False
        exercicio.save(update_fields=["aberto", "atualizado_em"])
    return exercicio
