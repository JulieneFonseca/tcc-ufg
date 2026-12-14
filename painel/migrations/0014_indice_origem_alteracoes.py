from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('painel', '0013_rotulo_positivo_ou_negativo'),
    ]

    operations = [
        migrations.AddField(
            model_name='indice',
            name='origem',
            field=models.CharField(blank=True, default='', max_length=100, verbose_name='derivado de'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='indice',
            name='alteracoes',
            field=models.JSONField(default=dict, verbose_name='alterações sobre a origem'),
        ),
    ]
