from types import SimpleNamespace
from unittest.mock import patch

from django.test import RequestFactory, TestCase
from django.utils import timezone

from .models import Mantenimiento, Proveedor, Vehiculo
from .views.dashboard import dashboard


class CostosDashboardTests(TestCase):
    def test_cancelar_excluye_costo_del_total_y_grafico(self):
        vehiculo = Vehiculo.objects.create(
            patente='ABCD12', marca='Marca', modelo='Modelo',
            anio_adquisicion=2020, tipo_carroceria='Ambulancia', tipo_propiedad='Propio',
        )
        proveedor = Proveedor.objects.create(rut_empresa='12345678-5', nombre_fantasia='Taller')
        datos = dict(vehiculo=vehiculo, proveedor=proveedor, fecha_ingreso=timezone.now().date(),
                     tipo_mantencion='Correctivo', km_al_ingreso=100)
        Mantenimiento.objects.create(**datos, estado='En taller', costo_mano_obra=100)
        cancelado = Mantenimiento.objects.create(**datos, estado='En taller', costo_mano_obra=500)
        request = RequestFactory().get('/dashboard/')
        request.user = SimpleNamespace(is_authenticated=True, rol='Administrador')

        with patch('flota.views.dashboard.render', side_effect=lambda req, template, context: context):
            antes = dashboard(request)
            self.assertEqual(antes['costo_mensual_total'], 600)
            cancelado.estado = 'Cancelado'
            cancelado.save()
            despues = dashboard(request)

        self.assertEqual(despues['costo_mensual_total'], 100)
        self.assertEqual(despues['costos_grafico']['mantenimiento'][-1], 100)
