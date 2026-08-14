from calculo.models import FaixaPerCapita, TabelaPerCapita
from calculo.tabelas_oficiais import TABELA_MGI_2829_2024, TABELA_MPOG_8_2016


def semear_tabelas_oficiais() -> None:
    for tabela in (TABELA_MPOG_8_2016, TABELA_MGI_2829_2024):
        obj, _ = TabelaPerCapita.objects.update_or_create(
            fundamento_legal=tabela.fundamento_legal,
            defaults={
                "vigencia_inicio": tabela.vigencia_inicio,
                "vigencia_fim": tabela.vigencia_fim,
            },
        )
        obj.faixas.all().delete()
        FaixaPerCapita.objects.bulk_create(
            [
                FaixaPerCapita(
                    tabela=obj,
                    idade_min=f.idade_min,
                    idade_max=f.idade_max,
                    remuneracao_min=f.remuneracao_min,
                    remuneracao_max=f.remuneracao_max,
                    valor=f.valor,
                )
                for f in tabela.faixas
            ]
        )
