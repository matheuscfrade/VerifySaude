"""Rúbricas da folha usadas no cálculo de quitação.

A remuneração da faixa per capita é a soma do RENDIM das rúbricas
remuneratórias. O per capita recebido é só a 82737.
"""

RUBRICA_PER_CAPITA = "82737"

# Código SIAPE → nome (lista institucional).
RUBRICAS_REMUNERATORIAS = {
    "00001": "VENCIMENTO BASICO",
    "00005": "PROVENTO BASICO",
    "00013": "ANUÊNIO-ART.244,LEI 8112/90 AT",
    "00018": "ANUÊNIO-ART.244,LEI 8112/90 AP",
    "00031": "COMPLEMENTO SALÁRIO MÍNIMO AP",
    "00034": "VANT. ART.184 INC II L.1711/52",
    "00053": "ADIC. DE INSALUBRIDADE",
    "00067": "ADIC. DE PERICULOSIDADE",
    "00086": "SALARIO MATERNIDADE",
    "00173": "OPCAO FUNCAO - APOSENTADO",
    "00249": "AD TEMPO SERVICO ART 192 I APO",
    "00256": "FUNCAO GRATIFICADA - FG - IFES",
    "00356": "DIF.PROV.ART.192 INC.II L.8112",
    "00358": "DIF.PROV.ART.192 INC.I L.8112",
    "00522": "CARGO DE DIRECAO - CD",
    "00543": "CARGO DE DIRECAO - CD/APOSENT",
    "00560": "FUNCAO GRATIFICADA-FG/APOSENT",
    "00593": "GRAT.DESEMP.FUNCAO-GADF LD.13",
    "00622": "GRAT.DES.FUNC GADF/LD 13/92 AP",
    "00712": "ADIC.GESTAO EDUCACIONAL - AGE",
    "00742": "CONT.TEMPOR ART 37 C.F PROFES.",
    "00903": "OPCAO DE FUNCAO - APOSENTADO",
    "00918": "SALARIO FAMILIA CDT 8745/93",
    "01123": "DEC JUD TRANS JUG DEV IR APO",
    "01128": "DEC JUD N TRANS JUG DEV IR AP",
    "01838": "DEC JUD ANUENIOS AP N TRANS JU",
    "10288": "DECISAO JUDICIAL N TRAN JUG AT",
    "10289": "DECISAO JUDICIAL N TRAN JUG AP",
    "15277": "DECISAO JUDICIAL TRAN JUG AT.",
    "16171": "DECISAO JUDICIAL TRANS JUG APO",
    "20082": "ABONO DE PERMANC. DEC.JUDICIAL",
    "20083": "FG IFE'S DECISÃO JUDICIAL",
    "20661": "26,05% N.T.J AP",
    "82106": "VPNI ART.62-A LEI 8112/90 - AT",
    "82107": "VPNI ART.62-A LEI 8112/90 - AP",
    "82122": "VP ART.41 § 3, LEI 8112 - AP",
    "82273": "ABONO DE PERMANENCIA EC 41/03",
    "82375": "VB.COMP.ART.15 L11091/05 AP",
    "82484": "SUBSIDIO AP",
    "82525": "ABONO PERMAN EC 41/03 GRAT.NAT",
    "82526": "PROVENTOS - MEDIA ARITMETICA",
    "82606": "RT - RETRIB. POR TITULAÇÃO AT",
    "82607": "RT - RETRIB. POR TITULAÇÃO AP",
    "82835": "FUC-FUNCAO COMIS.COORD.CURSO",
    "82915": "RT - RSC LEI 12.772/12 AT",
    "82916": "RT - RSC LEI 12.772/12 AP",
    "82918": "IQ - 10% - LEI 11.091/05 AT",
    "82919": "IQ - 15% - LEI 11.091/05 AT",
    "82920": "IQ - 20% - LEI 11.091/05 AT",
    "82921": "IQ - 25% - LEI 11.091/05 AT",
    "82922": "IQ - 30% - LEI 11.091/05 AT",
    "82923": "IQ - 35% - LEI 11.091/05 AT",
    "82924": "IQ - 50% - LEI 11.091/05 AT",
    "82925": "IQ - 52% - LEI 11.091/05 AT",
    "82926": "IQ - 75% - LEI 11.091/05 AT",
    "82937": "IQ - 10% - LEI 11.091/05 AP",
    "82938": "IQ - 15% - LEI 11.091/05 AP",
    "82939": "IQ - 20% - LEI 11.091/05 AP",
    "82940": "IQ - 25% - LEI 11.091/05 AP",
    "82941": "IQ - 30% - LEI 11.091/05 AP",
    "82944": "IQ - 52% - LEI 11.091/05 AP",
    "83187": "DIFERENÇA PISO SALARIAL AT",
    "83188": "DIFERENÇA PISO SALARIAL AP",
    "83189": "ANUÊNIO DIF.PISO PROF AT",
    "83190": "ANUÊNIO DIF.PISO PROF AP",
    "83244": "DIF.PISO SALAR.TEC.ENFERM AT",
    "83256": "DIF PISO MAGISTERIO CDT",
}

CODIGOS_REMUNERATORIOS = frozenset(RUBRICAS_REMUNERATORIAS)


def normalizar_rubrica(valor) -> str:
    if valor is None or valor == "":
        return ""
    if isinstance(valor, float):
        valor = int(valor)
    texto = str(valor).strip()
    if texto.endswith(".0") and texto[:-2].isdigit():
        texto = texto[:-2]
    if texto.isdigit():
        return texto.zfill(5)
    return texto


def eh_remuneratoria(codigo: str) -> bool:
    return normalizar_rubrica(codigo) in CODIGOS_REMUNERATORIOS


def eh_per_capita(codigo: str) -> bool:
    return normalizar_rubrica(codigo) == RUBRICA_PER_CAPITA
