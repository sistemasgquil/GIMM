# LINEA DE CODIGO PARA SQLLITE APLICACION DE ESCRITORIO.
from django.views.generic import RedirectView
# Configuración de URLs del proyecto GIMM eb y movil NOVIEMBRE 2026

from django.contrib import admin
from django.urls import path, include

from rest_framework.authtoken.views import obtain_auth_token

from accounts.views import (
    login_view,
    logout_view,
    lista_socios,
    nuevo_socio,
    editar_socio,
    cambiar_estado_socio,
    lista_cobros,
    nuevo_cobro,
    comprobante_cobro,
    pdf_cobro,
    enviar_email_cobro,
    lista_tipos_articulo,
    nuevo_tipo_articulo,
    editar_tipo_articulo,
    cambiar_estado_tipo_articulo,
    lista_categorias_articulo,
    nuevo_categoria_articulo,
    editar_categoria_articulo,
    cambiar_estado_categoria_articulo,
    lista_productos,
    nuevo_producto,
    editar_producto,
    cambiar_estado_producto,
    lista_movimientos,
    reporte_usuarios,
    reporte_cobros,
    reporte_socios,
    reporte_inventario,
    lista_entrenamientos,
    nuevo_entrenamiento,
    nueva_programacion,
    calendario_entrenamientos,
    gestionar_sesion,
    lista_usuarios,
    nuevo_usuario,
    editar_usuario,
    cambiar_estado_usuario,
    cambiar_password_usuario,
    eliminar_sesion,
    reporte_entrenamientos,
)

urlpatterns = [
    
     # Página principal de GIMM
    path('', RedirectView.as_view(url='/socios/', permanent=False)),
    # Administración
    path('admin/', admin.site.urls),

    # Autenticación web
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),

    # Socios
    path('socios/', lista_socios, name='lista_socios'),
    path('socios/nuevo/', nuevo_socio, name='nuevo_socio'),
    path('socios/editar/<int:id>/', editar_socio, name='editar_socio'),
    path('socios/estado/<int:id>/', cambiar_estado_socio, name='cambiar_estado_socio'),

    # Cobros
    path('cobros/', lista_cobros, name='lista_cobros'),
    path('cobros/nuevo/', nuevo_cobro, name='nuevo_cobro'),
    path('cobros/comprobante/<int:id>/', comprobante_cobro, name='comprobante_cobro'),
    path('cobros/pdf/<int:id>/', pdf_cobro, name='pdf_cobro'),
    path('cobros/enviar-email/<int:id>/', enviar_email_cobro, name='enviar_email_cobro'),

    # Inventario: tipos
    path('inventario/tipos/', lista_tipos_articulo, name='lista_tipos_articulo'),
    path('inventario/tipos/nuevo/', nuevo_tipo_articulo, name='nuevo_tipo_articulo'),
    path('inventario/tipos/editar/<int:id>/', editar_tipo_articulo, name='editar_tipo_articulo'),
    path('inventario/tipos/estado/<int:id>/', cambiar_estado_tipo_articulo, name='cambiar_estado_tipo_articulo'),

    # Inventario: categorías
    path('inventario/categorias/', lista_categorias_articulo, name='lista_categorias_articulo'),
    path('inventario/categorias/nuevo/', nuevo_categoria_articulo, name='nuevo_categoria_articulo'),
    path('inventario/categorias/editar/<int:id>/', editar_categoria_articulo, name='editar_categoria_articulo'),
    path('inventario/categorias/estado/<int:id>/', cambiar_estado_categoria_articulo, name='cambiar_estado_categoria_articulo'),

    # Inventario: productos
    path('inventario/productos/', lista_productos, name='lista_productos'),
    path('inventario/productos/nuevo/', nuevo_producto, name='nuevo_producto'),
    path('inventario/productos/editar/<int:id>/', editar_producto, name='editar_producto'),
    path('inventario/productos/estado/<int:id>/', cambiar_estado_producto, name='cambiar_estado_producto'),

    # Movimientos de inventario
    path('inventario/movimientos/', lista_movimientos, name='lista_movimientos'),

    # Reportes
    path('reportes/usuarios/', reporte_usuarios, name='reporte_usuarios'),
    path('reportes/cobros/', reporte_cobros, name='reporte_cobros'),
    path(
        'reportes/socios/',
        reporte_socios,
        name='reporte_socios'
        ),
    path(
        'reportes/inventario/',
        reporte_inventario,
        name='reporte_inventario',
    ),
    # API REST para Flutter lineas de código para la API REST- MOVIL
    path('api/', include('accounts.api_urls')),
    path('api/token/', obtain_auth_token, name='api_token'),
    
    # ======================================================
    # ENTRENAMIENTOS
    # ======================================================

    path(
        'entrenamientos/',
        lista_entrenamientos,
        name='lista_entrenamientos'
    ),

    path(
        'entrenamientos/nuevo/',
        nuevo_entrenamiento,
        name='nuevo_entrenamiento'
    ),

    path(
        'entrenamientos/programacion/',
        nueva_programacion,
        name='nueva_programacion'
    ),

    path(
        'entrenamientos/calendario/',
        calendario_entrenamientos,
        name='calendario_entrenamientos'
    ),
    path(
        'entrenamientos/sesion/<int:horario_id>/',
        gestionar_sesion,
        name='gestionar_sesion',
    ),
        # MANTENIMIENTO DE USUARIOS
    path('usuarios/', lista_usuarios, name='lista_usuarios'),
    path('usuarios/nuevo/', nuevo_usuario, name='nuevo_usuario'),
    path('usuarios/editar/<int:usuario_id>/', editar_usuario, name='editar_usuario'),
    path('usuarios/estado/<int:usuario_id>/', cambiar_estado_usuario, name='cambiar_estado_usuario'),
    path('usuarios/password/<int:usuario_id>/', cambiar_password_usuario, name='cambiar_password_usuario'),
    path(
    'entrenamientos/sesion/<int:horario_id>/eliminar/',
    eliminar_sesion,
    name='eliminar_sesion',
        ),
    path(
    'reportes/entrenamientos/',
    reporte_entrenamientos,
    name='reporte_entrenamientos',
        ),    
]

