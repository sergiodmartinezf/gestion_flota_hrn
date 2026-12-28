from django.db import models, transaction
from django.db.models import Q
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from .vehiculo import Vehiculo
from .proveedor import Proveedor, CuentaPresupuestaria
from .orden_compra import OrdenCompra
from .orden_trabajo import OrdenTrabajo
from .presupuesto import Presupuesto

class Mantenimiento(models.Model):
    TIPOS_MANTENCION = [
        ('Preventivo', 'Preventivo'),
        ('Correctivo', 'Correctivo'),
    ]
    
    ESTADOS = [
        ('Programado', 'Programado'),
        ('En taller', 'En taller'),
        ('Esperando repuestos', 'Esperando repuestos'),
        ('Finalizado', 'Finalizado / Cerrado'),
        ('Cancelado', 'Cancelado'),
    ]
    
    id = models.AutoField(primary_key=True)
    tipo_mantencion = models.CharField(max_length=20, choices=TIPOS_MANTENCION)
    fecha_ingreso = models.DateField()
    fecha_salida = models.DateField(null=True, blank=True)
    fecha_programada = models.DateField(null=True, blank=True, verbose_name="Fecha Programada", 
                                         help_text="Fecha en que se programó realizar el mantenimiento (para alertas por tiempo)")
    km_al_ingreso = models.IntegerField(validators=[MinValueValidator(0)])
    
    descripcion_trabajo = models.TextField(blank=True, default='')
    estado = models.CharField(max_length=30, choices=ESTADOS, default='Programado')

    nro_factura = models.CharField(max_length=50, blank=True, null=True, verbose_name="Número de Factura")
    archivo_adjunto = models.FileField(upload_to='mantenimientos/', null=True, blank=True, verbose_name="Documento Adjunto")
    
    orden_compra = models.ForeignKey(OrdenCompra, on_delete=models.SET_NULL, null=True, blank=True, related_name='mantenimientos_directos')
    
    # --- GESTIÓN DE COSTOS (PLANIFICADO vs REAL) ---
    costo_estimado = models.IntegerField(default=0, null=False, blank=True, help_text="Costo aproximado inicial")
    
    # Desglose de costos reales
    costo_mano_obra = models.IntegerField(default=0, verbose_name="Costo Mano de Obra")
    costo_repuestos = models.IntegerField(default=0, verbose_name="Costo Repuestos")
    costo_materiales = models.IntegerField(default=0, verbose_name="Costo Materiales")
    costo_total_real = models.IntegerField(default=0, verbose_name="Costo Final Total")
    
    # Relaciones
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT, related_name='mantenimientos')
    orden_trabajo = models.ForeignKey(OrdenTrabajo, on_delete=models.PROTECT, null=True, blank=True, related_name='mantenimientos')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='mantenimientos')
    
    cuenta_presupuestaria = models.ForeignKey(CuentaPresupuestaria, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        db_table = 'mantenimiento'
        verbose_name = 'Mantenimiento'
        verbose_name_plural = 'Mantenimientos'

    def clean(self):
        super().clean()
        errores = []
        if self.orden_trabajo_id:
            ot = self.orden_trabajo
            if self.vehiculo_id and ot.vehiculo_id != self.vehiculo_id:
                errores.append('El vehículo del mantenimiento debe coincidir con el de la OT.')
            if self.proveedor_id and ot.proveedor_id != self.proveedor_id:
                errores.append('El proveedor del mantenimiento debe coincidir con el de la OT.')
        if self.orden_compra_id:
            oc = self.orden_compra
            if self.vehiculo_id and oc.vehiculo_id != self.vehiculo_id:
                errores.append('La OC debe corresponder al vehículo del mantenimiento.')
            if self.proveedor_id and oc.proveedor_id != self.proveedor_id:
                errores.append('La OC debe corresponder al proveedor del mantenimiento.')
            if oc.orden_trabajo_id and oc.orden_trabajo_id != self.orden_trabajo_id:
                errores.append('La OT de la OC debe coincidir con la OT del mantenimiento.')
        if errores:
            raise ValidationError(errores)

    def puede_cerrar_administrativamente(self):
        """
        Verifica si el mantenimiento cumple las condiciones para cierre administrativo (normativa hospitalaria: estado Finalizado requiere OC y costos reales).
        """
        if self.estado != 'Finalizado':
            return False
        if not self.orden_compra_id:
            return False
        if (self.costo_total_real or 0) <= 0:
            return False
        return True

    def _obtener_presupuesto_para_cierre(self):
        """
        Obtiene el presupuesto aplicable por cuenta y año. No modifica nada.
        """
        if not self.cuenta_presupuestaria or not self.vehiculo:
            return None
        anio = self.fecha_ingreso.year
        return Presupuesto.objects.filter(
            cuenta=self.cuenta_presupuestaria,
            anio=anio,
            activo=True
        ).first()

    @transaction.atomic
    def ejecutar_cierre_presupuestario(self):
        """
        Único punto de ejecución presupuestaria por mantenimiento. Valida: OC asociada, estado Finalizado, costos reales > 0, cuenta presupuestaria, presupuesto existe y con saldo.
        """
        if self.estado != 'Finalizado':
            return
        if not self.orden_compra_id:
            raise ValueError(
                "No se puede ejecutar presupuesto: el mantenimiento debe tener Orden de Compra asociada."
            )
        if (self.costo_total_real or 0) <= 0:
            raise ValueError('El mantenimiento debe tener costos reales para finalizar.')
        # Validar que tenga cuenta presupuestaria
        if not self.cuenta_presupuestaria:
            raise ValueError(
                "El mantenimiento no tiene una cuenta presupuestaria asignada. "
                "No se puede ejecutar el cierre presupuestario."
            )
        actual = (self.cuenta_presupuestaria_id, self.fecha_ingreso.year)
        anterior = None
        if self.pk:
            registro = Mantenimiento.objects.filter(pk=self.pk).values_list(
                'cuenta_presupuestaria_id', 'fecha_ingreso'
            ).first()
            if registro and registro[0]:
                anterior = (registro[0], registro[1].year)
        filtro = Q(cuenta_id=actual[0], anio=actual[1])
        if anterior:
            filtro |= Q(cuenta_id=anterior[0], anio=anterior[1])
        presupuestos = list(Presupuesto.objects.select_for_update().filter(filtro).order_by('pk'))
        presupuesto = next((p for p in presupuestos if (p.cuenta_id, p.anio) == actual), None)
        if not presupuesto:
            raise ValueError(
                f"No hay presupuesto asignado para la cuenta {self.cuenta_presupuestaria.codigo} "
                f"en el año {self.fecha_ingreso.year}."
            )
        from flota.signals import validar_presupuesto_mantenimiento, recalcular_monto_ejecutado
        validar_presupuesto_mantenimiento(self, presupuesto)
        self.save()
        for presupuesto_afectado in presupuestos:
            recalcular_monto_ejecutado(presupuesto_afectado)

    def save(self, *args, **kwargs):
        # Normalizar costos: nunca NULL
        self.costo_estimado    = self.costo_estimado    or 0
        self.costo_mano_obra   = self.costo_mano_obra   or 0
        self.costo_repuestos   = self.costo_repuestos   or 0
        self.costo_materiales  = self.costo_materiales  or 0

        # Auto-calcular total real si no se provee
        if self.costo_mano_obra or self.costo_repuestos or self.costo_materiales:
            self.costo_total_real = ((self.costo_mano_obra or 0) + (self.costo_repuestos or 0) + (self.costo_materiales or 0))
        # Bloqueos de cierre administrativo (sin atajos desde otras vistas/formularios)
        if self.estado == 'Finalizado':
            if not self.orden_compra_id:
                raise ValidationError(
                    "No se puede cerrar administrativamente un mantenimiento sin Orden de Compra asociada."
                )
            if (self.costo_total_real or 0) <= 0:
                raise ValidationError(
                    "No se puede cerrar administrativamente un mantenimiento sin costos reales."
                )
        if self.estado == 'Finalizado':
            from .operativa import Alerta

            Alerta.objects.filter(
                vehiculo=self.vehiculo,
                vigente=True,
                descripcion__icontains='kilometraje'
            ).update(vigente=False, resuelta_en=timezone.now())
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.tipo_mantencion} {self.vehiculo.patente} - {self.fecha_ingreso}"

    @property
    def trazabilidad_presupuesto(self):
        oc = self.orden_compra if self.orden_compra_id else None
        cuenta = self.cuenta_presupuestaria or (oc.cuenta_presupuestaria if oc else None)
        if not self.orden_trabajo_id and not oc and not cuenta:
            return None
        presupuesto = None
        if cuenta and self.fecha_ingreso:
            presupuesto = Presupuesto.objects.filter(cuenta=cuenta, anio=self.fecha_ingreso.year).first()
        return {
            'presupuesto': presupuesto,
            'cuenta_sigfe': cuenta,
            'folio_sigfe': oc.folio_sigfe if oc else '',
            'nro_oc': oc.nro_oc if oc else '',
            'nro_ot': self.orden_trabajo.nro_ot if self.orden_trabajo_id else '',
        }

