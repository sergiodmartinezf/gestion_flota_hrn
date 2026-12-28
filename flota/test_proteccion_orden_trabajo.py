from datetime import date

from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .forms.ordenes import OrdenTrabajoForm
from .models import Mantenimiento, OrdenCompra, OrdenTrabajo, Proveedor, Vehiculo


class ProteccionOrdenTrabajoTests(TestCase):
    def setUp(self):
        self.proveedor = Proveedor.objects.create(rut_empresa='12345678-5', nombre_fantasia='Taller', es_taller=True)
        self.vehiculo = Vehiculo.objects.create(patente='ABCD12', marca='Marca', modelo='Modelo',
                                                anio_adquisicion=2020, tipo_carroceria='Ambulancia')
        self.ot = OrdenTrabajo.objects.create(nro_ot='OT-1', descripcion='Trabajo', fecha_solicitud=date(2026, 1, 1),
                                               vehiculo=self.vehiculo, proveedor=self.proveedor)

    def test_oc_impide_eliminar_y_cambiar_vehiculo(self):
        OrdenCompra.objects.create(nro_oc='OC-1', fecha_emision=date(2026, 1, 2),
                                   monto_neto=100, impuesto=19, monto_total=119,
                                   proveedor=self.proveedor, orden_trabajo=self.ot)
        with self.assertRaises(ProtectedError):
            self.ot.delete()
        otro = Vehiculo.objects.create(patente='EFGH12', marca='Marca', modelo='Modelo',
                                       anio_adquisicion=2020, tipo_carroceria='Ambulancia')
        datos = {'nro_ot': 'OT-1', 'descripcion': 'Actualizada', 'fecha_solicitud': '2026-01-01',
                 'vehiculo': otro.pk, 'proveedor': self.proveedor.pk}
        form = OrdenTrabajoForm(datos, instance=self.ot)
        self.assertFalse(form.is_valid())
        self.assertIn('vehiculo', form.errors)
        form = OrdenTrabajoForm({**datos, 'vehiculo': self.vehiculo.pk}, instance=self.ot)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()

    def test_mantenimiento_impide_eliminar_y_cambiar_proveedor(self):
        Mantenimiento.objects.create(vehiculo=self.vehiculo, proveedor=self.proveedor, orden_trabajo=self.ot,
                                     tipo_mantencion='Correctivo', fecha_ingreso=date(2026, 1, 2), km_al_ingreso=100)
        with self.assertRaises(ProtectedError):
            self.ot.delete()
        self.ot.proveedor = Proveedor.objects.create(rut_empresa='98765432-1', nombre_fantasia='Otro', es_taller=True)
        with self.assertRaises(ValidationError):
            self.ot.save()

    def test_sin_asociaciones_permite_cambios_y_eliminacion(self):
        self.ot.proveedor = Proveedor.objects.create(rut_empresa='98765432-1', nombre_fantasia='Otro', es_taller=True)
        self.ot.save()
        self.ot.delete()
