from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Carrega tipos padrão, tabelas per capita oficiais e rúbricas da folha."

    def handle(self, *args, **options):
        from contas.tipos import garantir_tipos_padrao
        from calculo.seed import semear_tabelas_oficiais
        from integracoes.seed import semear_rubricas_oficiais

        garantir_tipos_padrao()
        semear_tabelas_oficiais()
        novas = semear_rubricas_oficiais()
        self.stdout.write(
            self.style.SUCCESS(
                f"Referência carregada (rúbricas novas: {novas}). "
                "Nenhum usuário, campus, exercício ou declaração foi criado."
            )
        )
