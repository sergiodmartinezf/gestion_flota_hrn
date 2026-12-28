from datetime import date, timedelta

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Q, Sum
from decimal import Decimal
from ..models import Vehiculo, Mantenimiento, CargaCombustible, Arriendo
from ..services.alertas import alertas_mantenimiento_vigentes, presupuestos_con_alerta
from .utilidades import puede_escribir

@login_required
def dashboard(request):
    if request.user.rol == 'Conductor':
        return redirect('registrar_bitacora')

    flota_propia = Vehiculo.objects.filter(tipo_propiedad='Propio')

    total_vehiculos = flota_propia.count()
    vehiculos_disponibles = Vehiculo.objetos_operativos().filter(
        tipo_propiedad='Propio', estado='Disponible'
    ).count()
    vehiculos_mantenimiento = flota_propia.filter(estado='En mantenimiento').count()

    mes_actual = timezone.now().month
    anio_actual = timezone.now().year

    mantenimientos_mes = Mantenimiento.objects.filter(
        vehiculo__tipo_propiedad='Propio',
        fecha_ingreso__month=mes_actual,
        fecha_ingreso__year=anio_actual
    ).exclude(Q(estado__iexact='Cancelado') | Q(estado__iexact='Anulado'))
    costo_mantenimientos_mes = mantenimientos_mes.aggregate(
        total=Sum('costo_total_real')
    )['total'] or Decimal('0')

    cargas_mes = CargaCombustible.objects.filter(
        patente_vehiculo__tipo_propiedad='Propio',
        fecha__month=mes_actual,
        fecha__year=anio_actual
    )
    costo_combustible_mes = cargas_mes.aggregate(
        total=Sum('costo_total')
    )['total'] or Decimal('0')

    inicio_mes = date(anio_actual, mes_actual, 1)
    hoy = timezone.localdate()
    dias_mes = (hoy - inicio_mes).days + 1
    dias_grafico = [inicio_mes + timedelta(days=i) for i in range(dias_mes)]
    mantenimientos_por_dia = {
        fecha: Decimal(monto or 0)
        for fecha, monto in mantenimientos_mes.values('fecha_ingreso').annotate(total=Sum('costo_total_real')).values_list('fecha_ingreso', 'total')
    }
    combustibles_por_dia = {
        fecha: Decimal(monto or 0)
        for fecha, monto in cargas_mes.values('fecha').annotate(total=Sum('costo_total')).values_list('fecha', 'total')
    }

    costos_arriendo_por_dia = {fecha: Decimal('0') for fecha in dias_grafico}
    arriendos_mes = Arriendo.objects.filter(
        fecha_inicio__lte=hoy,
    ).filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=inicio_mes))
    for arriendo in arriendos_mes:
        inicio = max(arriendo.fecha_inicio, inicio_mes)
        fin = min(arriendo.fecha_fin or hoy, hoy)
        fecha = inicio
        while fecha <= fin:
            if fecha in costos_arriendo_por_dia:
                costos_arriendo_por_dia[fecha] += Decimal(arriendo.costo_diario or 0)
            fecha += timedelta(days=1)

    acumulado_combustible = Decimal('0')
    acumulado_arriendo = Decimal('0')
    acumulado_mantenimiento = Decimal('0')
    etiquetas_costos = []
    combustible_acumulado = []
    arriendo_acumulado = []
    mantenimiento_acumulado = []
    for fecha in dias_grafico:
        acumulado_combustible += combustibles_por_dia.get(fecha, Decimal('0'))
        acumulado_arriendo += costos_arriendo_por_dia[fecha]
        acumulado_mantenimiento += mantenimientos_por_dia.get(fecha, Decimal('0'))
        etiquetas_costos.append(fecha.strftime('%d/%m'))
        combustible_acumulado.append(float(acumulado_combustible))
        arriendo_acumulado.append(float(acumulado_arriendo))
        mantenimiento_acumulado.append(float(acumulado_mantenimiento))

    costo_mensual_total = acumulado_mantenimiento + acumulado_combustible + acumulado_arriendo

    vehiculos = flota_propia
    vehiculos_con_disponibilidad = []

    for vehiculo in vehiculos:
        mantenimientos_vehiculo = Mantenimiento.objects.filter(
            vehiculo=vehiculo,
            fecha_ingreso__lte=hoy,
        ).filter(
            Q(fecha_salida__isnull=True) | Q(fecha_salida__gte=inicio_mes)
        ).exclude(estado='Cancelado')

        dias_fuera = 0
        for m in mantenimientos_vehiculo:
            inicio = max(m.fecha_ingreso, inicio_mes)
            fecha_fin = m.fecha_salida if m.fecha_salida else hoy
            fin = min(fecha_fin, hoy)
            if fin >= inicio:
                dias_fuera += max(0, (fin - inicio).days)

        vehiculos_con_disponibilidad.append({
            'vehiculo': vehiculo,
            'dias_fuera': dias_fuera,
        })

    proximos_mantenimientos = Mantenimiento.objects.filter(
        estado='Programado'
    ).order_by('fecha_ingreso')[:5]

    alertas_operativas = alertas_mantenimiento_vigentes()
    presupuestos_en_riesgo = presupuestos_con_alerta()

    alertas_activas = []
    for alerta in alertas_operativas:
        alertas_activas.append({
            'id': alerta.id,
            'tipo_alerta': 'mantenimiento',
            'tipo': 'Mantenimiento',
            'fecha': alerta.generado_en,
            'titulo': alerta.vehiculo.patente,
            'descripcion': alerta.descripcion,
            'detalle': f"Umbral: {alerta.valor_umbral} km",
            'clase_item': 'list-group-item-warning',
            'icono': 'bi-car-front',
            'se_realizo_accion': alerta.se_realizo_accion,
            'solucion': alerta.solucion,
        })

    ahora = timezone.now()
    for presupuesto in presupuestos_en_riesgo:
        alertas_activas.append({
            'id': presupuesto.id,
            'tipo_alerta': 'presupuesto',
            'tipo': 'Presupuesto',
            'fecha': ahora,
            'titulo': f"{presupuesto.cuenta.codigo} ({presupuesto.anio})",
            'descripcion': (
                f"Ejecución en riesgo: {presupuesto.porcentaje_ejecutado:.1f}% del monto asignado."
            ),
            'detalle': f"Disponible: ${presupuesto.disponible:,.0f}",
            'clase_item': 'list-group-item-danger',
            'icono': 'bi-cash-stack',
        })

    alertas_activas = sorted(alertas_activas, key=lambda a: a['fecha'], reverse=True)[:5]

    alertas_operativas_vigentes = alertas_operativas.count()
    presupuestos_alerta = len(presupuestos_en_riesgo)
    alertas_vigentes = alertas_operativas_vigentes + presupuestos_alerta

    arriendos_activos = Arriendo.objects.filter(estado='Activo').select_related(
        'vehiculo_arrendado', 'vehiculo_reemplazado', 'proveedor'
    ).order_by('-fecha_inicio')
    
    return render(request, 'flota/dashboard.html', {
        'total_vehiculos': total_vehiculos,
        'vehiculos_disponibles': vehiculos_disponibles,
        'vehiculos_mantenimiento': vehiculos_mantenimiento,
        'costo_mensual_total': costo_mensual_total,
        'costos_grafico': {
            'etiquetas': etiquetas_costos,
            'combustible': combustible_acumulado,
            'arriendo': arriendo_acumulado,
            'mantenimiento': mantenimiento_acumulado,
        },
        'vehiculos_con_disponibilidad': vehiculos_con_disponibilidad,
        'proximos_mantenimientos': proximos_mantenimientos,
        'alertas_activas': alertas_activas,
        'alertas_vigentes': alertas_vigentes,
        'alertas_operativas_vigentes': alertas_operativas_vigentes,
        'presupuestos_alerta': presupuestos_alerta,
        'arriendos_activos': arriendos_activos,
        'puede_eliminar_alertas': puede_escribir(request.user),
    })
