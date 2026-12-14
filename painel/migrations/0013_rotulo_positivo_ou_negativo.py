from django.db import migrations, models


def renomear(antigo, novo):
    def aplicar(apps, schema_editor):
        Questao = apps.get_model('painel', 'Questao')
        Questao.objects.filter(sentimento_esperado=antigo).update(sentimento_esperado=novo)
    return aplicar


class Migration(migrations.Migration):

    dependencies = [
        ('painel', '0012_questao_sentimento_positivo_e_negativo'),
    ]

    operations = [
        migrations.AlterField(
            model_name='questao',
            name='sentimento_esperado',
            field=models.CharField(
                choices=[
                    ('positivo', 'Positivo'),
                    ('negativo', 'Negativo'),
                    ('positivo_ou_negativo', 'Positivo ou negativo'),
                ],
                max_length=20,
                verbose_name='sentimento esperado',
            ),
        ),
        migrations.RunPython(
            renomear('positivo_e_negativo', 'positivo_ou_negativo'),
            renomear('positivo_ou_negativo', 'positivo_e_negativo'),
        ),
    ]
