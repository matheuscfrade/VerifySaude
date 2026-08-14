from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("declaracoes", "0003_anexo_meses_alter_anexo_tipo"),
    ]

    operations = [
        migrations.AddField(
            model_name="anexo",
            name="descricao",
            field=models.CharField(blank=True, max_length=255, verbose_name="descrição do arquivo"),
        ),
        migrations.AlterField(
            model_name="anexo",
            name="tipo",
            field=models.CharField(
                choices=[
                    ("quitacao", "Carta de quitação"),
                    (
                        "demonstrativo",
                        "Demonstrativo discriminado (mensalidade por beneficiário)",
                    ),
                    ("contrato", "Contrato / termo de adesão do novo plano"),
                    ("cancelamento", "Termo de cancelamento / exclusão"),
                    ("matricula", "Comprovante de matrícula (21 a 24 anos)"),
                    ("comprovante", "Comprovante mensal"),
                    ("outros", "Boleto, recibo ou outro comprovante"),
                ],
                default="comprovante",
                max_length=32,
            ),
        ),
    ]
