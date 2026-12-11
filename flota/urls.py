from django.urls import path
from . import views  # Importa a partir de flota/views/__init__.py

urlpatterns = [
    # Autenticación
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Usuarios
    path('usuarios/registrar/', views.registrar_usuario, name='registrar_usuario'),
    path('usuarios/listar/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/modificar/<str:rut>/', views.modificar_usuario, name='modificar_usuario'),
    path('usuarios/deshabilitar/<str:rut>/', views.deshabilitar_usuario, name='deshabilitar_usuario'),
    
    # Vehículos
    path('vehiculos/registrar/', views.registrar_vehiculo, name='registrar_vehiculo'),
    path('vehiculos/listar/', views.listar_flota, name='listar_flota'),
    path('vehiculos/disponibilidad/', views.disponibilidad_flota, name='disponibilidad_flota'),
    path('vehiculos/costo-km/', views.costo_por_kilometro, name='costo_por_kilometro'),
    path('vehiculos/gastos-mantenimientos/', views.gastos_mantenimientos, name='gastos_mantenimientos'),
    path('alertas/', views.alertas, name='alertas'),
    path('alertas/accion/<int:id>/', views.registrar_accion_alerta_view, name='registrar_accion_alerta'),
    path('alertas/eliminar/<int:id>/', views.eliminar_alerta, name='eliminar_alerta'),
    path('alertas/presupuesto/eliminar/<int:id>/', views.eliminar_alerta_presupuesto, name='eliminar_alerta_presupuesto'),
    # Con parámetros
    path('vehiculos/<str:patente>/', views.ficha_vehiculo, name='ficha_vehiculo'),
    path('vehiculos/modificar/<str:patente>/', views.modificar_vehiculo, name='modificar_vehiculo'),
    path('vehiculos/estado/<str:patente>/', views.actualizar_estado_vehiculo, name='actualizar_estado_vehiculo'),
    
    # Bitácoras y viajes
    path('bitacora/acceso-inteligente/', views.acceso_bitacora, name='bitacora_inteligente'),
    path('bitacora/cerrar/<int:id>/', views.cerrar_hoja_ruta, name='cerrar_hoja_ruta'),
    path('bitacoras/registrar/', views.registrar_bitacora, name='registrar_bitacora'),
    path('bitacoras/listar/', views.listar_bitacoras, name='listar_bitacoras'),
    path('bitacoras/modificar/<int:id>/', views.modificar_bitacora, name='modificar_bitacora'),
    path('bitacoras/eliminar/<int:id>/', views.eliminar_bitacora, name='eliminar_bitacora'),
    path('bitacoras/detalle/<int:id>/', views.detalle_bitacora, name='detalle_bitacora'),
    path('combustible/registrar/', views.registrar_carga_combustible, name='registrar_carga_combustible'),
    path('combustible/editar/<int:id>/', views.editar_carga_combustible, name='editar_carga_combustible'),
    path('combustible/eliminar/<int:id>/', views.eliminar_carga_combustible, name='eliminar_carga_combustible'),
    path('combustible/listar/', views.listar_cargas_combustible, name='listar_cargas_combustible'),
    path('incidentes/registrar/', views.registrar_incidente, name='registrar_incidente'),
    path('incidentes/listar/', views.listar_incidentes, name='listar_incidentes'),
    path('bitacoras/<int:id>/agregar-viaje/', views.agregar_viaje, name='agregar_viaje'),
    path('viajes/modificar/<int:id>/', views.modificar_viaje, name='modificar_viaje'),
    path('viajes/eliminar/<int:id>/', views.eliminar_viaje, name='eliminar_viaje'),
    path('historial/', views.historial_conductor, name='historial_conductor'),
    path('bitacora/reabrir/<int:id>/', views.reabrir_bitacora, name='reabrir_bitacora'),
    
    # Mantenimiento: registro unificado desde calendario (preventivo y correctivo)
    path('mantenimientos/programar/', views.programar_mantenimiento, name='programar_mantenimiento'),
    path('mantenimientos/listar/', views.listar_mantenimientos, name='listar_mantenimientos'),
    path('mantenimientos/detalle/<int:id>/', views.detalle_mantenimiento, name='detalle_mantenimiento'),
    path('mantenimientos/calendario/', views.calendario_mantenciones, name='calendario_mantenciones'),
    # Con parámetros
    path('mantenimientos/editar/<int:id>/', views.editar_mantenimiento, name='editar_mantenimiento'),
    path('mantenimientos/finalizar/<int:id>/', views.finalizar_mantenimiento, name='finalizar_mantenimiento'),
    path('mantenimientos/eliminar/<int:id>/', views.eliminar_mantenimiento, name='eliminar_mantenimiento'),
    path('mantenimientos/cambiar-estado/<int:id>/', views.cambiar_estado_mantenimiento, name='cambiar_estado_mantenimiento'),

    # Panel de control
    path('panel-control/', views.panel_control, name='panel_control'),
    
    # Presupuesto
    path('presupuestos/registrar/', views.registrar_presupuesto, name='registrar_presupuesto'),
    path('presupuestos/listar/', views.listar_presupuestos, name='listar_presupuestos'),
    path('presupuestos/<int:id>/desglose/', views.desglose_presupuesto, name='desglose_presupuesto'),
    # Con parámetro
    path('presupuestos/modificar/<int:id>/', views.modificar_presupuesto, name='modificar_presupuesto'),
    path('presupuestos/deshabilitar/<int:id>/', views.deshabilitar_presupuesto, name='deshabilitar_presupuesto'),
    
    # Reportes y Panel de control
    path('reportes/', views.reportes, name='reportes'),
    path('reportes/disponibilidad/', views.reporte_disponibilidad, name='reporte_disponibilidad'),
    path('reportes/historial/<str:patente>/', views.reporte_historial_unidad, name='reporte_historial_unidad'),
    
    # Arriendo
    path('arriendos/', views.listar_arriendos, name='listar_arriendos'),
    path('arriendos/registrar/', views.registrar_arriendo, name='registrar_arriendo'),
    path('arriendos/editar/<int:id>/', views.editar_arriendo, name='editar_arriendo'),
    path('arriendos/<int:id>/fecha-fin/', views.actualizar_fecha_fin_arriendo, name='actualizar_fecha_fin_arriendo'),
    path('arriendos/finalizar/<int:id>/', views.finalizar_arriendo, name='finalizar_arriendo'),
    path('arriendos/deshabilitar/<int:id>/', views.deshabilitar_arriendo, name='deshabilitar_arriendo'),
    path('arriendos/habilitar/<int:id>/', views.habilitar_arriendo, name='habilitar_arriendo'),
    path('arriendos/eliminar/<int:id>/', views.eliminar_arriendo, name='eliminar_arriendo'),
    
    # Proveedores
    path('tripulacion/listar/', views.listar_tripulacion, name='listar_tripulacion'),
    path('tripulacion/modificar/<int:id>/', views.modificar_tripulacion, name='modificar_tripulacion'),
    path('tripulacion/eliminar/<int:id>/', views.eliminar_tripulacion, name='eliminar_tripulacion'),
    path('direcciones/listar/', views.listar_direcciones, name='listar_direcciones'),
    path('direcciones/modificar/<int:id>/', views.modificar_direccion, name='modificar_direccion'),
    path('direcciones/eliminar/<int:id>/', views.eliminar_direccion, name='eliminar_direccion'),
    path('proveedores/listar/', views.listar_proveedores, name='listar_proveedores'),
    path('proveedores/registrar/', views.registrar_proveedor, name='registrar_proveedor'),
    # Con parámetros
    path('proveedores/modificar/<int:id>/', views.modificar_proveedor, name='modificar_proveedor'),
    path('proveedores/habilitar/<int:id>/', views.habilitar_proveedor, name='habilitar_proveedor'),
    path('proveedores/deshabilitar/<int:id>/', views.deshabilitar_proveedor, name='deshabilitar_proveedor'),
    
    # Órdenes de compra
    path('ordenes-compra/importar/', views.importar_orden_compra, name='importar_oc'),
    path('ordenes-compra/registrar/', views.registrar_orden_compra, name='registrar_orden_compra'),
    path('ordenes-compra/listar/', views.listar_ordenes_compra, name='listar_ordenes_compra'),
    # Con parámetros
    path('ordenes-compra/modificar/<int:id>/', views.modificar_orden_compra, name='modificar_orden_compra'),
    path('ordenes-compra/eliminar/<int:id>/', views.eliminar_orden_compra, name='eliminar_orden_compra'),
    path('ordenes-compra/detalle/<int:id>/', views.detalle_orden_compra, name='detalle_orden_compra'),
    
    # Órdenes de trabajo
    path('ordenes-trabajo/registrar/', views.registrar_orden_trabajo, name='registrar_orden_trabajo'),
    path('ordenes-trabajo/listar/', views.listar_ordenes_trabajo, name='listar_ordenes_trabajo'),
    # Con parámetros
    path('ordenes-trabajo/modificar/<int:id>/', views.modificar_orden_trabajo, name='modificar_orden_trabajo'),
    path('ordenes-trabajo/eliminar/<int:id>/', views.eliminar_orden_trabajo, name='eliminar_orden_trabajo'),
    path('ordenes-trabajo/detalle/<int:id>/', views.detalle_orden_trabajo, name='detalle_orden_trabajo'),
    # API
    path('api/orden-trabajo/<int:id>/', views.api_orden_trabajo, name='api_orden_trabajo'),
    
    # Exportaciones
    path('exportar/traslados/', views.exportar_traslados_form, name='exportar_traslados_form'),
    path('exportar/viajes/', views.exportar_consolidado_viajes, name='exportar_viajes'),
    
    # APIs
    path('api/vehiculos-kilometraje/', views.api_vehiculos_kilometraje, name='api_vehiculos_kilometraje'),
    path('api/alertas-count/', views.api_alertas_count, name='api_alertas_count'),
    path('api/verificar-presupuesto/', views.api_verificar_presupuesto, name='api_verificar_presupuesto'),
    path('api/mantenimientos/', views.api_mantenimientos, name='api_mantenimientos'),
]


