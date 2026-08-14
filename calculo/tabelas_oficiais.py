"""Tabelas oficiais de per capita usadas nos testes-ouro e no seed.

Valores extraídos de `Cálculo - Quitação Saúde.xlsx`.
"""

from datetime import date
from decimal import Decimal

from calculo.engine import FaixaPerCapita, TabelaVigente

D = Decimal

# Faixas etárias oficiais (as duas portarias usam as mesmas).
IDADES = (
    (0, 18),
    (19, 23),
    (24, 28),
    (29, 33),
    (34, 38),
    (39, 43),
    (44, 48),
    (49, 53),
    (54, 58),
    (59, 200),
)


def _montar(faixas_renda_valores) -> tuple[FaixaPerCapita, ...]:
    resultado: list[FaixaPerCapita] = []
    for renda_min, renda_max, valores in faixas_renda_valores:
        for (idade_min, idade_max), valor in zip(IDADES, valores, strict=True):
            resultado.append(
                FaixaPerCapita(
                    idade_min=idade_min,
                    idade_max=idade_max,
                    remuneracao_min=D(str(renda_min)),
                    remuneracao_max=None if renda_max is None else D(str(renda_max)),
                    valor=D(str(valor)),
                )
            )
    return tuple(resultado)


TABELA_MPOG_8_2016 = TabelaVigente(
    vigencia_inicio=date(2016, 1, 13),
    vigencia_fim=date(2024, 4, 30),
    fundamento_legal="Portaria MPOG nº 8, de 13 de janeiro de 2016",
    faixas=_montar(
        [
            (0, 1499, (149.52, 156.57, 158.69, 165.04, 169.97, 175.61, 190.03, 193.05, 196.06, 205.63)),
            (1500, 1999, (142.47, 149.52, 151.64, 156.57, 161.51, 167.15, 180.76, 183.63, 186.50, 196.06)),
            (2000, 2499, (135.42, 142.47, 144.59, 149.52, 154.46, 160.10, 171.49, 174.21, 176.94, 186.50)),
            (2500, 2999, (129.78, 135.42, 137.53, 142.47, 147.41, 153.05, 163.77, 166.37, 168.97, 176.94)),
            (3000, 3999, (122.71, 129.78, 131.89, 135.42, 140.35, 146.00, 156.04, 158.52, 161.00, 168.97)),
            (4000, 5499, (111.43, 114.25, 116.38, 117.07, 122.02, 127.66, 129.78, 131.84, 133.90, 137.09)),
            (5500, 7499, (107.20, 108.61, 110.73, 111.43, 116.38, 122.02, 123.60, 125.56, 127.52, 130.71)),
            (7500, None, (101.56, 102.97, 105.08, 105.79, 110.73, 116.38, 117.42, 119.28, 121.14, 124.33)),
        ]
    ),
)


TABELA_MGI_2829_2024 = TabelaVigente(
    vigencia_inicio=date(2024, 5, 1),
    vigencia_fim=None,
    fundamento_legal="Portaria MGI nº 2.829, de 29 de abril de 2024",
    faixas=_montar(
        [
            (0, 3000, (254.18, 266.17, 269.77, 297.07, 305.95, 316.10, 361.06, 366.80, 372.51, 411.26)),
            (3001, 6000, (196.34, 207.65, 211.02, 230.21, 238.60, 248.20, 280.87, 285.34, 289.80, 321.04)),
            (6001, 9000, (160.80, 162.92, 166.10, 178.29, 186.21, 195.23, 210.12, 213.45, 216.78, 235.28)),
            (9001, 12000, (142.18, 144.16, 147.11, 158.69, 166.10, 174.57, 187.87, 190.85, 193.82, 211.36)),
            (12001, 15000, (132.03, 133.86, 136.60, 148.11, 155.02, 162.93, 176.13, 178.92, 181.71, 198.93)),
            (15001, 18000, (121.87, 123.56, 126.10, 137.53, 143.95, 151.29, 164.39, 166.99, 169.60, 186.50)),
            (18001, 21000, (111.72, 113.27, 115.59, 126.95, 132.88, 139.66, 152.65, 155.06, 157.48, 174.06)),
            (21000, None, (106.64, 108.12, 110.33, 116.37, 121.80, 128.02, 140.90, 143.14, 145.37, 161.63)),
        ]
    ),
)
