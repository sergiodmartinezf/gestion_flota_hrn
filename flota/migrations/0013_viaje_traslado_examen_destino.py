from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('flota', '0012_carga_combustible_validation_ranges'),
    ]

    operations = [
        migrations.AddField(
            model_name='viaje',
            name='traslado_examen_documentos_medicamentos',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='viaje',
            name='destino_traslado_especial',
            field=models.CharField(
                blank=True,
                choices=[
                    ('HBO', 'Hospital Base Osorno'),
                    ('HEPP_PURRANQUE', 'Hospital Dr. Juan Hepp Purranque'),
                    ('H_PUERTO_OCTAY', 'Hospital Puerto Octay'),
                    ('H_RIO_NEGRO', 'Hospital Río Negro'),
                    ('H_FUTA', 'Hospital Futa Srüka Lawenche Kunko Mapu Mo'),
                    ('H_PU_MULEN', 'Hospital Pu Mülen'),
                    ('DOMICILIO', 'Domicilio (Ingresar Dirección)'),
                    ('CESFAM', 'CESFAM'),
                    ('ACHS', 'ACHS/Mutual'),
                    ('OTRO', 'Otro (Especificar)'),
                ],
                default='',
                max_length=30,
            ),
        ),
        migrations.AddField(
            model_name='viaje',
            name='detalle_destino_traslado_especial',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
    ]