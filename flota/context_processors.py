from django.db.models import Max

from .models import HojaRuta


def hoja_ruta_abierta(request):
    """Expone la hoja abierta del conductor para proteger la navegación global."""
    if not request.user.is_authenticated or getattr(request.user, 'rol', None) != 'Conductor':
        return {'hoja_ruta_abierta': None}

    hoja = HojaRuta.objects.filter(
        conductor=request.user,
        abierta=True,
    ).select_related('vehiculo').order_by('-fecha', '-creado_en').first()
    if hoja is None:
        return {'hoja_ruta_abierta': None}

    ultimo_km_llegada = hoja.viajes.aggregate(max_km=Max('km_llegada'))['max_km'] or hoja.km_inicio
    km_final_sugerido = max(hoja.km_inicio, hoja.vehiculo.kilometraje_actual, ultimo_km_llegada)
    return {
        'hoja_ruta_abierta': hoja,
        'km_final_sugerido': km_final_sugerido,
    }
