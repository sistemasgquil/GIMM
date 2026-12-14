from django.urls import path

from .api_views import (
    SocioListCreateAPIView,
    SocioDetailAPIView,

    CobroListCreateAPIView,
    CobroDetailAPIView,

    ReporteUsuariosAPIView,
    ReporteSociosAPIView,
    ReporteCobrosAPIView,
    ReporteInventariosAPIView,
    ReporteEntrenamientosAPIView,
    EgresoInventarioAPIView,
)


urlpatterns = [

    # ==========================================
    # API DE SOCIOS
    # ==========================================

    path(
        'socios/',
        SocioListCreateAPIView.as_view(),
        name='api_lista_socios'
    ),

    path(
        'socios/<int:pk>/',
        SocioDetailAPIView.as_view(),
        name='api_detalle_socio'
    ),


    # ==========================================
    # API DE COBROS
    # ==========================================

    path(
        'cobros/',
        CobroListCreateAPIView.as_view(),
        name='api_lista_cobros'
    ),

    path(
        'cobros/<int:pk>/',
        CobroDetailAPIView.as_view(),
        name='api_detalle_cobro'
    ),


    # ==========================================
    # REPORTES
    # ==========================================

    path(
        'reportes/usuarios/',
        ReporteUsuariosAPIView.as_view(),
        name='api_reporte_usuarios'
    ),

    path(
        'reportes/socios/',
        ReporteSociosAPIView.as_view(),
        name='api_reporte_socios'
    ),

    path(
        'reportes/cobros/',
        ReporteCobrosAPIView.as_view(),
        name='api_reporte_cobros'
    ),

    path(
        'reportes/inventarios/',
        ReporteInventariosAPIView.as_view(),
        name='api_reporte_inventarios'
    ),


    # ==========================================
    # MOVIMIENTOS DE INVENTARIO
    # ==========================================

    path(
        'inventario/movimientos/salida/',
        EgresoInventarioAPIView.as_view(),
        name='api_egreso_inventario'
    ),
        path(
        'reportes/entrenamientos/',
        ReporteEntrenamientosAPIView.as_view(),
        name='api_reporte_entrenamientos'
    ),

]