from datetime import date

from django.test import TestCase

from .forms.ordenes import OrdenCompraForm
from .models import CuentaPresupuestaria, OrdenCompra, OrdenTrabajo, Presupuesto, Proveedor, Vehiculo


class RegistroOrdenCompraTests(TestCase):
    def setUp(self):
        self.cuenta = CuentaPresupuestaria.objects.create(codigo='22.01', nombre='Mantenimiento')
        self.presupuesto = Presupuesto.objects.create(cuenta=self.cuenta, anio=2026, monto_asignado=1000)
        self.proveedor = Proveedor.objects.create(rut_empresa='12345678-5', nombre_fantasia='Taller')
        self.vehiculo = Vehiculo.objects.create(patente='ABCD12', marca='Marca', modelo='Modelo',
                                                anio_adquisicion=2020, tipo_carroceria='Ambulancia')
        self.ot = OrdenTrabajo.objects.create(nro_ot='OT-1', descripcion='Trabajo',
                                               fecha_solicitud=date(2026, 1, 1),
                                               proveedor=self.proveedor, vehiculo=self.vehiculo)
        self.datos = {
            'nro_oc': 'OC-1', 'fecha_emision': '2026-01-02', 'proveedor': self.proveedor.pk,
            'monto_neto': 672, 'impuesto': 128, 'monto_total': 800, 'estado': 'EMITIDA',
            'tipo_adquisicion': 'Convenio Marco', 'cuenta_presupuestaria': self.cuenta.pk,
            'orden_trabajo': self.ot.pk,
        }

    def test_cuenta_obligatoria_y_presupuesto_del_anio(self):
        form = OrdenCompraForm({**self.datos, 'cuenta_presupuestaria': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('cuenta_presupuestaria', form.errors)
        form = OrdenCompraForm({**self.datos, 'fecha_emision': '2027-01-02'})
        self.assertFalse(form.is_valid())
        self.assertIn('cuenta_presupuestaria', form.errors)

    def test_saldo_insuficiente_se_muestra_en_formulario(self):
        form = OrdenCompraForm({**self.datos, 'monto_neto': 841, 'impuesto': 160, 'monto_total': 1001})
        self.assertFalse(form.is_valid())
        self.assertIn('Presupuesto insuficiente', str(form.errors['monto_total']))
        self.assertIn('$1.001', str(form.errors['monto_total']))
        self.assertFalse(OrdenCompra.objects.exists())

    def test_ot_ocupada_no_se_ofrece_ni_se_acepta(self):
        form = OrdenCompraForm(self.datos)
        self.assertTrue(form.is_valid(), form.errors)
        oc = form.save()
        self.presupuesto.refresh_from_db()
        self.assertEqual(self.presupuesto.monto_ejecutado, 800)
        self.assertFalse(OrdenCompraForm().fields['orden_trabajo'].queryset.filter(pk=self.ot.pk).exists())
        nuevo = OrdenCompraForm({**self.datos, 'nro_oc': 'OC-2'})
        self.assertFalse(nuevo.is_valid())
        self.assertIn('orden_trabajo', nuevo.errors)
        editar = OrdenCompraForm(self.datos, instance=oc)
        self.assertTrue(editar.is_valid(), editar.errors)

    def test_anulacion_libera_saldo(self):
        form = OrdenCompraForm(self.datos)
        self.assertTrue(form.is_valid(), form.errors)
        oc = form.save()
        oc.estado = 'ANULADA'
        oc.save()
        self.presupuesto.refresh_from_db()
        self.assertEqual(self.presupuesto.monto_ejecutado, 0)

    def test_iva_fijo_y_redondeo_desde_total(self):
        invalido = OrdenCompraForm({**self.datos, 'impuesto': 0})
        self.assertFalse(invalido.is_valid())
        self.assertIn('__all__', invalido.errors)
        desde_neto = OrdenCompraForm({**self.datos, 'monto_neto': 100, 'impuesto': 19, 'monto_total': 119})
        self.assertTrue(desde_neto.is_valid(), desde_neto.errors)
        desde_total = OrdenCompraForm({**self.datos, 'monto_neto': 3, 'impuesto': 0, 'monto_total': 3})
        self.assertTrue(desde_total.is_valid(), desde_total.errors)
