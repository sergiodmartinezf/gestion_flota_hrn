import django.core.validators
import decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('flota', '0011_carga_combustible_limits_and_receipt'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cargacombustible',
            name='litros',
            field=models.DecimalField(
                decimal_places=2,
                max_digits=8,
                validators=[
                    django.core.validators.MinValueValidator(decimal.Decimal('1')),
                    django.core.validators.MaxValueValidator(decimal.Decimal('100')),
                ],
            ),
        ),
        migrations.AlterField(
            model_name='cargacombustible',
            name='costo_total',
            field=models.IntegerField(validators=[
                django.core.validators.MinValueValidator(1500),
                django.core.validators.MaxValueValidator(200000),
            ]),
        ),
    ]
