from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('painel', '0011_avaliacao_julgamento'),
    ]

    operations = [
        migrations.AlterField(
            model_name='questao',
            name='sentimento_esperado',
            field=models.CharField(
                choices=[
                    ('positivo', 'Positivo'),
                    ('negativo', 'Negativo'),
                    ('positivo_e_negativo', 'Positivo e negativo'),
                ],
                max_length=20,
                verbose_name='sentimento esperado',
            ),
        ),
    ]
