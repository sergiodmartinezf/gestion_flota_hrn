from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.db.models import Sum, Q
from decimal import Decimal
from .models import Mantenimiento, Presupuesto, CargaCombustible, Arriendo, OrdenCompra

@receiver(pre_save, sender=Mantenimiento)
def validar_cierre_administrativo_mantenimiento(sender, instance, **kwargs):
    """
    Valida condiciones de cierre administrativo: Finalizado requiere OC y presupuesto suficiente. La ejecución presupuestaria se hace solo vía Mantenimiento.ejecutar_cierre_presupuestario().
    """
    if instance.estado != 'Finalizado':
        return
    # Obligatorio: Orden de Compra asociada
    if not instance.orden_compra_id:
        raise ValueError(
            "No se puede cerrar un mantenimiento sin Orden de Compra asociada."
        )
    if (instance.costo_total_real or 0) <= 0:
        raise ValueError(
            "No se puede cerrar un mantenimiento sin costos reales."
        )
    validar_presupuesto_mantenimiento(instance)

@receiver(post_delete, sender=Mantenimiento)
def actualizar_presupuesto_al_borrar_mantenimiento(sender, instance, **kwargs):
    """
    Al borrar un mantenimiento finalizado, recalcular presupuesto afectado. La ejecución en guardado se hace solo vía Mantenimiento.ejecutar_cierre_presupuestario().
    """
    if instance.estado != 'Finalizado' or not instance.cuenta_presupuestaria:
        return
    anio = instance.fecha_ingreso.year
    presupuestos = Presupuesto.objects.filter(
        cuenta=instance.cuenta_presupuestaria,
        anio=anio,
        activo=True
    )
    for p in presupuestos:
        recalcular_monto_ejecutado(p)

def calcular_monto_ejecutado(presupuesto, mantenimiento_pendiente=None):
    """Calcula la ejecución incluyendo, si se indica, el cierre aún no guardado."""
    anio = presupuesto.anio
    cuenta = presupuesto.cuenta
    total = Decimal(0)

    # 1. Mantenimientos finalizados
    mantenimientos = Mantenimiento.objects.filter(
        cuenta_presupuestaria=cuenta,
        fecha_ingreso__year=anio,
        estado='Finalizado'
    )
    if mantenimiento_pendiente and mantenimiento_pendiente.pk:
        mantenimientos = mantenimientos.exclude(pk=mantenimiento_pendiente.pk)
    total += mantenimientos.aggregate(total=Sum('costo_total_real'))['total'] or Decimal(0)
    
    # 2. Combustible
    total += CargaCombustible.objects.filter(
        cuenta_presupuestaria=cuenta,
        fecha__year=anio
    ).aggregate(total=Sum('costo_total'))['total'] or Decimal(0)
    
    # 3. Arriendos
    total += Arriendo.objects.filter(
        cuenta_presupuestaria=cuenta,
        fecha_inicio__year=anio,
        estado='Activo',
        activo=True
    ).aggregate(total=Sum('costo_total'))['total'] or Decimal(0)
    
    # 4. Órdenes de compra no anuladas (que no estén ya en mantenimientos)
    ids_oc_contabilizadas = set(mantenimientos.filter(
        orden_compra_id__isnull=False
    ).values_list('orden_compra_id', flat=True))
    if (mantenimiento_pendiente and mantenimiento_pendiente.estado == 'Finalizado'
            and mantenimiento_pendiente.cuenta_presupuestaria_id == cuenta.pk
            and mantenimiento_pendiente.fecha_ingreso.year == anio):
        total += mantenimiento_pendiente.costo_total_real or 0
        if mantenimiento_pendiente.orden_compra_id:
            ids_oc_contabilizadas.add(mantenimiento_pendiente.orden_compra_id)
    
    ocs = OrdenCompra.objects.filter(
        cuenta_presupuestaria=cuenta,
        fecha_emision__year=anio
    ).exclude(estado__iexact='ANULADA')
    
    if ids_oc_contabilizadas:
        ocs = ocs.exclude(id__in=ids_oc_contabilizadas)
    
    total += ocs.aggregate(total=Sum('monto_total'))['total'] or Decimal(0)
    
    return total


def validar_presupuesto_mantenimiento(mantenimiento, presupuesto=None):
    if not mantenimiento.cuenta_presupuestaria_id:
        raise ValueError('El mantenimiento debe tener una cuenta presupuestaria.')
    if (mantenimiento.orden_compra_id and
            mantenimiento.orden_compra.cuenta_presupuestaria_id != mantenimiento.cuenta_presupuestaria_id):
        raise ValueError('La cuenta presupuestaria del mantenimiento debe coincidir con la de la OC.')
    if presupuesto is None:
        presupuesto = Presupuesto.objects.filter(
            cuenta_id=mantenimiento.cuenta_presupuestaria_id, anio=mantenimiento.fecha_ingreso.year
        ).first()
    if not presupuesto:
        raise ValueError('No hay presupuesto asignado para la cuenta y el año del mantenimiento.')
    proyectado = calcular_monto_ejecutado(presupuesto, mantenimiento)
    agotado = presupuesto.monto_asignado > 0 and presupuesto.monto_ejecutado >= presupuesto.monto_asignado
    if not presupuesto.activo and not agotado:
        raise ValueError('El presupuesto de la cuenta está inactivo.')
    if proyectado > presupuesto.monto_asignado:
        from .services.presupuesto import formatear_monto
        raise ValueError(
            f'Presupuesto insuficiente. Asignado: ${formatear_monto(presupuesto.monto_asignado)}. '
            f'Ejecución proyectada: ${formatear_monto(proyectado)}.'
        )
    return presupuesto


def recalcular_monto_ejecutado(presupuesto):
    agotado = presupuesto.monto_asignado > 0 and presupuesto.monto_ejecutado >= presupuesto.monto_asignado
    presupuesto.monto_ejecutado = calcular_monto_ejecutado(presupuesto)
    if agotado and presupuesto.monto_ejecutado < presupuesto.monto_asignado:
        presupuesto.activo = True
    presupuesto.save(update_fields=['monto_ejecutado', 'activo'])


@receiver(pre_save, sender=OrdenCompra)
def guardar_presupuesto_anterior_orden_compra(sender, instance, **kwargs):
    instance._presupuesto_anterior = None
    if instance.pk:
        previo = OrdenCompra.objects.filter(pk=instance.pk).values_list(
            'cuenta_presupuestaria_id', 'fecha_emision'
        ).first()
        if previo and previo[0] and previo[1]:
            instance._presupuesto_anterior = (previo[0], previo[1].year)


@receiver(post_save, sender=OrdenCompra)
@receiver(post_delete, sender=OrdenCompra)
def actualizar_presupuesto_orden_compra(sender, instance, **kwargs):
    afectados = set()
    anterior = getattr(instance, '_presupuesto_anterior', None)
    if anterior:
        afectados.add(anterior)
    if instance.cuenta_presupuestaria_id and instance.fecha_emision:
        afectados.add((instance.cuenta_presupuestaria_id, instance.fecha_emision.year))
    for cuenta_id, anio in afectados:
        for presupuesto in Presupuesto.objects.filter(cuenta_id=cuenta_id, anio=anio):
            recalcular_monto_ejecutado(presupuesto)


@receiver(pre_save, sender=Arriendo)
def guardar_presupuesto_anterior_arriendo(sender, instance, **kwargs):
    """Conserva la cuenta y año previos para recalcular si cambian."""
    instance._presupuesto_anterior = None
    if instance.pk:
        previo = Arriendo.objects.filter(pk=instance.pk).values_list(
            'cuenta_presupuestaria_id', 'fecha_inicio'
        ).first()
        if previo and previo[0] and previo[1]:
            instance._presupuesto_anterior = (previo[0], previo[1].year)


def recalcular_presupuestos_arriendo(instance, presupuesto_anterior=None):
    """Actualiza la ejecución de las cuentas/años afectados por un arriendo."""
    afectados = set()
    if presupuesto_anterior:
        afectados.add(presupuesto_anterior)
    if instance.cuenta_presupuestaria_id and instance.fecha_inicio:
        afectados.add((instance.cuenta_presupuestaria_id, instance.fecha_inicio.year))

    for cuenta_id, anio in afectados:
        for presupuesto in Presupuesto.objects.filter(cuenta_id=cuenta_id, anio=anio):
            recalcular_monto_ejecutado(presupuesto)


@receiver(post_save, sender=Arriendo)
def actualizar_presupuesto_arriendo(sender, instance, **kwargs):
    recalcular_presupuestos_arriendo(
        instance,
        getattr(instance, '_presupuesto_anterior', None),
    )


@receiver(post_delete, sender=Arriendo)
def liberar_presupuesto_arriendo(sender, instance, **kwargs):
    recalcular_presupuestos_arriendo(instance)
@receiver(pre_save, sender=CargaCombustible)
def guardar_presupuesto_anterior_combustible(sender, instance, **kwargs):
    """Conserva cuenta y año previos para recalcular si una carga se modifica."""
    instance._presupuesto_anterior = None
    if instance.pk:
        previo = CargaCombustible.objects.filter(pk=instance.pk).values_list(
            'cuenta_presupuestaria_id', 'fecha'
        ).first()
        if previo and previo[0] and previo[1]:
            instance._presupuesto_anterior = (previo[0], previo[1].year)


def recalcular_presupuestos_combustible(instance, presupuesto_anterior=None):
    afectados = set()
    if presupuesto_anterior:
        afectados.add(presupuesto_anterior)
    if instance.cuenta_presupuestaria_id and instance.fecha:
        afectados.add((instance.cuenta_presupuestaria_id, instance.fecha.year))
    for cuenta_id, anio in afectados:
        for presupuesto in Presupuesto.objects.filter(cuenta_id=cuenta_id, anio=anio):
            recalcular_monto_ejecutado(presupuesto)


@receiver(post_save, sender=CargaCombustible)
def actualizar_presupuesto_combustible(sender, instance, **kwargs):
    recalcular_presupuestos_combustible(
        instance,
        getattr(instance, '_presupuesto_anterior', None),
    )


@receiver(post_delete, sender=CargaCombustible)
def liberar_presupuesto_combustible(sender, instance, **kwargs):
    recalcular_presupuestos_combustible(instance)

