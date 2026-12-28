from django.db import models
from django.core.exceptions import ValidationError

from .vehiculo import Vehiculo
from .proveedor import Proveedor

class OrdenTrabajo(models.Model):
    """
    Solicitud formal de trabajo al taller.
    """
    id = models.AutoField(primary_key=True)
    nro_ot = models.CharField(max_length=50, unique=True, verbose_name="Nro Orden de Trabajo")
    descripcion = models.TextField(verbose_name="Descripción del trabajo solicitado")
    fecha_solicitud = models.DateField()
    
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT, related_name='ordenes_trabajo')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='ordenes_trabajo')
    # NOTA: La orden de compra se genera DESPUÉS de la orden de trabajo.
    # La relación está en OrdenCompra.orden_trabajo, no aquí.
    
    class Meta:
        db_table = 'orden_trabajo'
        verbose_name = 'Orden de Trabajo'
        verbose_name_plural = 'Ordenes de Trabajo'
    
    def __str__(self):
        return f"OT {self.nro_ot} - {self.vehiculo.patente}"

    def tiene_registros_asociados(self):
        return self.ordenes_compra.exists() or self.mantenimientos.exists()

    def validar_cambios_asociados(self):
        if not self.pk:
            return
        anterior = type(self).objects.filter(pk=self.pk).values('vehiculo_id', 'proveedor_id').first()
        if not anterior:
            return
        cambios = {}
        if anterior['vehiculo_id'] != self.vehiculo_id:
            cambios['vehiculo'] = 'No se puede cambiar el vehículo de una OT con OC o mantenimientos asociados.'
        if anterior['proveedor_id'] != self.proveedor_id:
            cambios['proveedor'] = 'No se puede cambiar el proveedor de una OT con OC o mantenimientos asociados.'
        if cambios and self.tiene_registros_asociados():
            raise ValidationError(cambios)

    def clean(self):
        super().clean()
        self.validar_cambios_asociados()

    def save(self, *args, **kwargs):
        self.validar_cambios_asociados()
        super().save(*args, **kwargs)

