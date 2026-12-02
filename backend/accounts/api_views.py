from decimal import Decimal, InvalidOperation

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.utils.dateparse import parse_date

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.authentication import TokenAuthentication
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import (
    Socio,
    Cobro,
    Producto,
    MovimientoInventario,
)

from .serializers import (
    SocioSerializer,
    CobroSerializer,
)

User = get_user_model()


# ==================================================
# PERMISO: ADMINISTRADOR GIMM
# ==================================================

class EsAdministradorGIMM(BasePermission):

    message = "No tienes permisos para consultar este reporte."

    def has_permission(self, request, view):

        usuario = request.user

        if not usuario or not usuario.is_authenticated:
            return False

        if not usuario.is_active:
            return False

        perfil = getattr(usuario, 'profile', None)

        if perfil is None:
            return False

        if not perfil.active:
            return False

        return perfil.role == 'ADMIN'


# ==================================================
# API DE SOCIOS
# ==================================================

class SocioListCreateAPIView(generics.ListCreateAPIView):

    queryset = Socio.objects.all().order_by('-id')

    serializer_class = SocioSerializer

    permission_classes = [IsAuthenticated]


class SocioDetailAPIView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Socio.objects.all()

    serializer_class = SocioSerializer

    permission_classes = [IsAuthenticated]


# ==================================================
# API DE COBROS
# ==================================================

class CobroListCreateAPIView(generics.ListCreateAPIView):

    queryset = Cobro.objects.select_related(
        'socio'
    ).all().order_by('-id')

    serializer_class = CobroSerializer

    permission_classes = [IsAuthenticated]


# ==================================================
# API DE CONSULTA Y EDICION DE COBROS
# ==================================================

class CobroDetailAPIView(generics.RetrieveUpdateAPIView):

    queryset = Cobro.objects.select_related(
        'socio'
    ).all()

    serializer_class = CobroSerializer

    permission_classes = [IsAuthenticated]

    authentication_classes = [TokenAuthentication]


# ==================================================
# REPORTE DE USUARIOS - API MOVIL
# ==================================================

class ReporteUsuariosAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [
        IsAuthenticated,
        EsAdministradorGIMM
    ]

    def get(self, request):

        try:

            usuarios = User.objects.select_related(
                'profile'
            ).all().order_by('username')

            buscar = request.query_params.get(
                'buscar', ''
            ).strip()

            if buscar:

                usuarios = usuarios.filter(
                    Q(username__icontains=buscar) |
                    Q(first_name__icontains=buscar) |
                    Q(last_name__icontains=buscar) |
                    Q(email__icontains=buscar)
                ).distinct()

            lista_usuarios = []

            for usuario in usuarios:

                perfil = getattr(usuario, 'profile', None)

                telefono = perfil.phone if perfil else ''

                rol = perfil.role if perfil else 'SIN PERFIL'

                perfil_activo = perfil.active if perfil else False

                activo = usuario.is_active and perfil_activo

                lista_usuarios.append({

                    'id': usuario.id,

                    'username': usuario.username,

                    'nombres': usuario.first_name,

                    'apellidos': usuario.last_name,

                    'email': usuario.email,

                    'telefono': telefono,

                    'rol': rol,

                    'estado': (
                        'ACTIVO' if activo else 'INACTIVO'
                    ),

                    'fecha_registro': (
                        usuario.date_joined.isoformat()
                        if usuario.date_joined else None
                    ),

                    'ultimo_acceso': (
                        usuario.last_login.isoformat()
                        if usuario.last_login else None
                    )

                })

            total_usuarios = len(lista_usuarios)

            usuarios_activos = sum(
                1 for usuario in lista_usuarios
                if usuario['estado'] == 'ACTIVO'
            )

            usuarios_inactivos = (
                total_usuarios - usuarios_activos
            )

            return Response({

                'success': True,

                'mensaje': 'Reporte de usuarios obtenido correctamente.',

                'total_usuarios': total_usuarios,

                'usuarios_activos': usuarios_activos,

                'usuarios_inactivos': usuarios_inactivos,

                'usuarios': lista_usuarios

            }, status=status.HTTP_200_OK)

        except Exception:

            return Response({

                'success': False,

                'mensaje': 'Error al generar el reporte de usuarios.'

            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================================================
# REPORTE DE SOCIOS - API MOVIL
# ==================================================

class ReporteSociosAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [
        IsAuthenticated,
        EsAdministradorGIMM
    ]

    def get(self, request):

        socios = Socio.objects.all().order_by(
            'apellidos', 'nombres'
        )

        buscar = request.query_params.get(
            'buscar', ''
        ).strip()

        if buscar:

            socios = socios.filter(
                Q(nombres__icontains=buscar) |
                Q(apellidos__icontains=buscar) |
                Q(cedula__icontains=buscar) |
                Q(telefono__icontains=buscar) |
                Q(email__icontains=buscar)
            )

        estado = request.query_params.get(
            'estado', ''
        ).upper()

        if estado == 'ACTIVO':
            socios = socios.filter(activo=True)

        elif estado == 'INACTIVO':
            socios = socios.filter(activo=False)

        total = socios.count()

        activos = socios.filter(activo=True).count()

        inactivos = socios.filter(activo=False).count()

        lista_socios = []

        for socio in socios:

            lista_socios.append({

                'id': socio.id,

                'nombres': socio.nombres,

                'apellidos': socio.apellidos,

                'cedula': socio.cedula,

                'telefono': socio.telefono,

                'email': socio.email,

                'fecha_nacimiento': (
                    socio.fecha_nacimiento.isoformat()
                    if socio.fecha_nacimiento else None
                ),

                'fecha_registro': (
                    socio.fecha_registro.isoformat()
                    if socio.fecha_registro else None
                ),

                'estado': (
                    'ACTIVO' if socio.activo else 'INACTIVO'
                )

            })

        return Response({

            'success': True,

            'mensaje': 'Reporte de socios obtenido correctamente.',

            'total_socios': total,

            'socios_activos': activos,

            'socios_inactivos': inactivos,

            'socios': lista_socios

        }, status=status.HTTP_200_OK)


# ==================================================
# REPORTE DE COBROS - API MOVIL
# ==================================================

class ReporteCobrosAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [
        IsAuthenticated,
        EsAdministradorGIMM
    ]

    def get(self, request):

        cobros = Cobro.objects.select_related(
            'socio'
        ).all().order_by('-fecha_cobro', '-id')

        buscar = request.query_params.get(
            'buscar', ''
        ).strip()

        if buscar:

            cobros = cobros.filter(
                Q(socio__nombres__icontains=buscar) |
                Q(socio__apellidos__icontains=buscar) |
                Q(socio__cedula__icontains=buscar) |
                Q(concepto__icontains=buscar)
            )

        estado = request.query_params.get(
            'estado', ''
        ).upper()

        if estado in ['PAGADO', 'PENDIENTE', 'ANULADO']:

            cobros = cobros.filter(estado=estado)

        fecha_desde_texto = request.query_params.get(
            'fecha_desde'
        )

        fecha_hasta_texto = request.query_params.get(
            'fecha_hasta'
        )

        if fecha_desde_texto:

            fecha_desde = parse_date(fecha_desde_texto)

            if fecha_desde is None:

                return Response({

                    'success': False,

                    'mensaje': 'La fecha_desde no tiene un formato válido.'

                }, status=status.HTTP_400_BAD_REQUEST)

            cobros = cobros.filter(
                fecha_cobro__date__gte=fecha_desde
            )

        if fecha_hasta_texto:

            fecha_hasta = parse_date(fecha_hasta_texto)

            if fecha_hasta is None:

                return Response({

                    'success': False,

                    'mensaje': 'La fecha_hasta no tiene un formato válido.'

                }, status=status.HTTP_400_BAD_REQUEST)

            cobros = cobros.filter(
                fecha_cobro__date__lte=fecha_hasta
            )

        estadisticas = cobros.aggregate(

            total_cobros=Count('id'),

            total_pagado=Sum(
                'valor',
                filter=Q(estado='PAGADO')
            ),

            total_pendiente=Sum(
                'valor',
                filter=Q(estado='PENDIENTE')
            ),

            total_anulado=Sum(
                'valor',
                filter=Q(estado='ANULADO')
            )

        )

        lista_cobros = []

        for cobro in cobros:

            lista_cobros.append({

                'id': cobro.id,

                'socio_id': cobro.socio.id,

                'socio_nombre': (
                    f'{cobro.socio.nombres} '
                    f'{cobro.socio.apellidos}'
                ),

                'socio_cedula': cobro.socio.cedula,

                'concepto': cobro.concepto,

                'fecha_cobro': cobro.fecha_cobro.isoformat(),

                'fecha_vencimiento': (
                    cobro.fecha_vencimiento.isoformat()
                    if cobro.fecha_vencimiento else None
                ),

                'valor': str(cobro.valor),

                'metodo_pago': cobro.metodo_pago,

                'estado': cobro.estado,

                'observacion': cobro.observacion

            })

        return Response({

            'success': True,

            'mensaje': 'Reporte de cobros obtenido correctamente.',

            'total_cobros': estadisticas['total_cobros'],

            'total_pagado': str(
                estadisticas['total_pagado'] or 0
            ),

            'total_pendiente': str(
                estadisticas['total_pendiente'] or 0
            ),

            'total_anulado': str(
                estadisticas['total_anulado'] or 0
            ),

            'cobros': lista_cobros

        }, status=status.HTTP_200_OK)


# ==================================================
# REPORTE DE INVENTARIOS - API MOVIL
# ==================================================

class ReporteInventariosAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [
        IsAuthenticated,
        EsAdministradorGIMM
    ]

    def get(self, request):

        productos = Producto.objects.all().order_by('nombre')

        datos = []

        total_productos = productos.count()

        total_stock = Decimal('0')

        for producto in productos:

            stock = producto.stock or Decimal('0')

            total_stock += stock

            datos.append({

                'id': producto.id,

                'codigo': producto.codigo,

                'nombre': producto.nombre,

                'stock': str(stock),

                'unidad': producto.unidad_medida,

                'precio_compra': str(producto.precio_compra),

                'precio_venta': str(producto.precio_venta),

                'stock_minimo': str(producto.stock_minimo),

                'activo': producto.activo

            })

        return Response({

            'success': True,

            'mensaje': 'Reporte de inventario obtenido correctamente.',

            'total_productos': total_productos,

            'total_stock': str(total_stock),

            'productos': datos

        }, status=status.HTTP_200_OK)


# ==================================================
# API PARA EGRESO DE INVENTARIO
# ==================================================

class EgresoInventarioAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [IsAuthenticated]

    def post(self, request):

        producto_id = request.data.get('producto_id')

        cantidad_recibida = request.data.get('cantidad')

        motivo = request.data.get(
            'motivo', ''
        ).strip()

        observacion = request.data.get(
            'observacion', ''
        ).strip()

        # VALIDAR PRODUCTO

        if not producto_id:

            return Response({

                'success': False,

                'error': 'Debe seleccionar un producto.'

            }, status=status.HTTP_400_BAD_REQUEST)

        # VALIDAR CANTIDAD

        try:

            cantidad = Decimal(str(cantidad_recibida))

        except (InvalidOperation, TypeError, ValueError):

            return Response({

                'success': False,

                'error': 'La cantidad ingresada no es válida.'

            }, status=status.HTTP_400_BAD_REQUEST)

        if not cantidad.is_finite() or cantidad <= 0:

            return Response({

                'success': False,

                'error': 'La cantidad debe ser mayor que cero.'

            }, status=status.HTTP_400_BAD_REQUEST)

        if cantidad.as_tuple().exponent < -2:

            return Response({

                'success': False,

                'error': 'La cantidad admite máximo dos decimales.'

            }, status=status.HTTP_400_BAD_REQUEST)

        if not motivo:

            return Response({

                'success': False,

                'error': 'Debe indicar el motivo de la salida.'

            }, status=status.HTTP_400_BAD_REQUEST)

        # REGISTRAR EGRESO Y ACTUALIZAR STOCK

        try:

            with transaction.atomic():

                producto = Producto.objects.select_for_update().get(
                    pk=producto_id,
                    activo=True
                )

                if producto.stock < cantidad:

                    return Response({

                        'success': False,

                        'error': 'Stock insuficiente.',

                        'stock_disponible': str(producto.stock)

                    }, status=status.HTTP_400_BAD_REQUEST)

                producto.stock -= cantidad

                producto.save(update_fields=['stock'])

                movimiento = MovimientoInventario.objects.create(

                    producto=producto,

                    tipo_movimiento='SALIDA',

                    cantidad=cantidad,

                    motivo=motivo,

                    observacion=observacion,

                    usuario=request.user

                )

            return Response({

                'success': True,

                'mensaje': 'Salida de inventario registrada correctamente.',

                'movimiento_id': movimiento.id,

                'producto_id': producto.id,

                'producto': producto.nombre,

                'cantidad': str(cantidad),

                'stock_actual': str(producto.stock)

            }, status=status.HTTP_201_CREATED)

        except Producto.DoesNotExist:

            return Response({

                'success': False,

                'error': 'El producto no existe o está inactivo.'

            }, status=status.HTTP_404_NOT_FOUND)