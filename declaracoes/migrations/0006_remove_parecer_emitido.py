from django.db import migrations, models


def remapear_parecer_emitido(apps, schema_editor):
    Declaracao = apps.get_model("declaracoes", "Declaracao")
    MemoriaCalculo = apps.get_model("calculo", "MemoriaCalculo")
    for dec in Declaracao.objects.filter(status="parecer_emitido"):
        memoria = (
            MemoriaCalculo.objects.filter(declaracao=dec).order_by("-versao").first()
        )
        if memoria is not None and memoria.valor_a_ressarcir < 0:
            dec.status = "ressarcimento_pendente"
        else:
            dec.status = "concluida"
        dec.save(update_fields=["status"])


class Migration(migrations.Migration):
    dependencies = [
        ("calculo", "0002_initial"),
        ("declaracoes", "0005_declaracao_etapa"),
    ]

    operations = [
        migrations.RunPython(remapear_parecer_emitido, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="declaracao",
            name="status",
            field=models.CharField(
                choices=[
                    ("rascunho", "Rascunho"),
                    ("submetida", "Submetida"),
                    ("em_conferencia", "Em conferência"),
                    ("devolvida", "Devolvida"),
                    ("conferida", "Conferida"),
                    ("calculada", "Calculada"),
                    ("concluida", "Concluída"),
                    ("ressarcimento_pendente", "Reposição ao erário"),
                ],
                default="rascunho",
                max_length=32,
            ),
        ),
    ]
