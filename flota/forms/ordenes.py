import re
from django import forms
from django.forms import formset_factory, inlineformset_factory
from datetime import datetime
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q
from ..models import (
    Usuario, Vehiculo, Proveedor, OrdenCompra, OrdenTrabajo,
    Presupuesto, Arriendo, HojaRuta, Viaje, PacienteTraslado, CargaCombustible,
    Mantenimiento, FallaReportada, CuentaPresupuestaria, TIPOS_SERVICIO,
)
from ..constants import cuenta_valida_para_mantenimiento
from ..services.presupuesto import validar_presupuesto_disponible, formatear_monto
from ..services.montos_orden_compra import impuesto_desde_neto, neto_desde_total
from ..validators import validar_rut_chileno, normalizar_rut

class OrdenCompraForm(forms.ModelForm):
    estado = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        help_text="Estado exacto de Mercado Público"
    )
    
    class Meta:
        model = OrdenCompra
        fields = [
            'nro_oc', 'descripcion', 'fecha_emision', 'proveedor',
            'monto_neto', 'impuesto', 'monto_total',
            'id_licitacion', 'folio_sigfe', 'estado',
            'archivo_adjunto', 'tipo_adquisicion',
            'cuenta_presupuestaria', 'orden_trabajo', 'vehiculo'
        ]
        widgets = {
            'nro_oc': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'fecha_emision': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'proveedor': forms.Select(attrs={'class': 'form-control'}),
            'monto_neto': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'impuesto': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0', 'readonly': True}),
            'monto_total': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'id_licitacion': forms.TextInput(attrs={'class': 'form-control'}),
            'folio_sigfe': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.TextInput(attrs={'class': 'form-control'}),
            'archivo_adjunto': forms.FileInput(attrs={'class': 'form-control'}),
            'tipo_adquisicion': forms.Select(attrs={'class': 'form-control'}),
            'cuenta_presupuestaria': forms.Select(attrs={'class': 'form-control'}),
            'orden_trabajo': forms.Select(attrs={'class': 'form-control'}),
            'vehiculo': forms.Select(attrs={'class': 'form-control'}),
        }
        help_texts = {
            'estado': 'Estado exacto de Mercado Público. Se normalizará automáticamente.',
            'vehiculo': 'Vehículo asociado a esta orden de compra (opcional)',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['cuenta_presupuestaria'].required = True
        self.fields['cuenta_presupuestaria'].help_text = 'Seleccione la cuenta del presupuesto del año de emisión.'
        disponibles = Q(ordenes_compra__isnull=True)
        if self.instance.pk:
            disponibles |= Q(ordenes_compra__pk=self.instance.pk)
        self.fields['orden_trabajo'].queryset = OrdenTrabajo.objects.filter(disponibles).distinct().order_by('nro_ot')
        
        # Formatear fecha
        if self.instance.pk and self.instance.fecha_emision:
            self.fields['fecha_emision'].widget.attrs['value'] = self.instance.fecha_emision.strftime('%Y-%m-%d')
        
        # Si hay una orden de trabajo seleccionada, auto-completar vehículo y proveedor
        if 'orden_trabajo' in self.data and self.data['orden_trabajo']:
            try:
                ot = OrdenTrabajo.objects.get(pk=self.data['orden_trabajo'])
                self.fields['vehiculo'].initial = ot.vehiculo
                self.fields['proveedor'].initial = ot.proveedor
            except (OrdenTrabajo.DoesNotExist, ValueError):
                pass
        
        # Si no se proporciona estado, establecer uno por defecto
        if not self.instance.pk:
            self.fields['estado'].initial = 'EMITIDA'
    
    def clean_estado(self):
        """Normalizar el estado usando la función del modelo"""
        estado = self.cleaned_data.get('estado')
        from ..models import normalizar_estado_oc
        return normalizar_estado_oc(estado)

    def clean(self):
        datos = super().clean()
        orden_trabajo = datos.get('orden_trabajo')
        vehiculo = datos.get('vehiculo')
        proveedor = datos.get('proveedor')
        if orden_trabajo:
            if vehiculo and vehiculo.pk != orden_trabajo.vehiculo_id:
                self.add_error('vehiculo', 'El vehículo debe coincidir con el de la OT.')
            elif not vehiculo:
                datos['vehiculo'] = orden_trabajo.vehiculo
            if proveedor and proveedor.pk != orden_trabajo.proveedor_id:
                self.add_error('proveedor', 'El proveedor debe coincidir con el de la OT.')
        neto = datos.get('monto_neto')
        impuesto = datos.get('impuesto')
        total = datos.get('monto_total')
        if neto is not None and impuesto is not None and total is not None:
            # Al ingresar el total, el redondeo inverso puede diferir en un peso.
            if (total != neto + impuesto or
                    (impuesto != impuesto_desde_neto(neto) and neto != neto_desde_total(total))):
                self.add_error(None, 'Los montos deben coincidir y el impuesto debe corresponder al 19 % del neto, considerando el redondeo a pesos.')
        cuenta = datos.get('cuenta_presupuestaria')
        fecha = datos.get('fecha_emision')
        monto = datos.get('monto_total')
        if not cuenta or not fecha:
            return datos

        presupuesto = Presupuesto.objects.filter(cuenta=cuenta, anio=fecha.year).first()
        if not presupuesto or (not presupuesto.activo and presupuesto.disponible > 0):
            self.add_error('cuenta_presupuestaria', f'No hay presupuesto activo para esta cuenta en {fecha.year}.')
            return datos

        if monto is not None and datos.get('estado') != 'ANULADA':
            anterior = 0
            if self.instance.pk:
                oc = OrdenCompra.objects.filter(pk=self.instance.pk).values(
                    'cuenta_presupuestaria_id', 'fecha_emision', 'estado', 'monto_total'
                ).first()
                if (oc and oc['cuenta_presupuestaria_id'] == cuenta.pk
                        and oc['fecha_emision'].year == fecha.year
                        and oc['estado'].upper() != 'ANULADA'):
                    anterior = oc['monto_total']
            requerido = monto - anterior
            if requerido > 0 and requerido > presupuesto.disponible:
                self.add_error('monto_total', f'Presupuesto insuficiente. Disponible: ${formatear_monto(presupuesto.disponible)}. Requerido: ${formatear_monto(requerido)}.')
        return datos

    def save(self, commit=True):
        orden = super().save(commit=False)
        if commit:
            orden.save()
        return orden
        

class OrdenTrabajoForm(forms.ModelForm):
    class Meta:
        model = OrdenTrabajo
        fields = [
            'nro_ot', 'descripcion', 'fecha_solicitud', 'vehiculo',
            'proveedor'
        ]
        widgets = {
            'nro_ot': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'fecha_solicitud': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'vehiculo': forms.Select(attrs={'class': 'form-control'}),
            'proveedor': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'nro_ot': 'Número de Orden de Trabajo',
            'descripcion': 'Descripción del trabajo solicitado',
            'fecha_solicitud': 'Fecha de Solicitud',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.fecha_solicitud:
            self.fields['fecha_solicitud'].widget.attrs['value'] = self.instance.fecha_solicitud.strftime('%Y-%m-%d')
        
        proveedores = Q(es_taller=True, activo=True)
        if self.instance.pk:
            proveedores |= Q(pk=self.instance.proveedor_id)
        self.fields['proveedor'].queryset = Proveedor.objects.filter(proveedores).order_by('nombre_fantasia')
