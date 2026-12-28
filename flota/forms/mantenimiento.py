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
from ..services.presupuesto import validar_presupuesto_disponible
from ..validators import validar_rut_chileno, normalizar_rut

class MantenimientoForm(forms.ModelForm):
    class Meta:
        model = Mantenimiento
        fields = [
            'vehiculo', 'tipo_mantencion', 'fecha_ingreso', 'fecha_salida',
            'km_al_ingreso', 'descripcion_trabajo',
            'costo_estimado', 'costo_mano_obra', 'costo_repuestos', 'costo_materiales',
            'proveedor', 'orden_trabajo', 'cuenta_presupuestaria'
        ]
        widgets = {
            'vehiculo': forms.Select(attrs={'class': 'form-control'}),
            'tipo_mantencion': forms.Select(attrs={'class': 'form-control'}),
            'fecha_ingreso': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'fecha_salida': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'km_al_ingreso': forms.NumberInput(attrs={'class': 'form-control'}),
            'descripcion_trabajo': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'costo_estimado': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'costo_mano_obra': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'costo_repuestos': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'costo_materiales': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'proveedor': forms.Select(attrs={'class': 'form-control'}),
            'orden_trabajo': forms.Select(attrs={'class': 'form-control'}),
            'cuenta_presupuestaria': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Si es un nuevo mantenimiento, verificar presupuesto
        if not self.instance.pk:
            # Mostrar advertencia si no hay presupuesto
            self.fields['vehiculo'].widget.attrs['onchange'] = 'verificarPresupuesto(this.value)'
            self.fields['cuenta_presupuestaria'].widget.attrs['onchange'] = 'verificarPresupuesto()'

        # Formatear fechas para input type="date" (YYYY-MM-DD)
        if self.instance.pk:
            if self.instance.fecha_ingreso:
                fecha_ingreso_str = self.instance.fecha_ingreso.strftime('%Y-%m-%d')
                self.fields['fecha_ingreso'].initial = fecha_ingreso_str
                self.fields['fecha_ingreso'].widget.attrs['value'] = fecha_ingreso_str
                self.fields['fecha_ingreso'].widget.attrs['data-initial-value'] = fecha_ingreso_str
            if self.instance.fecha_salida:
                fecha_salida_str = self.instance.fecha_salida.strftime('%Y-%m-%d')
                self.fields['fecha_salida'].initial = fecha_salida_str
                self.fields['fecha_salida'].widget.attrs['value'] = fecha_salida_str
                self.fields['fecha_salida'].widget.attrs['data-initial-value'] = fecha_salida_str
            
        # Mostrar órdenes del vehículo actual al editar y conservar cualquier orden
        # ya asociada. En POST, usar el vehículo enviado para validar la selección.
        if 'vehiculo' in self.fields:
            vehiculo_id = None
            if self.is_bound:
                vehiculo_id = self.data.get('vehiculo')
            elif self.instance.pk and self.instance.vehiculo_id:
                vehiculo_id = self.instance.vehiculo_id

            if vehiculo_id:
                try:
                    self.fields['orden_trabajo'].queryset = OrdenTrabajo.objects.filter(
                        vehiculo_id=vehiculo_id
                    )
                except (ValueError, TypeError):
                    self.fields['orden_trabajo'].queryset = OrdenTrabajo.objects.none()
            else:
                self.fields['orden_trabajo'].queryset = OrdenTrabajo.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        vehiculo = cleaned_data.get('vehiculo')
        cuenta_presupuestaria = cleaned_data.get('cuenta_presupuestaria')
        fecha_ingreso = cleaned_data.get('fecha_ingreso')
        costo_estimado = cleaned_data.get('costo_estimado', 0)
        costo_total_real = cleaned_data.get('costo_total_real', 0)
        
        # Validar que se seleccione un vehículo arrendado existente, o se proporcione uno nuevo
        vehiculo = cleaned_data.get('vehiculo')
        orden_trabajo = cleaned_data.get('orden_trabajo')
        
        if orden_trabajo and vehiculo and orden_trabajo.vehiculo != vehiculo:
            raise forms.ValidationError(
                f'La Orden de Trabajo {orden_trabajo.nro_ot} corresponde al vehículo '
                f'{orden_trabajo.vehiculo.patente}, no a {vehiculo.patente}.'
            )
        
        if not self.instance.pk and vehiculo and cuenta_presupuestaria and fecha_ingreso:
            monto_a_validar = costo_total_real if costo_total_real > 0 else costo_estimado
            ok, mensaje, _ = validar_presupuesto_disponible(
                cuenta_presupuestaria, fecha_ingreso.year, monto_a_validar
            )
            if not ok:
                raise forms.ValidationError(mensaje)
        
        return cleaned_data


class ProgramarMantenimientoForm(forms.ModelForm):
    class Meta:
        model = Mantenimiento
        fields = [
            'vehiculo', 'fecha_ingreso', 'fecha_programada', 'km_al_ingreso', 
            'proveedor', 'orden_trabajo', 'descripcion_trabajo', 
            'costo_estimado', 'cuenta_presupuestaria'
        ]
        widgets = {
            'vehiculo': forms.Select(attrs={'class': 'form-control'}),
            'fecha_ingreso': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_programada': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'km_al_ingreso': forms.NumberInput(attrs={'class': 'form-control'}),
            'proveedor': forms.Select(attrs={'class': 'form-control'}),
            'orden_trabajo': forms.Select(attrs={'class': 'form-control'}),
            'descripcion_trabajo': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'costo_estimado': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'cuenta_presupuestaria': forms.Select(attrs={'class': 'form-control'}),
        }

    # Costo estimado y fecha_programada son opcionales
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['costo_estimado'].required = False
        self.fields['fecha_programada'].required = False
        self.fields['descripcion_trabajo'].required = False
        self.fields['fecha_programada'].help_text = "Fecha en que se programó realizar el mantenimiento (para alertas por tiempo)"
        if self.instance.pk:
            if self.instance.fecha_ingreso:
                self.fields['fecha_ingreso'].widget.attrs['value'] = self.instance.fecha_ingreso.strftime('%Y-%m-%d')
            if self.instance.fecha_programada:
                self.fields['fecha_programada'].widget.attrs['value'] = self.instance.fecha_programada.strftime('%Y-%m-%d')


    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo_mantencion')
        vehiculo = cleaned_data.get('vehiculo')
        cuenta_presupuestaria = cleaned_data.get('cuenta_presupuestaria')
        fecha_ingreso = cleaned_data.get('fecha_ingreso')
        costo_estimado = cleaned_data.get('costo_estimado') or 0
        orden_trabajo = cleaned_data.get('orden_trabajo')
        if orden_trabajo and not orden_trabajo.proveedor.activo:
            self.add_error('orden_trabajo', 'El proveedor de la OT está inactivo. Revise la OT antes de programar el mantenimiento.')

        # Para filtro dinámico de opciones de cuentas
        if tipo and vehiculo and cuenta_presupuestaria:
            criticidad = vehiculo.criticidad
            if not cuenta_valida_para_mantenimiento(cuenta_presupuestaria, tipo, criticidad):
                raise forms.ValidationError(
                    f"La cuenta {cuenta_presupuestaria.codigo} no corresponde a un "
                    f"mantenimiento {tipo} para un vehículo {criticidad.lower()}."
                )

        if vehiculo and cuenta_presupuestaria and fecha_ingreso and costo_estimado > 0:
            ok, mensaje, _ = validar_presupuesto_disponible(
                cuenta_presupuestaria, fecha_ingreso.year, costo_estimado
            )
            if not ok:
                raise forms.ValidationError(mensaje)

        return cleaned_data

    def clean_costo_estimado(self):
        costo = self.cleaned_data.get('costo_estimado')
        if costo is None:
            return 0
        if costo < 0:
            raise forms.ValidationError('El costo estimado no puede ser negativo.')
        return costo

class FinalizarMantenimientoForm(forms.ModelForm):
    class Meta:
        model = Mantenimiento
        fields = [
            'fecha_salida', 
            'descripcion_trabajo',
            'costo_mano_obra', 
            'costo_repuestos',
            'costo_materiales',
            'orden_compra',
            'archivo_adjunto'
        ]
        widgets = {
            'fecha_salida': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'descripcion_trabajo': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'costo_mano_obra': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'costo_repuestos': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'costo_materiales': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'orden_compra': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Orden de Compra obligatoria para cierre administrativo
        self.fields['orden_compra'].required = True
        self.fields['orden_compra'].help_text = 'Obligatorio para cerrar el mantenimiento.'
        self.fields['orden_compra'].queryset = OrdenCompra.objects.filter(
            vehiculo_id=self.instance.vehiculo_id,
            proveedor_id=self.instance.proveedor_id,
        ).filter(
            Q(estado__iexact='EMITIDA') | Q(estado__iexact='ACEPTADA')
        ).filter(
            Q(orden_trabajo__isnull=True) | Q(orden_trabajo_id=self.instance.orden_trabajo_id)
        ).order_by('-fecha_emision')
        self.fields['costo_materiales'].required = False
        # Formatear fecha_salida para input type="date"
        if self.instance.pk and self.instance.fecha_salida:
            self.fields['fecha_salida'].widget.attrs['value'] = self.instance.fecha_salida.strftime('%Y-%m-%d')


    def clean(self):
        cleaned_data = super().clean()
        mano_obra = cleaned_data.get('costo_mano_obra') or 0
        repuestos = cleaned_data.get('costo_repuestos') or 0
        materiales = cleaned_data.get('costo_materiales') or 0
        orden_compra = cleaned_data.get('orden_compra') or self.instance.orden_compra_id
        
        if mano_obra + repuestos + materiales <= 0:
            raise forms.ValidationError("Debe ingresar los costos reales para finalizar el mantenimiento.")
        if not orden_compra:
            raise forms.ValidationError(
                "No se puede finalizar el mantenimiento sin Orden de Compra asociada. "
                "Seleccione la OC correspondiente."
            )
        return cleaned_data


