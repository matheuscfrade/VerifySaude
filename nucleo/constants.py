MESES = (
    (1, "JAN"),
    (2, "FEV"),
    (3, "MAR"),
    (4, "ABR"),
    (5, "MAI"),
    (6, "JUN"),
    (7, "JUL"),
    (8, "AGO"),
    (9, "SET"),
    (10, "OUT"),
    (11, "NOV"),
    (12, "DEZ"),
)

MESES_LABEL = dict(MESES)

PARENTESCOS = (
    ("conjuge", "Cônjuge"),
    ("companheiro", "Companheiro(a)"),
    ("filho", "Filho(a)"),
    ("enteado", "Enteado(a)"),
    ("menor_guarda", "Menor sob guarda/tutela"),
    ("pensao_alimenticia", "Pensão alimentícia (decisão judicial)"),
    ("outro", "Outro (IN 496)"),
)

TIPOS_ANEXO = (
    ("quitacao", "Carta de quitação"),
    ("demonstrativo", "Demonstrativo discriminado (mensalidade por beneficiário)"),
    ("contrato", "Contrato / termo de adesão do novo plano"),
    ("cancelamento", "Termo de cancelamento / exclusão"),
    ("matricula", "Comprovante de matrícula (21 a 24 anos)"),
    ("comprovante", "Comprovante mensal"),
    ("outros", "Recibo, boleto pago ou outro comprovante"),
)

TIPOS_COMPROVANTE = ("quitacao", "demonstrativo", "comprovante", "outros")

EXTENSOES_ANEXO = ("pdf", "jpg", "jpeg", "png")

PARENTESCOS_21_24 = frozenset({"filho", "enteado", "menor_guarda"})

STATUS_DECLARACAO = (
    ("rascunho", "Rascunho"),
    ("submetida", "Submetida"),
    ("em_conferencia", "Em conferência"),
    ("devolvida", "Devolvida"),
    ("conferida", "Conferida"),
    ("calculada", "Calculada"),
    ("concluida", "Concluída"),
    ("ressarcimento_pendente", "Reposição ao erário"),
    ("reposicao_quitada", "Reposição quitada"),
)

STATUS_CONFERENCIA = (
    ("pendente", "Pendente"),
    ("ok", "Conferido"),
    ("divergente", "Divergente"),
)

SIM_NAO_NA = (
    ("nao_aplica", "Não se aplica"),
    ("sim", "Sim"),
    ("nao", "Não"),
)

EDITAVEL = {"rascunho", "devolvida"}

# Avaliação só vale depois do parecer (concluída, reposição aberta ou quitada).
# Devolver reabre o processo e invalida o resultado anterior para o servidor.
STATUS_AVALIACAO_VIGENTE = frozenset(
    {"concluida", "ressarcimento_pendente", "reposicao_quitada"}
)

LEGENDA_SITUACAO = (
    ("rascunho", "Rascunho", "Você está preenchendo e ainda não enviou à Gestão de Pessoas."),
    ("submetida", "Submetida", "Enviada. Aguarde a Gestão de Pessoas iniciar a conferência."),
    ("em_conferencia", "Em conferência", "A Gestão de Pessoas está conferindo os valores e os comprovantes."),
    ("devolvida", "Devolvida", "Precisa corrigir e reenviar. A avaliação anterior deixa de valer."),
    ("conferida", "Conferida", "Conferência concluída. Aguarde o cálculo dos acertos."),
    ("calculada", "Calculada", "Cálculo feito. Aguarde a emissão do parecer."),
    ("concluida", "Concluída", "Parecer emitido. Processo encerrado. Não há reposição ao erário."),
    (
        "ressarcimento_pendente",
        "Reposição ao erário",
        "Há valor a devolver. A Gestão de Pessoas notifica, você se manifesta e o pagamento é acompanhado no sistema.",
    ),
    (
        "reposicao_quitada",
        "Reposição quitada",
        "A reposição foi homologada e o pagamento foi registrado.",
    ),
)

LEGENDA_SITUACAO_DICT = {item[0]: item for item in LEGENDA_SITUACAO}
LEGENDA_SITUACAO_GRUPOS = (
    ("1. Você preenche", ("rascunho", "devolvida")),
    ("2. A Gestão de Pessoas analisa", ("submetida", "em_conferencia", "conferida", "calculada")),
    ("3. Resultado", ("concluida", "ressarcimento_pendente", "reposicao_quitada")),
)

ETAPAS_REPOSICAO = (
    ("pendente_notificacao", "Aguardando notificação"),
    ("aguardando_manifestacao", "Aguardando manifestação"),
    ("manifestacao_recebida", "Manifestação enviada"),
    ("prazo_esgotado", "Prazo esgotado"),
    ("homologada", "Homologada"),
    ("quitada", "Reposição quitada"),
)

TIPOS_MANIFESTACAO = (
    ("aceito", "Aceito a reposição"),
    ("contestacao", "Apresento contestação"),
)

FORMAS_PAGAMENTO = (
    ("folha_avista", "Desconto em folha (parcela única)"),
    ("folha_parcelada", "Desconto em folha (parcelado, mínimo 10% da remuneração)"),
    ("gru", "GRU — parcela única (sem vínculo)"),
)

ETAPAS_PAGAMENTO = (
    ("nao_iniciado", "Não iniciado"),
    ("aguardando_lancamento", "Aguardando lançamento em folha"),
    ("lancado_folha", "Desconto lançado em folha"),
    ("gru_orientada", "Orientado a pagar via GRU"),
    ("comprovante_recebido", "Comprovante de GRU recebido"),
    ("quitado", "Quitado"),
)

PRAZO_MANIFESTACAO_DIAS = 15
