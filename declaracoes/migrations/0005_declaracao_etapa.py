from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("declaracoes", "0004_anexo_descricao"),
    ]

    operations = [
        migrations.AddField(
            model_name="declaracao",
            name="etapa",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Última etapa liberada no preenchimento (1 a 5).",
            ),
        ),
    ]
