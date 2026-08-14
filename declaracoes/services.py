from django.db import transaction
from django.utils import timezone

from nucleo.constants import MESES
from .models import Anexo, BeneficiarioDeclarado, Declaracao, MensalidadeMensal
from .regras import pendencias_submissao


class DeclaracaoInvalida(Exception):
    pass


def garantir_grade(beneficiario: BeneficiarioDeclarado) -> None:
    existentes = set(beneficiario.mensalidades.values_list("mes", flat=True))
    for mes, _ in MESES:
        if mes not in existentes:
            MensalidadeMensal.objects.create(beneficiario=beneficiario, mes=mes)


@transaction.atomic
def obter_ou_criar_declaracao(usuario, exercicio) -> Declaracao:
    if not usuario.campus_id:
        raise DeclaracaoInvalida("Servidor sem campus de lotação.")
    declaracao, criada = Declaracao.objects.get_or_create(
        servidor=usuario,
        exercicio=exercicio,
        defaults={"campus": usuario.campus},
    )
    if declaracao.campus_id != usuario.campus_id and declaracao.editavel:
        declaracao.campus = usuario.campus
        declaracao.save(update_fields=["campus"])
    if not declaracao.beneficiarios.filter(tipo="titular").exists():
        titular = BeneficiarioDeclarado.objects.create(
            declaracao=declaracao,
            tipo="titular",
            nome=usuario.nome_exibicao(),
            nascimento=usuario.data_nascimento,
            ordem=0,
        )
        garantir_grade(titular)
    else:
        for beneficiario in declaracao.beneficiarios.all():
            garantir_grade(beneficiario)
    return declaracao


def adicionar_dependente(declaracao: Declaracao, nome, nascimento, parentesco) -> BeneficiarioDeclarado:
    if not declaracao.editavel:
        raise DeclaracaoInvalida("A declaração não pode ser alterada neste status.")
    ordem = (declaracao.beneficiarios.order_by("-ordem").values_list("ordem", flat=True).first() or 0) + 1
    dependente = BeneficiarioDeclarado.objects.create(
        declaracao=declaracao,
        tipo="dependente",
        nome=nome,
        nascimento=nascimento,
        parentesco=parentesco,
        ordem=ordem,
    )
    garantir_grade(dependente)
    return dependente


def submeter(declaracao: Declaracao) -> Declaracao:
    if not declaracao.editavel:
        raise DeclaracaoInvalida("Esta declaração já foi submetida.")
    prazo = declaracao.exercicio.prazo_submissao
    if prazo and timezone.localdate() > prazo:
        raise DeclaracaoInvalida("O prazo de submissão deste exercício já encerrou.")
    titular = declaracao.titular
    if not titular or not titular.nascimento:
        raise DeclaracaoInvalida("Informe a data de nascimento do titular.")
    pendencias = pendencias_submissao(declaracao)
    if pendencias:
        raise DeclaracaoInvalida(" ".join(pendencias))
    tem_valor = MensalidadeMensal.objects.filter(
        beneficiario__declaracao=declaracao, valor__gt=0
    ).exists()
    if not tem_valor:
        raise DeclaracaoInvalida("Informe ao menos uma mensalidade maior que zero.")
    MensalidadeMensal.objects.filter(beneficiario__declaracao=declaracao).update(
        status_conferencia="pendente", nota_gp=""
    )
    declaracao.status = "submetida"
    declaracao.submetida_em = timezone.now()
    declaracao.observacao_devolucao = ""
    declaracao.save()
    return declaracao


def registrar_anexo(declaracao: Declaracao, arquivo, tipo: str, meses=None, descricao="") -> Anexo:
    if not declaracao.editavel:
        raise DeclaracaoInvalida("A declaração não pode receber anexos neste status.")
    from nucleo.constants import EXTENSOES_ANEXO, TIPOS_ANEXO, TIPOS_COMPROVANTE

    nome = getattr(arquivo, "name", "") or "arquivo"
    ext = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if ext not in EXTENSOES_ANEXO:
        raise DeclaracaoInvalida("Envie um arquivo PDF, JPG ou PNG.")
    if tipo not in {valor for valor, _rotulo in TIPOS_ANEXO}:
        tipo = "comprovante"
    meses = [int(m) for m in (meses or [])]
    if tipo in TIPOS_COMPROVANTE and not meses:
        raise DeclaracaoInvalida("Marque ao menos um mês para o comprovante.")
    anexo = Anexo(
        declaracao=declaracao,
        tipo=tipo,
        descricao=(descricao or "").strip()[:255],
        nome_original=nome,
        meses=meses,
    )
    anexo.arquivo = arquivo
    anexo.save()
    if tipo == "contrato":
        Declaracao.objects.filter(pk=declaracao.pk).update(mudanca_plano=True)
        declaracao.mudanca_plano = True
    if tipo == "cancelamento":
        Declaracao.objects.filter(pk=declaracao.pk).update(exclusao_dependente=True)
        declaracao.exclusao_dependente = True
    return anexo
