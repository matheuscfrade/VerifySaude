from django.db import migrations, models


def preencher_nome(apps, schema_editor):
    Usuario = apps.get_model("contas", "Usuario")
    for usuario in Usuario.objects.all():
        if (usuario.nome or "").strip():
            continue
        partes = [usuario.first_name or "", usuario.last_name or ""]
        usuario.nome = " ".join(p.strip() for p in partes if p and p.strip())
        if usuario.nome:
            usuario.save(update_fields=["nome"])


def esvaziar_nome(apps, schema_editor):
    Usuario = apps.get_model("contas", "Usuario")
    Usuario.objects.update(nome="")


class Migration(migrations.Migration):

    dependencies = [
        ("contas", "0003_tipousuario_usuario_tipos"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="nome",
            field=models.CharField(blank=True, max_length=255, verbose_name="nome completo"),
        ),
        migrations.RunPython(preencher_nome, esvaziar_nome),
    ]
