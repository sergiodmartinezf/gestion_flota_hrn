import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('flota', '0013_viaje_traslado_examen_destino')]

    operations = [
        migrations.AlterField(
            model_name='ordencompra',
            name='orden_trabajo',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='ordenes_compra', to='flota.ordentrabajo',
                verbose_name='Orden de Trabajo asociada',
                help_text='Orden de trabajo que originó esta orden de compra',
            ),
        ),
        migrations.AlterField(
            model_name='mantenimiento',
            name='orden_trabajo',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='mantenimientos', to='flota.ordentrabajo',
            ),
        ),
    ]
