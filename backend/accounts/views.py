import logging
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from weasyprint import HTML
from django.utils import timezone

from .models import (
    Profile,
    Socio,
    Cobro,
    TipoArticulo,
    CategoriaArticulo,
    Producto,
    MovimientoInventario,
    Entrenamiento,
    ProgramacionRecurrente,
    HorarioEntrenamiento,
    AsignacionSocio,
    AsistenciaEntrenamiento,
)

logger = logging.getLogger(__name__)


# ==========================================================
# LOGIN
# ==========================================================

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        usuario = authenticate(
            request,
            username=username,
            password=password,
        )

        if usuario is not None:
            login(request, usuario)
            return redirect('lista_socios')

        return render(
            request,
            'accounts/login.html',
            {'error': 'Usuario o contraseña incorrectos'},
        )

    return render(request, 'accounts/login.html')


# ==========================================================
# LOGOUT
# ==========================================================

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')

    return redirect('lista_socios')


# ==========================================================
# SOCIOS
# ==========================================================

@login_required
def lista_socios(request):
    buscar = request.GET.get('buscar', '').strip()

    socios = Socio.objects.all()

    if buscar:
        socios = socios.filter(
            Q(nombres__icontains=buscar)
            | Q(apellidos__icontains=buscar)
            | Q(cedula__icontains=buscar)
        )

    socios = socios.order_by('apellidos', 'nombres')

    return render(
        request,
        'accounts/socios/lista.html',
        {
            'socios': socios,
            'buscar': buscar,
        },
    )


@login_required
def nuevo_socio(request):
    if request.method == 'POST':
        nombres = request.POST.get('nombres', '').strip()
        apellidos = request.POST.get('apellidos', '').strip()
        cedula = request.POST.get('cedula', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        email = request.POST.get('email', '').strip()
        fecha_nacimiento = request.POST.get(
            'fecha_nacimiento', ''
        ).strip()

        if not nombres or not apellidos or not cedula:
            messages.error(
                request,
                'Nombres, apellidos y cédula son obligatorios.',
            )
            return render(
                request,
                'accounts/socios/nuevo.html',
            )

        if Socio.objects.filter(cedula=cedula).exists():
            messages.error(
                request,
                'Ya existe un socio registrado con esa cédula.',
            )
            return render(
                request,
                'accounts/socios/nuevo.html',
            )

        socio = Socio(
            nombres=nombres,
            apellidos=apellidos,
            cedula=cedula,
            telefono=telefono,
            email=email,
            fecha_nacimiento=fecha_nacimiento or None,
        )
        socio.save()

        messages.success(request, 'Socio registrado correctamente.')
        return redirect('lista_socios')

    return render(request, 'accounts/socios/nuevo.html')


@login_required
def editar_socio(request, id):
    socio = get_object_or_404(Socio, id=id)

    if request.method == 'POST':
        nombres = request.POST.get('nombres', '').strip()
        apellidos = request.POST.get('apellidos', '').strip()
        cedula = request.POST.get('cedula', '').strip()

        if not nombres or not apellidos or not cedula:
            messages.error(
                request,
                'Nombres, apellidos y cédula son obligatorios.',
            )
            return render(
                request,
                'accounts/socios/editar.html',
                {'socio': socio},
            )

        if Socio.objects.filter(
            cedula=cedula
        ).exclude(id=socio.id).exists():
            messages.error(
                request,
                'Otro socio ya tiene registrada esa cédula.',
            )
            return render(
                request,
                'accounts/socios/editar.html',
                {'socio': socio},
            )

        socio.nombres = nombres
        socio.apellidos = apellidos
        socio.cedula = cedula
        socio.telefono = request.POST.get('telefono', '').strip()
        socio.email = request.POST.get('email', '').strip()

        fecha_nacimiento = request.POST.get(
            'fecha_nacimiento', ''
        ).strip()

        socio.fecha_nacimiento = fecha_nacimiento or None
        socio.save()

        messages.success(request, 'Socio actualizado correctamente.')
        return redirect('lista_socios')

    return render(
        request,
        'accounts/socios/editar.html',
        {'socio': socio},
    )


@login_required
def cambiar_estado_socio(request, id):
    socio = get_object_or_404(Socio, id=id)

    if request.method == 'POST':
        socio.activo = not socio.activo
        socio.save(update_fields=['activo'])

        messages.success(
            request,
            'Estado del socio actualizado correctamente.',
        )

    return redirect('lista_socios')


# ==========================================================
# COBROS
# ==========================================================

@login_required
def lista_cobros(request):
    cobros = Cobro.objects.select_related(
        'socio'
    ).order_by('-fecha_cobro')

    return render(
        request,
        'accounts/cobros/lista.html',
        {'cobros': cobros},
    )


@login_required
def nuevo_cobro(request):
    socios = Socio.objects.filter(
        activo=True
    ).order_by('apellidos', 'nombres')

    if request.method == 'POST':
        socio_id = request.POST.get('socio')
        concepto = request.POST.get('concepto', '').strip()
        fecha_vencimiento = request.POST.get('fecha_vencimiento') or None
        valor_texto = request.POST.get('valor', '').strip()
        metodo_pago = request.POST.get('metodo_pago', '').strip()
        estado = request.POST.get('estado', '').strip()
        observacion = request.POST.get('observacion', '').strip()

        try:
            valor = Decimal(valor_texto)

            if (
                not valor.is_finite()
                or valor <= 0
                or valor.as_tuple().exponent < -2
            ):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            messages.error(
                request,
                'Ingresa un valor de cobro válido.',
            )
            return render(
                request,
                'accounts/cobros/nuevo.html',
                {'socios': socios},
            )

        socio = get_object_or_404(
            Socio,
            id=socio_id,
            activo=True,
        )

        if not concepto:
            messages.error(request, 'El concepto es obligatorio.')
            return render(
                request,
                'accounts/cobros/nuevo.html',
                {'socios': socios},
            )

        try:
            Cobro.objects.create(
                socio=socio,
                concepto=concepto,
                fecha_vencimiento=fecha_vencimiento,
                valor=valor,
                metodo_pago=metodo_pago,
                estado=estado,
                observacion=observacion,
            )
        except Exception:
            logger.exception('Error al registrar el cobro.')
            messages.error(
                request,
                'No se pudo registrar el cobro. Verifica los datos.',
            )
            return render(
                request,
                'accounts/cobros/nuevo.html',
                {'socios': socios},
            )

        messages.success(request, 'Cobro registrado correctamente.')
        return redirect('lista_cobros')

    return render(
        request,
        'accounts/cobros/nuevo.html',
        {'socios': socios},
    )


@login_required
def comprobante_cobro(request, id):
    cobro = get_object_or_404(
        Cobro.objects.select_related('socio'),
        id=id,
    )

    return render(
        request,
        'accounts/cobros/comprobante.html',
        {'cobro': cobro},
    )


@login_required
def pdf_cobro(request, id):
    cobro = get_object_or_404(
        Cobro.objects.select_related('socio'),
        id=id,
    )

    html_string = render(
        request,
        'accounts/cobros/comprobante.html',
        {'cobro': cobro},
    ).content.decode('utf-8')

    pdf = HTML(
        string=html_string,
        base_url=request.build_absolute_uri('/'),
    ).write_pdf()

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="comprobante_{cobro.id}.pdf"'
    )

    return response


@login_required
def enviar_email_cobro(request, id):
    if request.method != 'POST':
        return redirect('comprobante_cobro', id=id)

    cobro = get_object_or_404(
        Cobro.objects.select_related('socio'),
        id=id,
    )

    email_destino = (cobro.socio.email or '').strip()

    if not email_destino:
        messages.error(
            request,
            'El socio no tiene un correo electrónico registrado.',
        )
        return redirect('comprobante_cobro', id=id)

    html_string = render(
        request,
        'accounts/cobros/comprobante.html',
        {'cobro': cobro},
    ).content.decode('utf-8')

    pdf = HTML(
        string=html_string,
        base_url=request.build_absolute_uri('/'),
    ).write_pdf()

    asunto = 'Comprobante de pago - GIMM'

    mensaje = f"""
Hola {cobro.socio.nombres} {cobro.socio.apellidos}.

Gracias por su pago realizado en GIMM.

Adjuntamos su comprobante de pago en formato PDF.

Concepto: {cobro.concepto}
Valor: ${cobro.valor}
Fecha de cobro: {cobro.fecha_cobro.strftime('%d/%m/%Y')}

Gracias por utilizar GIMM.

Sistema de Gestión de Gimnasio
"""

    correo = EmailMessage(
        subject=asunto,
        body=mensaje,
        from_email=None,
        to=[email_destino],
    )

    correo.attach(
        f'comprobante_{cobro.id}.pdf',
        pdf,
        'application/pdf',
    )

    try:
        correo.send(fail_silently=False)
    except Exception:
        logger.exception('Error al enviar el comprobante por correo.')
        messages.error(
            request,
            'No se pudo enviar el correo. Verifica la configuración SMTP.',
        )
        return redirect('comprobante_cobro', id=id)

    messages.success(
        request,
        f'Comprobante enviado a {email_destino}.',
    )

    return redirect('comprobante_cobro', id=id)


# ==========================================================
# INVENTARIO - TIPOS DE ARTÍCULO
# ==========================================================

@login_required
def lista_tipos_articulo(request):
    tipos = TipoArticulo.objects.all().order_by('nombre')

    return render(
        request,
        'accounts/inventario/tipos/lista.html',
        {'tipos': tipos},
    )


@login_required
def nuevo_tipo_articulo(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()

        if not nombre:
            messages.error(request, 'El nombre es obligatorio.')
            return render(
                request,
                'accounts/inventario/tipos/nuevo.html',
            )

        TipoArticulo.objects.create(
            nombre=nombre,
            descripcion=descripcion,
        )

        messages.success(
            request,
            'Tipo de artículo registrado correctamente.',
        )
        return redirect('lista_tipos_articulo')

    return render(
        request,
        'accounts/inventario/tipos/nuevo.html',
    )


@login_required
def editar_tipo_articulo(request, id):
    tipo = get_object_or_404(TipoArticulo, id=id)

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()

        if not nombre:
            messages.error(request, 'El nombre es obligatorio.')
            return render(
                request,
                'accounts/inventario/tipos/editar.html',
                {'tipo': tipo},
            )

        tipo.nombre = nombre
        tipo.descripcion = descripcion
        tipo.save()

        messages.success(
            request,
            'Tipo de artículo actualizado correctamente.',
        )
        return redirect('lista_tipos_articulo')

    return render(
        request,
        'accounts/inventario/tipos/editar.html',
        {'tipo': tipo},
    )


@login_required
def cambiar_estado_tipo_articulo(request, id):
    tipo = get_object_or_404(TipoArticulo, id=id)

    if request.method == 'POST':
        tipo.activo = not tipo.activo
        tipo.save(update_fields=['activo'])

        messages.success(
            request,
            'Estado del tipo de artículo actualizado.',
        )

    return redirect('lista_tipos_articulo')


# ==========================================================
# INVENTARIO - CATEGORÍAS
# ==========================================================

@login_required
def lista_categorias_articulo(request):
    categorias = CategoriaArticulo.objects.select_related(
        'tipo'
    ).order_by('tipo__nombre', 'nombre')

    return render(
        request,
        'accounts/inventario/categorias/lista.html',
        {'categorias': categorias},
    )


@login_required
def nuevo_categoria_articulo(request):
    tipos = TipoArticulo.objects.filter(
        activo=True
    ).order_by('nombre')

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        tipo_id = request.POST.get('tipo')
        descripcion = request.POST.get('descripcion', '').strip()

        if not nombre:
            messages.error(request, 'El nombre es obligatorio.')
            return render(
                request,
                'accounts/inventario/categorias/nuevo.html',
                {'tipos': tipos},
            )

        tipo = get_object_or_404(
            TipoArticulo,
            id=tipo_id,
            activo=True,
        )

        if CategoriaArticulo.objects.filter(
            nombre__iexact=nombre,
            tipo=tipo,
        ).exists():
            return render(
                request,
                'accounts/inventario/categorias/nuevo.html',
                {
                    'tipos': tipos,
                    'error': (
                        'Ya existe una categoría con ese nombre '
                        'para este tipo de artículo.'
                    ),
                },
            )

        CategoriaArticulo.objects.create(
            nombre=nombre,
            tipo=tipo,
            descripcion=descripcion,
        )

        messages.success(
            request,
            'Categoría registrada correctamente.',
        )
        return redirect('lista_categorias_articulo')

    return render(
        request,
        'accounts/inventario/categorias/nuevo.html',
        {'tipos': tipos},
    )


@login_required
def editar_categoria_articulo(request, id):
    categoria = get_object_or_404(CategoriaArticulo, id=id)

    tipos = TipoArticulo.objects.filter(
        activo=True
    ).order_by('nombre')

    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        tipo_id = request.POST.get('tipo')
        descripcion = request.POST.get('descripcion', '').strip()

        if not nombre:
            messages.error(request, 'El nombre es obligatorio.')
            return render(
                request,
                'accounts/inventario/categorias/editar.html',
                {
                    'categoria': categoria,
                    'tipos': tipos,
                },
            )

        tipo = get_object_or_404(
            TipoArticulo,
            id=tipo_id,
            activo=True,
        )

        if CategoriaArticulo.objects.filter(
            nombre__iexact=nombre,
            tipo=tipo,
        ).exclude(id=categoria.id).exists():
            return render(
                request,
                'accounts/inventario/categorias/editar.html',
                {
                    'categoria': categoria,
                    'tipos': tipos,
                    'error': (
                        'Ya existe otra categoría con ese nombre '
                        'para este tipo de artículo.'
                    ),
                },
            )

        categoria.nombre = nombre
        categoria.tipo = tipo
        categoria.descripcion = descripcion
        categoria.save()

        messages.success(
            request,
            'Categoría actualizada correctamente.',
        )
        return redirect('lista_categorias_articulo')

    return render(
        request,
        'accounts/inventario/categorias/editar.html',
        {
            'categoria': categoria,
            'tipos': tipos,
        },
    )


@login_required
def cambiar_estado_categoria_articulo(request, id):
    categoria = get_object_or_404(CategoriaArticulo, id=id)

    if request.method == 'POST':
        categoria.activo = not categoria.activo
        categoria.save(update_fields=['activo'])

        messages.success(
            request,
            'Estado de la categoría actualizado.',
        )

    return redirect('lista_categorias_articulo')


# ==========================================================
# INVENTARIO - PRODUCTOS
# ==========================================================

@login_required
def lista_productos(request):
    productos = Producto.objects.select_related(
        'tipo',
        'categoria',
    ).order_by('nombre')

    buscar = request.GET.get('buscar', '').strip()

    if buscar:
        productos = productos.filter(
            Q(codigo__icontains=buscar)
            | Q(nombre__icontains=buscar)
            | Q(categoria__nombre__icontains=buscar)
        )

    return render(
        request,
        'accounts/inventario/productos/lista.html',
        {
            'productos': productos,
            'buscar': buscar,
        },
    )


@login_required
def nuevo_producto(request):
    tipos = TipoArticulo.objects.filter(
        activo=True
    ).order_by('nombre')

    categorias = CategoriaArticulo.objects.filter(
        activo=True
    ).select_related('tipo').order_by('nombre')

    contexto = {
        'tipos': tipos,
        'categorias': categorias,
        'unidades': Producto.UNIDADES_MEDIDA,
    }

    if request.method == 'POST':
        codigo = request.POST.get('codigo', '').strip()
        nombre = request.POST.get('nombre', '').strip()
        tipo_id = request.POST.get('tipo')
        categoria_id = request.POST.get('categoria')
        descripcion = request.POST.get('descripcion', '').strip()
        proveedor = request.POST.get('proveedor', '').strip()
        unidad_medida = request.POST.get('unidad_medida', '').strip()

        try:
            precio_compra = Decimal(
                request.POST.get('precio_compra', '0') or '0'
            )
            precio_venta = Decimal(
                request.POST.get('precio_venta', '0') or '0'
            )
            stock = Decimal(request.POST.get('stock', '0') or '0')
            stock_minimo = Decimal(
                request.POST.get('stock_minimo', '0') or '0'
            )

            valores = [
                precio_compra,
                precio_venta,
                stock,
                stock_minimo,
            ]

            if any(
                not valor.is_finite() or valor < 0
                for valor in valores
            ):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            contexto['error'] = (
                'Los precios y las cantidades deben ser números '
                'válidos y no negativos.'
            )
            return render(
                request,
                'accounts/inventario/productos/nuevo.html',
                contexto,
            )

        if not codigo or not nombre or not tipo_id or not categoria_id:
            contexto['error'] = (
                'Completa el código, nombre, tipo y categoría.'
            )
            return render(
                request,
                'accounts/inventario/productos/nuevo.html',
                contexto,
            )

        tipo = get_object_or_404(
            TipoArticulo,
            id=tipo_id,
            activo=True,
        )

        categoria = get_object_or_404(
            CategoriaArticulo,
            id=categoria_id,
            activo=True,
        )

        if categoria.tipo_id != tipo.id:
            contexto['error'] = (
                'La categoría seleccionada no pertenece '
                'al tipo de artículo seleccionado.'
            )
            return render(
                request,
                'accounts/inventario/productos/nuevo.html',
                contexto,
            )

        if Producto.objects.filter(codigo=codigo).exists():
            contexto['error'] = 'Ya existe un producto con ese código.'
            return render(
                request,
                'accounts/inventario/productos/nuevo.html',
                contexto,
            )

        # El producto y su stock inicial se registran en una sola
        # transacción para que no exista un saldo inicial sin historial.
        with transaction.atomic():
            producto = Producto.objects.create(
                codigo=codigo,
                nombre=nombre,
                tipo=tipo,
                categoria=categoria,
                descripcion=descripcion,
                proveedor=proveedor,
                precio_compra=precio_compra,
                precio_venta=precio_venta,
                stock=stock,
                stock_minimo=stock_minimo,
                unidad_medida=unidad_medida,
            )

            if stock > 0:
                MovimientoInventario.objects.create(
                    producto=producto,
                    tipo_movimiento='AJUSTE',
                    cantidad=stock,
                    motivo='Stock inicial',
                    observacion=(
                        'Registro automático del stock inicial '
                        'al crear el producto.'
                    ),
                    usuario=request.user,
                )

        messages.success(request, 'Producto registrado correctamente.')
        return redirect('lista_productos')

    return render(
        request,
        'accounts/inventario/productos/nuevo.html',
        contexto,
    )


@login_required
def editar_producto(request, id):
    producto = get_object_or_404(Producto, id=id)

    tipos = TipoArticulo.objects.filter(
        activo=True
    ).order_by('nombre')

    categorias = CategoriaArticulo.objects.filter(
        activo=True
    ).select_related('tipo').order_by('nombre')

    contexto = {
        'producto': producto,
        'tipos': tipos,
        'categorias': categorias,
        'unidades': Producto.UNIDADES_MEDIDA,
    }

    if request.method == 'POST':
        codigo = request.POST.get('codigo', '').strip()
        nombre = request.POST.get('nombre', '').strip()
        tipo_id = request.POST.get('tipo')
        categoria_id = request.POST.get('categoria')
        descripcion = request.POST.get('descripcion', '').strip()
        proveedor = request.POST.get('proveedor', '').strip()
        unidad_medida = request.POST.get('unidad_medida', '').strip()

        try:
            precio_compra = Decimal(
                request.POST.get('precio_compra', '0') or '0'
            )
            precio_venta = Decimal(
                request.POST.get('precio_venta', '0') or '0'
            )
            # El stock se recibe únicamente para detectar si el formulario
            # intenta modificarlo. La existencia solo cambia mediante
            # movimientos de inventario.
            stock_recibido = Decimal(
                request.POST.get('stock', str(producto.stock)) or str(producto.stock)
            )
            stock_minimo = Decimal(
                request.POST.get('stock_minimo', '0') or '0'
            )

            valores = [
                precio_compra,
                precio_venta,
                stock_recibido,
                stock_minimo,
            ]

            if any(
                not valor.is_finite() or valor < 0
                for valor in valores
            ):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            contexto['error'] = (
                'Los precios y las cantidades deben ser números '
                'válidos y no negativos.'
            )
            return render(
                request,
                'accounts/inventario/productos/editar.html',
                contexto,
            )

        if not codigo or not nombre or not tipo_id or not categoria_id:
            contexto['error'] = (
                'Completa el código, nombre, tipo y categoría.'
            )
            return render(
                request,
                'accounts/inventario/productos/editar.html',
                contexto,
            )

        tipo = get_object_or_404(
            TipoArticulo,
            id=tipo_id,
            activo=True,
        )

        categoria = get_object_or_404(
            CategoriaArticulo,
            id=categoria_id,
            activo=True,
        )

        if categoria.tipo_id != tipo.id:
            contexto['error'] = (
                'La categoría seleccionada no pertenece '
                'al tipo de artículo seleccionado.'
            )
            return render(
                request,
                'accounts/inventario/productos/editar.html',
                contexto,
            )

        if Producto.objects.filter(
            codigo=codigo
        ).exclude(id=producto.id).exists():
            contexto['error'] = (
                'Ya existe otro producto con ese código.'
            )
            return render(
                request,
                'accounts/inventario/productos/editar.html',
                contexto,
            )

        producto.codigo = codigo
        producto.nombre = nombre
        producto.tipo = tipo
        producto.categoria = categoria
        producto.descripcion = descripcion
        producto.proveedor = proveedor
        if stock_recibido != Decimal(str(producto.stock)):
            contexto['error'] = (
                'El stock no se modifica desde la edición del producto. '
                'Registra una entrada, salida o ajuste en Movimientos '
                'de inventario.'
            )
            return render(
                request,
                'accounts/inventario/productos/editar.html',
                contexto,
            )

        producto.precio_compra = precio_compra
        producto.precio_venta = precio_venta
        producto.stock_minimo = stock_minimo
        producto.unidad_medida = unidad_medida
        producto.save()

        messages.success(request, 'Producto actualizado correctamente.')
        return redirect('lista_productos')

    return render(
        request,
        'accounts/inventario/productos/editar.html',
        contexto,
    )


@login_required
def cambiar_estado_producto(request, id):
    producto = get_object_or_404(Producto, id=id)

    if request.method == 'POST':
        producto.activo = not producto.activo
        producto.save(update_fields=['activo'])

        messages.success(
            request,
            'Estado del producto actualizado.',
        )

    return redirect('lista_productos')


# ==========================================================
# INVENTARIO - MOVIMIENTOS
# ==========================================================

@login_required
def lista_movimientos(request):
    if request.method == 'POST':
        producto_id = request.POST.get('producto', '').strip()
        tipo_movimiento = request.POST.get(
            'tipo_movimiento', ''
        ).strip().upper()
        cantidad_texto = request.POST.get('cantidad', '').strip()
        motivo = request.POST.get('motivo', '').strip()
        observacion = request.POST.get('observacion', '').strip()

        if not all([
            producto_id,
            tipo_movimiento,
            cantidad_texto,
            motivo,
        ]):
            messages.error(
                request,
                'Completa todos los campos obligatorios.',
            )
            return redirect('lista_movimientos')

        try:
            producto_id = int(producto_id)

            if producto_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            messages.error(
                request,
                'El producto seleccionado no es válido.',
            )
            return redirect('lista_movimientos')

        try:
            cantidad = Decimal(cantidad_texto)

            if (
                not cantidad.is_finite()
                or cantidad <= 0
                or cantidad.as_tuple().exponent < -2
                or cantidad.adjusted() > 7
            ):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            messages.error(
                request,
                'Ingresa una cantidad válida con un máximo de dos decimales.',
            )
            return redirect('lista_movimientos')

        tipos_validos = {'ENTRADA', 'SALIDA', 'AJUSTE'}

        if tipo_movimiento not in tipos_validos:
            messages.error(
                request,
                'Selecciona un tipo de movimiento válido.',
            )
            return redirect('lista_movimientos')

        try:
            with transaction.atomic():
                producto = Producto.objects.select_for_update().get(
                    pk=producto_id,
                    activo=True,
                )

                stock_anterior = Decimal(str(producto.stock))

                if tipo_movimiento == 'ENTRADA':
                    stock_nuevo = stock_anterior + cantidad

                elif tipo_movimiento == 'SALIDA':
                    if cantidad > stock_anterior:
                        messages.error(
                            request,
                            (
                                f'Stock insuficiente para {producto.nombre}. '
                                f'Stock disponible: {stock_anterior}.'
                            ),
                        )
                        return redirect('lista_movimientos')

                    stock_nuevo = stock_anterior - cantidad

                else:
                    # En AJUSTE, la cantidad representa el stock final.
                    stock_nuevo = cantidad

                producto.stock = stock_nuevo
                producto.save(update_fields=['stock'])

                MovimientoInventario.objects.create(
                    producto=producto,
                    tipo_movimiento=tipo_movimiento,
                    cantidad=cantidad,
                    motivo=motivo,
                    observacion=observacion,
                    usuario=request.user,
                )

            messages.success(
                request,
                (
                    'Movimiento registrado correctamente. '
                    f'Stock anterior: {stock_anterior}. '
                    f'Stock actual: {stock_nuevo}.'
                ),
            )

        except Producto.DoesNotExist:
            messages.error(
                request,
                'El producto no existe o está inactivo.',
            )

        except Exception:
            logger.exception(
                'Error al registrar un movimiento de inventario.'
            )
            messages.error(
                request,
                'No se pudo registrar el movimiento. '
                'Revisa el error en la terminal.',
            )

        return redirect('lista_movimientos')

    movimientos = MovimientoInventario.objects.select_related(
        'producto',
        'usuario',
    ).order_by('-fecha', '-id')

    productos = Producto.objects.filter(
        activo=True
    ).order_by('nombre')

    contexto = {
        'movimientos': movimientos,
        'productos': productos,
        'total_movimientos': movimientos.count(),
        'total_entradas': movimientos.filter(
            tipo_movimiento='ENTRADA'
        ).count(),
        'total_salidas': movimientos.filter(
            tipo_movimiento='SALIDA'
        ).count(),
        'total_ajustes': movimientos.filter(
            tipo_movimiento='AJUSTE'
        ).count(),
    }

    return render(
        request,
        'accounts/inventario/movimientos/lista.html',
        contexto,
    )


# ==========================================================
# REPORTES - USUARIOS
# ==========================================================

@login_required
def reporte_usuarios(request):
    usuarios = User.objects.select_related(
        'profile'
    ).all().order_by('username')

    buscar = request.GET.get('buscar', '').strip()

    if buscar:
        usuarios = usuarios.filter(
            Q(username__icontains=buscar)
            | Q(first_name__icontains=buscar)
            | Q(last_name__icontains=buscar)
            | Q(email__icontains=buscar)
        )

    rol = request.GET.get('rol', '').strip()

    if rol in ['ADMIN', 'RECEPTION', 'INSTRUCTOR']:
        usuarios = usuarios.filter(profile__role=rol)

    estado = request.GET.get('estado', '').strip()

    if estado == 'activo':
        usuarios = usuarios.filter(
            is_active=True,
            profile__active=True,
        )

    elif estado == 'inactivo':
        usuarios = usuarios.filter(
            Q(is_active=False) | Q(profile__active=False)
        )

    total_usuarios = User.objects.count()

    usuarios_activos = User.objects.filter(
        is_active=True,
        profile__active=True,
    ).count()

    usuarios_inactivos = total_usuarios - usuarios_activos

    contexto = {
        'usuarios': usuarios,
        'buscar': buscar,
        'rol_seleccionado': rol,
        'estado_seleccionado': estado,
        'total_usuarios': total_usuarios,
        'usuarios_activos': usuarios_activos,
        'usuarios_inactivos': usuarios_inactivos,
    }

    return render(
        request,
        'reportes/usuarios.html',
        contexto,
    )

# ==========================================================
# GIMM - API VIEWS
# REPORTE DE USUARIOS PARA APLICACIÓN MÓVIL
# ==========================================================

from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.authentication import TokenAuthentication
from rest_framework import status


User = get_user_model()


# ==========================================================
# PERMISO: SOLO ADMINISTRADORES GIMM
# ==========================================================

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


# ==========================================================
# REPORTE DE USUARIOS - API MÓVIL
# ==========================================================

class ReporteUsuariosAPIView(APIView):

    authentication_classes = [TokenAuthentication]

    permission_classes = [
        IsAuthenticated,
        EsAdministradorGIMM
    ]

    def get(self, request):

        try:

            # --------------------------------------------------
            # CONSULTAR USUARIOS
            # --------------------------------------------------

            usuarios = User.objects.select_related(
                'profile'
            ).all().order_by('username')

            # --------------------------------------------------
            # FILTRO DE BÚSQUEDA
            # --------------------------------------------------

            buscar = request.query_params.get('buscar', '').strip()

            if buscar:

                usuarios = usuarios.filter(
                    username__icontains=buscar
                ) | usuarios.filter(
                    first_name__icontains=buscar
                ) | usuarios.filter(
                    last_name__icontains=buscar
                ) | usuarios.filter(
                    email__icontains=buscar
                )

                usuarios = usuarios.distinct()

            # --------------------------------------------------
            # CONSTRUIR RESPUESTA JSON
            # --------------------------------------------------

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

                    'estado': 'ACTIVO' if activo else 'INACTIVO',

                    'fecha_registro': (
                        usuario.date_joined.isoformat()
                        if usuario.date_joined else None
                    ),

                    'ultimo_acceso': (
                        usuario.last_login.isoformat()
                        if usuario.last_login else None
                    )

                })

            # --------------------------------------------------
            # ESTADÍSTICAS
            # --------------------------------------------------

            total_usuarios = len(lista_usuarios)

            usuarios_activos = sum(
                1 for usuario in lista_usuarios
                if usuario['estado'] == 'ACTIVO'
            )

            usuarios_inactivos = total_usuarios - usuarios_activos

            # --------------------------------------------------
            # RESPUESTA PARA FLUTTER
            # --------------------------------------------------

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
# ==========================================================
# REPORTE DE COBROS
# ==========================================================

@login_required
def reporte_cobros(request):
    anio_actual = date.today().year

    # -----------------------------
    # 1. FILTROS
    # -----------------------------
    try:
        anio = int(request.GET.get('anio', anio_actual))
        if anio < 2000 or anio > 2100:
            anio = anio_actual
    except (ValueError, TypeError):
        anio = anio_actual

    nombres_meses = [
        'Enero', 'Febrero', 'Marzo', 'Abril',
        'Mayo', 'Junio', 'Julio', 'Agosto',
        'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ]

    # Si no se selecciona ningún mes, se consideran todos.
    meses_recibidos = request.GET.getlist('meses')
    meses_seleccionados = []

    for valor in meses_recibidos:
        try:
            numero = int(valor)
            if 1 <= numero <= 12 and numero not in meses_seleccionados:
                meses_seleccionados.append(numero)
        except (ValueError, TypeError):
            continue

    meses_seleccionados.sort()

    # -----------------------------
    # 2. CONSULTA BASE
    # -----------------------------
    cobros = Cobro.objects.select_related('socio').filter(
        fecha_cobro__year=anio
    )

    if meses_seleccionados:
        cobros = cobros.filter(
            fecha_cobro__month__in=meses_seleccionados
        )

    # Filtro por socio
    socio_id = request.GET.get('socio', '').strip()
    socio_seleccionado = None

    if socio_id:
        try:
            socio_id = int(socio_id)
            socio_seleccionado = Socio.objects.filter(
                id=socio_id
            ).first()

            if socio_seleccionado:
                cobros = cobros.filter(socio_id=socio_id)
            else:
                socio_id = ''
        except (ValueError, TypeError):
            socio_id = ''

    # Filtros por monto
    monto_minimo_texto = request.GET.get('monto_minimo', '').strip()
    monto_maximo_texto = request.GET.get('monto_maximo', '').strip()

    monto_minimo = None
    monto_maximo = None
    error_filtro = ''

    try:
        if monto_minimo_texto:
            monto_minimo = Decimal(monto_minimo_texto)
            if not monto_minimo.is_finite() or monto_minimo < 0:
                raise InvalidOperation
    except (InvalidOperation, ValueError):
        monto_minimo = None
        monto_minimo_texto = ''
        error_filtro = 'El monto mínimo no es válido.'

    try:
        if monto_maximo_texto:
            monto_maximo = Decimal(monto_maximo_texto)
            if not monto_maximo.is_finite() or monto_maximo < 0:
                raise InvalidOperation
    except (InvalidOperation, ValueError):
        monto_maximo = None
        monto_maximo_texto = ''
        error_filtro = 'El monto máximo no es válido.'

    if monto_minimo is not None and monto_maximo is not None:
        if monto_minimo > monto_maximo:
            monto_minimo = None
            monto_maximo = None
            monto_minimo_texto = ''
            monto_maximo_texto = ''
            error_filtro = 'El monto mínimo no puede superar al máximo.'

    if monto_minimo is not None:
        cobros = cobros.filter(valor__gte=monto_minimo)

    if monto_maximo is not None:
        cobros = cobros.filter(valor__lte=monto_maximo)

    # -----------------------------
    # 3. RESUMEN DE COBROS
    # -----------------------------
    cobros_pagados = cobros.filter(estado='PAGADO')
    cobros_pendientes = cobros.filter(estado='PENDIENTE')
    cobros_anulados = cobros.filter(estado='ANULADO')

    total_recaudado = (
        cobros_pagados.aggregate(total=Sum('valor'))['total']
        or Decimal('0.00')
    )

    total_pendiente = (
        cobros_pendientes.aggregate(total=Sum('valor'))['total']
        or Decimal('0.00')
    )

    total_anulado = (
        cobros_anulados.aggregate(total=Sum('valor'))['total']
        or Decimal('0.00')
    )

    cantidad_pagados = cobros_pagados.count()
    cantidad_pendientes = cobros_pendientes.count()
    cantidad_anulados = cobros_anulados.count()

    socios_pagadores = cobros_pagados.values(
        'socio_id'
    ).distinct().count()

    cantidad_total = cobros.count()

    # -----------------------------
    # 4. RECAUDACIÓN MENSUAL
    # -----------------------------
    recaudacion_mensual = [
        {
            'numero': numero,
            'nombre': nombre,
            'total': Decimal('0.00'),
            'porcentaje': 0
        }
        for numero, nombre in enumerate(nombres_meses, start=1)
    ]

    datos_mensuales = (
        cobros_pagados
        .values('fecha_cobro__month')
        .annotate(total=Sum('valor'))
        .order_by('fecha_cobro__month')
    )

    for dato in datos_mensuales:
        numero_mes = dato['fecha_cobro__month']
        recaudacion_mensual[numero_mes - 1]['total'] = (
            dato['total'] or Decimal('0.00')
        )

    mayor_recaudacion = max(
        (item['total'] for item in recaudacion_mensual),
        default=Decimal('0.00')
    )

    for item in recaudacion_mensual:
        if mayor_recaudacion > 0:
            item['porcentaje'] = int(
                item['total'] * 100 / mayor_recaudacion
            )

    # -----------------------------
    # 5. MÉTODOS Y DETALLE
    # -----------------------------
    detalle_cobros = cobros.order_by('-fecha_cobro', '-id')

    metodos_pago = (
        cobros_pagados
        .values('metodo_pago')
        .annotate(
            cantidad=Count('id'),
            total=Sum('valor')
        )
        .order_by('metodo_pago')
    )

    socios = Socio.objects.all().order_by(
        'apellidos', 'nombres'
    )

    anios = range(anio_actual - 5, anio_actual + 2)

    meses_texto = [
        nombres_meses[m - 1] for m in meses_seleccionados
    ]

    contexto = {
        'anio': anio,
        'anios': anios,
        'meses_seleccionados': meses_seleccionados,
        'meses_texto': meses_texto,
        'nombres_meses': nombres_meses,
        'socio_id': socio_id,
        'socio_seleccionado': socio_seleccionado,
        'socios': socios,

        'monto_minimo': monto_minimo_texto,
        'monto_maximo': monto_maximo_texto,
        'error_filtro': error_filtro,

        'total_recaudado': total_recaudado,
        'total_pendiente': total_pendiente,
        'total_anulado': total_anulado,

        'cantidad_pagados': cantidad_pagados,
        'cantidad_pendientes': cantidad_pendientes,
        'cantidad_anulados': cantidad_anulados,
        'cantidad_total': cantidad_total,
        'socios_pagadores': socios_pagadores,

        'recaudacion_mensual': recaudacion_mensual,
        'metodos_pago': metodos_pago,
        'detalle_cobros': detalle_cobros,
    }

    # -----------------------------
    # 6. EXPORTAR PDF
    # -----------------------------
    formato = request.GET.get('formato', '')

    if formato == 'pdf':
        contexto['es_pdf'] = True

        html = render_to_string(
            'reportes/cobros.html',
            contexto,
            request=request
        )

        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri('/')
        ).write_pdf()

        respuesta = HttpResponse(
            pdf,
            content_type='application/pdf'
        )
        respuesta['Content-Disposition'] = (
            f'attachment; filename="reporte_cobros_{anio}.pdf"'
        )
        return respuesta

    # -----------------------------
    # 7. EXPORTAR EXCEL
    # -----------------------------
    if formato == 'excel':
        libro = Workbook()

        hoja_resumen = libro.active
        hoja_resumen.title = 'Resumen'

        hoja_resumen.append(['REPORTE DE COBROS GIMM'])
        hoja_resumen.append(['Año', anio])
        hoja_resumen.append([
            'Meses',
            ', '.join(meses_texto) if meses_texto else 'Todos'
        ])
        hoja_resumen.append([
            'Socio',
            str(socio_seleccionado) if socio_seleccionado else 'Todos'
        ])
        hoja_resumen.append(['Monto mínimo', monto_minimo_texto or 'Sin límite'])
        hoja_resumen.append(['Monto máximo', monto_maximo_texto or 'Sin límite'])
        hoja_resumen.append([])
        hoja_resumen.append(['Concepto', 'Cantidad / Valor'])
        hoja_resumen.append(['Total recaudado', float(total_recaudado)])
        hoja_resumen.append(['Total pendiente', float(total_pendiente)])
        hoja_resumen.append(['Total anulado', float(total_anulado)])
        hoja_resumen.append(['Cobros pagados', cantidad_pagados])
        hoja_resumen.append(['Cobros pendientes', cantidad_pendientes])
        hoja_resumen.append(['Cobros anulados', cantidad_anulados])
        hoja_resumen.append(['Total de cobros', cantidad_total])
        hoja_resumen.append(['Socios que pagaron', socios_pagadores])

        hoja_detalle = libro.create_sheet('Detalle de cobros')

        hoja_detalle.append([
            'Fecha',
            'Socio',
            'Cédula',
            'Concepto',
            'Método de pago',
            'Valor',
            'Estado',
            'Fecha de vencimiento',
            'Observación'
        ])

        for cobro in detalle_cobros:
            hoja_detalle.append([
                cobro.fecha_cobro,
                f'{cobro.socio.apellidos} {cobro.socio.nombres}',
                cobro.socio.cedula,
                cobro.concepto,
                cobro.get_metodo_pago_display(),
                float(cobro.valor),
                cobro.get_estado_display(),
                cobro.fecha_vencimiento,
                cobro.observacion
            ])

        # Formato de encabezados
        for hoja in [hoja_resumen, hoja_detalle]:
            for celda in hoja[1]:
                celda.font = Font(bold=True, color='FFFFFF')
                celda.fill = PatternFill(
                    fill_type='solid',
                    fgColor='1F4E78'
                )
                celda.alignment = Alignment(horizontal='center')

        # Formato de importes
        for fila in range(2, hoja_detalle.max_row + 1):
            hoja_detalle.cell(fila, 6).number_format = '$#,##0.00'

        for fila in range(2, hoja_resumen.max_row + 1):
            if hoja_resumen.cell(fila, 1).value in [
                'Total recaudado',
                'Total pendiente',
                'Total anulado'
            ]:
                hoja_resumen.cell(fila, 2).number_format = '$#,##0.00'

        # Ancho de columnas
        anchos = [15, 30, 15, 30, 20, 15, 15, 20, 35]

        for numero, ancho in enumerate(anchos, start=1):
            hoja_detalle.column_dimensions[
                chr(64 + numero)
            ].width = ancho

        hoja_resumen.column_dimensions['A'].width = 28
        hoja_resumen.column_dimensions['B'].width = 35

        respuesta = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        respuesta['Content-Disposition'] = (
            f'attachment; filename="reporte_cobros_{anio}.xlsx"'
        )

        libro.save(respuesta)
        return respuesta

    return render(
        request,
        'reportes/cobros.html',
        contexto
    )

# ==========================================================
# REPORTES - SOCIOS
# ==========================================================

@login_required
def reporte_socios(request):

    # ------------------------------------------------------
    # 1. FILTROS
    # ------------------------------------------------------

    buscar = request.GET.get('buscar', '').strip()
    estado = request.GET.get('estado', '').strip()
    anio_texto = request.GET.get('anio', '').strip()

    anio = None

    if anio_texto:
        try:
            anio = int(anio_texto)

            if anio < 1900 or anio > date.today().year:
                anio = None

        except (ValueError, TypeError):
            anio = None

    nombres_meses = [
        'Enero', 'Febrero', 'Marzo', 'Abril',
        'Mayo', 'Junio', 'Julio', 'Agosto',
        'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ]

    meses_recibidos = request.GET.getlist('meses')
    meses_seleccionados = []

    for valor in meses_recibidos:
        try:
            numero = int(valor)

            if 1 <= numero <= 12 and numero not in meses_seleccionados:
                meses_seleccionados.append(numero)

        except (ValueError, TypeError):
            continue

    meses_seleccionados.sort()

    # ------------------------------------------------------
    # 2. CONSULTA BASE
    # ------------------------------------------------------

    socios = Socio.objects.all()

    # Buscar por nombres, apellidos o cédula

    if buscar:
        socios = socios.filter(
            Q(nombres__icontains=buscar)
            | Q(apellidos__icontains=buscar)
            | Q(cedula__icontains=buscar)
        )

    # Filtrar por estado

    if estado == 'activos':
        socios = socios.filter(activo=True)

    elif estado == 'inactivos':
        socios = socios.filter(activo=False)

    else:
        estado = ''

    # Filtrar por año de registro

    if anio:
        socios = socios.filter(
            fecha_registro__year=anio
        )

    # Filtrar por meses

    if meses_seleccionados:
        socios = socios.filter(
            fecha_registro__month__in=meses_seleccionados
        )

    socios = socios.order_by(
        'apellidos',
        'nombres'
    )

    # ------------------------------------------------------
    # 3. DETALLE Y EDAD
    # ------------------------------------------------------

    detalle_socios = list(socios)

    hoy = date.today()

    for socio in detalle_socios:

        socio.edad = None

        if socio.fecha_nacimiento:

            socio.edad = (
                hoy.year - socio.fecha_nacimiento.year
                - (
                    (hoy.month, hoy.day)
                    <
                    (
                        socio.fecha_nacimiento.month,
                        socio.fecha_nacimiento.day
                    )
                )
            )

    # ------------------------------------------------------
    # 4. RESUMEN GENERAL
    # ------------------------------------------------------

    total_socios = len(detalle_socios)

    total_activos = sum(
        1 for socio in detalle_socios
        if socio.activo
    )

    total_inactivos = sum(
        1 for socio in detalle_socios
        if not socio.activo
    )

    porcentaje_activos = (
        round(total_activos * 100 / total_socios, 1)
        if total_socios > 0 else 0
    )

    # ------------------------------------------------------
    # 5. AÑOS DISPONIBLES
    # ------------------------------------------------------

    fechas_registro = Socio.objects.dates(
        'fecha_registro',
        'year',
        order='DESC'
    )

    anios = [fecha.year for fecha in fechas_registro]

    anio_actual = hoy.year

    if anio_actual not in anios:
        anios.insert(0, anio_actual)

    # ------------------------------------------------------
    # 6. CONTEXTO
    # ------------------------------------------------------

    contexto = {
        'detalle_socios': detalle_socios,

        'buscar': buscar,
        'estado': estado,
        'anio': anio or '',
        'anios': anios,

        'meses_seleccionados': meses_seleccionados,
        'nombres_meses': nombres_meses,

        'total_socios': total_socios,
        'total_activos': total_activos,
        'total_inactivos': total_inactivos,
        'porcentaje_activos': porcentaje_activos,

        'es_pdf': False,
    }

    formato = request.GET.get('formato', '')

    # ------------------------------------------------------
    # 7. EXPORTAR PDF
    # ------------------------------------------------------

    if formato == 'pdf':

        contexto['es_pdf'] = True

        html = render_to_string(
            'reportes/socios.html',
            contexto,
            request=request
        )

        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri('/')
        ).write_pdf()

        respuesta = HttpResponse(
            pdf,
            content_type='application/pdf'
        )

        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_socios.pdf"'
        )

        return respuesta

    # ------------------------------------------------------
    # 8. EXPORTAR EXCEL
    # ------------------------------------------------------

    if formato == 'excel':

        libro = Workbook()

        # Hoja de resumen

        hoja = libro.active
        hoja.title = 'Resumen'

        hoja.append(['REPORTE DE SOCIOS GIMM'])
        hoja.append([])
        hoja.append(['INDICADOR', 'RESULTADO'])

        hoja.append(['Total de socios', total_socios])
        hoja.append(['Socios activos', total_activos])
        hoja.append(['Socios inactivos', total_inactivos])

        hoja.append([
            'Porcentaje de activos',
            f'{porcentaje_activos}%'
        ])

        hoja.append([])
        hoja.append(['FILTROS APLICADOS'])

        hoja.append([
            'Búsqueda',
            buscar or 'Todos'
        ])

        hoja.append([
            'Estado',
            estado.capitalize() if estado else 'Todos'
        ])

        hoja.append([
            'Año',
            anio or 'Todos'
        ])

        hoja.append([
            'Meses',
            ', '.join(
                nombres_meses[m - 1]
                for m in meses_seleccionados
            ) if meses_seleccionados else 'Todos'
        ])

        # Formato del resumen

        for celda in hoja[1]:
            celda.font = Font(
                bold=True,
                size=14
            )

        for celda in hoja[3]:
            celda.font = Font(
                bold=True,
                color='FFFFFF'
            )

            celda.fill = PatternFill(
                fill_type='solid',
                fgColor='2563EB'
            )

        hoja.column_dimensions['A'].width = 35
        hoja.column_dimensions['B'].width = 30

        # --------------------------------------------------
        # HOJA DETALLE DE SOCIOS
        # --------------------------------------------------

        detalle = libro.create_sheet(
            'Detalle de socios'
        )

        detalle.append([
            'N.º',
            'Cédula',
            'Nombres',
            'Apellidos',
            'Teléfono',
            'Correo',
            'Fecha de nacimiento',
            'Edad',
            'Fecha de registro',
            'Estado'
        ])

        for celda in detalle[1]:

            celda.font = Font(
                bold=True,
                color='FFFFFF'
            )

            celda.fill = PatternFill(
                fill_type='solid',
                fgColor='2563EB'
            )

            celda.alignment = Alignment(
                horizontal='center'
            )

        for numero, socio in enumerate(detalle_socios, start=1):

            detalle.append([
                numero,
                socio.cedula,
                socio.nombres,
                socio.apellidos,
                socio.telefono,
                socio.email or '',
                socio.fecha_nacimiento,
                socio.edad if socio.edad is not None else '',
                socio.fecha_registro,
                'Activo' if socio.activo else 'Inactivo'
            ])

        # Ancho de columnas

        anchos = [
            8, 15, 22, 22, 16,
            30, 20, 10, 20, 15
        ]

        for numero, ancho in enumerate(anchos, start=1):

            letra = detalle.cell(
                row=1,
                column=numero
            ).column_letter

            detalle.column_dimensions[letra].width = ancho

        detalle.freeze_panes = 'A2'
        detalle.auto_filter.ref = detalle.dimensions

        # --------------------------------------------------
        # RESPUESTA EXCEL
        # --------------------------------------------------

        respuesta = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_socios.xlsx"'
        )

        libro.save(respuesta)

        return respuesta

    # ------------------------------------------------------
    # 9. MOSTRAR REPORTE
    # ------------------------------------------------------

    return render(
        request,
        'reportes/socios.html',
        contexto
    )

# ==========================================================
# REPORTE DE INVENTARIO
# ==========================================================

@login_required
def reporte_inventario(request):
    """
    Reporte de existencias y movimientos de inventario.

    Producto.stock es el saldo actual oficial.
    Las entradas y salidas se totalizan por producto.
    Los ajustes son conteos de stock final, no entradas ni salidas.
    """

    buscar = request.GET.get('buscar', '').strip()
    estado = request.GET.get('estado', 'activos').strip().lower()
    tipo_id = request.GET.get('tipo', '').strip()

    productos = Producto.objects.select_related(
        'tipo',
        'categoria',
    ).prefetch_related(
        'movimientos',
    )

    if buscar:
        productos = productos.filter(
            Q(codigo__icontains=buscar)
            | Q(nombre__icontains=buscar)
            | Q(proveedor__icontains=buscar)
            | Q(tipo__nombre__icontains=buscar)
            | Q(categoria__nombre__icontains=buscar)
        )

    if estado == 'activos':
        productos = productos.filter(activo=True)
    elif estado == 'inactivos':
        productos = productos.filter(activo=False)
    elif estado in ('bajo', 'normal'):
        productos = productos.filter(activo=True)
    else:
        estado = 'activos'
        productos = productos.filter(activo=True)

    if tipo_id:
        try:
            tipo_id = int(tipo_id)
            productos = productos.filter(tipo_id=tipo_id)
        except (ValueError, TypeError):
            tipo_id = ''

    detalle = []

    total_movimientos_entrada = 0
    total_movimientos_salida = 0
    total_ajustes = 0
    productos_bajo_minimo = 0
    valor_inventario = Decimal('0.00')

    for producto in productos:
        entradas = Decimal('0.00')
        salidas = Decimal('0.00')
        cantidad_ajustes = 0
        movimientos_entrada_producto = 0
        movimientos_salida_producto = 0
        ultimo_ajuste = None
        fecha_ultimo_ajuste = None

        movimientos = list(producto.movimientos.all())
        movimientos.sort(
            key=lambda movimiento: (movimiento.fecha, movimiento.pk)
        )

        for movimiento in movimientos:
            cantidad = Decimal(str(movimiento.cantidad))

            if movimiento.tipo_movimiento == 'ENTRADA':
                entradas += cantidad
                movimientos_entrada_producto += 1

            elif movimiento.tipo_movimiento == 'SALIDA':
                salidas += cantidad
                movimientos_salida_producto += 1

            elif movimiento.tipo_movimiento == 'AJUSTE':
                cantidad_ajustes += 1
                ultimo_ajuste = cantidad
                fecha_ultimo_ajuste = movimiento.fecha

        stock_actual = Decimal(str(producto.stock))
        stock_minimo = Decimal(str(producto.stock_minimo))
        precio_compra = Decimal(str(producto.precio_compra))

        bajo_minimo = stock_actual <= stock_minimo
        valor_producto = stock_actual * precio_compra

        if bajo_minimo:
            productos_bajo_minimo += 1

        # Los filtros bajo/normal se aplican al saldo actual.
        if estado == 'bajo' and not bajo_minimo:
            continue

        if estado == 'normal' and bajo_minimo:
            continue

        valor_inventario += valor_producto
        total_movimientos_entrada += movimientos_entrada_producto
        total_movimientos_salida += movimientos_salida_producto
        total_ajustes += cantidad_ajustes

        detalle.append({
            'producto': producto,
            'stock': stock_actual,
            'stock_minimo': stock_minimo,
            'entradas': entradas,
            'salidas': salidas,
            'ajustes': cantidad_ajustes,
            'ultimo_ajuste': ultimo_ajuste,
            'fecha_ultimo_ajuste': fecha_ultimo_ajuste,
            'valor': valor_producto,
            'bajo_minimo': bajo_minimo,
        })

    # El número de productos bajo mínimo debe corresponder al filtro
    # aplicado y a los productos que aparecen en el detalle.
    productos_bajo_minimo = sum(
        1 for fila in detalle if fila['bajo_minimo']
    )

    contexto = {
        'detalle': detalle,
        'buscar': buscar,
        'estado': estado,
        'tipo_id': str(tipo_id),
        'tipos': TipoArticulo.objects.filter(
            activo=True
        ).order_by('nombre'),

        'total_productos': len(detalle),
        'total_movimientos_entrada': total_movimientos_entrada,
        'total_movimientos_salida': total_movimientos_salida,
        'total_ajustes': total_ajustes,
        'productos_bajo_minimo': productos_bajo_minimo,
        'valor_inventario': valor_inventario,
    }

    formato = request.GET.get('formato', '').lower()

    # ------------------------------------------------------
    # EXPORTAR PDF
    # ------------------------------------------------------
    if formato == 'pdf':
        contexto['es_pdf'] = True

        html = render_to_string(
            'reportes/inventario.html',
            contexto,
            request=request,
        )

        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri('/'),
        ).write_pdf()

        respuesta = HttpResponse(
            pdf,
            content_type='application/pdf',
        )
        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_inventario.pdf"'
        )
        return respuesta

    # ------------------------------------------------------
    # EXPORTAR EXCEL
    # ------------------------------------------------------
    if formato == 'excel':
        libro = Workbook()

        hoja_resumen = libro.active
        hoja_resumen.title = 'Resumen'

        hoja_resumen.append(['REPORTE DE INVENTARIO GIMM'])
        hoja_resumen.append(['Productos incluidos', len(detalle)])
        hoja_resumen.append([
            'Movimientos de entrada',
            total_movimientos_entrada,
        ])
        hoja_resumen.append([
            'Movimientos de salida',
            total_movimientos_salida,
        ])
        hoja_resumen.append(['Cantidad de ajustes', total_ajustes])
        hoja_resumen.append([
            'Productos bajo mínimo',
            productos_bajo_minimo,
        ])
        hoja_resumen.append([
            'Valor del inventario',
            float(valor_inventario),
        ])
        hoja_resumen.append([])
        hoja_resumen.append(['Filtros aplicados'])
        hoja_resumen.append(['Búsqueda', buscar or 'Todos'])
        hoja_resumen.append(['Estado', estado.capitalize()])
        hoja_resumen.append([
            'Tipo',
            (
                TipoArticulo.objects.filter(pk=tipo_id).values_list(
                    'nombre',
                    flat=True,
                ).first()
                if tipo_id else 'Todos'
            ),
        ])

        hoja_detalle = libro.create_sheet('Detalle')

        hoja_detalle.append([
            'Código',
            'Producto',
            'Tipo',
            'Categoría',
            'Unidad',
            'Stock actual',
            'Stock mínimo',
            'Entradas acumuladas',
            'Salidas acumuladas',
            'Número de ajustes',
            'Último ajuste (stock contado)',
            'Fecha último ajuste',
            'Valor a precio de compra',
            'Estado',
        ])

        for fila in detalle:
            producto = fila['producto']
            fecha_excel = fila['fecha_ultimo_ajuste']
            if fecha_excel is not None:
                fecha_excel = timezone.localtime(fecha_excel).replace(tzinfo=None)

            hoja_detalle.append([
                producto.codigo,
                producto.nombre,
                producto.tipo.nombre,
                producto.categoria.nombre,
                producto.get_unidad_medida_display(),
                float(fila['stock']),
                float(fila['stock_minimo']),
                float(fila['entradas']),
                float(fila['salidas']),
                fila['ajustes'],
                (
                    float(fila['ultimo_ajuste'])
                    if fila['ultimo_ajuste'] is not None
                    else None
                ),
                fecha_excel,
                float(fila['valor']),
                'Stock bajo' if fila['bajo_minimo'] else 'Normal',
            ])

        encabezado = PatternFill(
            fill_type='solid',
            fgColor='263B5B',
        )

        for hoja in (hoja_resumen, hoja_detalle):
            for celda in hoja[1]:
                celda.font = Font(
                    bold=True,
                    color='FFFFFF',
                )
                celda.fill = encabezado
                celda.alignment = Alignment(horizontal='center')

        for fila in range(2, hoja_detalle.max_row + 1):
            for columna in (6, 7, 8, 9, 11):
                hoja_detalle.cell(
                    row=fila,
                    column=columna,
                ).number_format = '#,##0.00'

            hoja_detalle.cell(
                row=fila,
                column=13,
            ).number_format = '$#,##0.00'

        hoja_resumen.column_dimensions['A'].width = 32
        hoja_resumen.column_dimensions['B'].width = 25

        anchos = [
            16, 30, 20, 22, 15, 15, 15,
            20, 20, 18, 25, 22, 24, 16,
        ]

        for numero, ancho in enumerate(anchos, start=1):
            hoja_detalle.column_dimensions[
                hoja_detalle.cell(row=1, column=numero).column_letter
            ].width = ancho

        hoja_detalle.freeze_panes = 'A2'
        hoja_detalle.auto_filter.ref = hoja_detalle.dimensions

        respuesta = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )
        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_inventario.xlsx"'
        )

        libro.save(respuesta)
        return respuesta

    return render(
        request,
        'reportes/inventario.html',
        contexto,
    )
# ==========================================================
# MODULO DE ENTRENAMIENTOS
# ==========================================================

def generar_sesiones_programadas(programacion):
    """
    Genera sesiones futuras hasta cubrir ocho semanas.
    No duplica sesiones ya existentes.
    No modifica sesiones pasadas ni asistencias.
    """

    hoy = timezone.localdate()

    limite = max(
        hoy + timedelta(weeks=8),
        programacion.fecha_inicio
    )

    if programacion.fecha_fin:
        limite = min(limite, programacion.fecha_fin)

    fecha_actual = max(programacion.fecha_inicio, hoy)
    creadas = 0

    while fecha_actual <= limite:

        semanas_transcurridas = (
            fecha_actual - programacion.fecha_inicio
        ).days // 7

        semana_valida = (
            semanas_transcurridas % programacion.intervalo_semanas == 0
        )

        if (
            semana_valida
            and fecha_actual.weekday() in programacion.dias_semana
        ):
            _, creada = HorarioEntrenamiento.objects.get_or_create(
                programacion=programacion,
                fecha=fecha_actual,
                defaults={
                    'entrenamiento': programacion.entrenamiento,
                    'hora_inicio': programacion.hora_inicio,
                    'hora_fin': programacion.hora_fin,
                    'estado': 'PROGRAMADO',
                }
            )

            if creada:
                creadas += 1

        fecha_actual += timedelta(days=1)

    return creadas


@login_required
def lista_entrenamientos(request):

    entrenamientos = Entrenamiento.objects.select_related(
        'instructor'
    ).order_by('nombre')

    return render(
        request,
        'accounts/entrenamientos/lista.html',
        {
            'entrenamientos': entrenamientos,
        }
    )


@login_required
def nuevo_entrenamiento(request):

    instructores = User.objects.filter(
        is_active=True
    ).order_by('username')

    if request.method == 'POST':

        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        instructor_id = request.POST.get('instructor', '').strip()
        capacidad_texto = request.POST.get('capacidad', '0').strip()

        if not nombre:
            messages.error(request, 'El nombre del entrenamiento es obligatorio.')

        else:
            try:
                capacidad = int(capacidad_texto)

                if capacidad < 0:
                    raise ValueError

                instructor = None

                if instructor_id:
                    instructor = get_object_or_404(
                        User,
                        pk=instructor_id,
                        is_active=True
                    )

                Entrenamiento.objects.create(
                    nombre=nombre,
                    descripcion=descripcion,
                    instructor=instructor,
                    capacidad=capacidad,
                )

                messages.success(
                    request,
                    'Entrenamiento registrado correctamente.'
                )

                return redirect('lista_entrenamientos')

            except ValueError:
                messages.error(
                    request,
                    'La capacidad debe ser un número entero igual o mayor que cero.'
                )

    return render(
        request,
        'accounts/entrenamientos/nuevo.html',
        {
            'instructores': instructores,
        }
    )


@login_required
def nueva_programacion(request):

    entrenamientos = Entrenamiento.objects.filter(
        activo=True
    ).order_by('nombre')

    dias = [
        (0, 'Lunes'),
        (1, 'Martes'),
        (2, 'Miércoles'),
        (3, 'Jueves'),
        (4, 'Viernes'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    if request.method == 'POST':

        try:
            entrenamiento = get_object_or_404(
                Entrenamiento,
                pk=request.POST.get('entrenamiento'),
                activo=True
            )

            fecha_inicio = date.fromisoformat(
                request.POST.get('fecha_inicio', '')
            )

            fecha_fin_texto = request.POST.get('fecha_fin', '').strip()

            fecha_fin = (
                date.fromisoformat(fecha_fin_texto)
                if fecha_fin_texto else None
            )

            hora_inicio = request.POST.get('hora_inicio', '')
            hora_fin = request.POST.get('hora_fin', '')

            dias_semana = [
                int(dia)
                for dia in request.POST.getlist('dias_semana')
            ]

            intervalo = int(
                request.POST.get('intervalo_semanas', '1')
            )

            programacion = ProgramacionRecurrente(
                entrenamiento=entrenamiento,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                dias_semana=dias_semana,
                hora_inicio=hora_inicio,
                hora_fin=hora_fin,
                intervalo_semanas=intervalo,
            )

            programacion.full_clean()
            programacion.save()

            creadas = generar_sesiones_programadas(programacion)

            messages.success(
                request,
                f'Programación creada correctamente. '
                f'Se generaron {creadas} sesiones.'
            )

            return redirect('calendario_entrenamientos')

        except (ValueError, TypeError):
            messages.error(
                request,
                'Revisa las fechas, horarios e intervalo ingresados.'
            )

        except Exception as error:
            from django.core.exceptions import ValidationError

            if isinstance(error, ValidationError):
                messages.error(
                    request,
                    ' '.join(error.messages)
                )
            else:
                logger.exception(
                    'Error al crear programación de entrenamiento'
                )
                messages.error(
                    request,
                    'No se pudo guardar la programación. Revisa los datos.'
                )

    return render(
        request,
        'accounts/entrenamientos/programacion.html',
        {
            'entrenamientos': entrenamientos,
            'dias': dias,
        }
    )


@login_required
def calendario_entrenamientos(request):

    programaciones = ProgramacionRecurrente.objects.filter(
        activo=True
    ).select_related('entrenamiento')

    for programacion in programaciones:
        generar_sesiones_programadas(programacion)

    hoy = timezone.localdate()

    sesiones = HorarioEntrenamiento.objects.filter(
        eliminada=False,
        fecha__gte=hoy - timedelta(days=7),
        fecha__lte=hoy + timedelta(weeks=8)
    ).select_related(
        'entrenamiento',
        'entrenamiento__instructor',
    ).order_by(
        'fecha',
        'hora_inicio'
    )

    return render(
        request,
        'accounts/entrenamientos/calendario.html',
        {
            'sesiones': sesiones,
            'hoy': hoy,
        }
    )

# ==========================================================
# ASIGNACIONES Y ASISTENCIA DE ENTRENAMIENTOS
# ==========================================================

@login_required
def gestionar_sesion(request, horario_id):
    horario = get_object_or_404(
        HorarioEntrenamiento.objects.select_related(
            'entrenamiento',
            'entrenamiento__instructor',
        ),
        pk=horario_id,
    )

    if request.method == 'POST':
        accion = request.POST.get('accion')

        # --------------------------------------------------
        # ASIGNAR SOCIOS
        # --------------------------------------------------
        if accion == 'asignar':
            if horario.estado != 'PROGRAMADO':
                messages.error(
                    request,
                    'Solo se pueden asignar socios a sesiones programadas.'
                )
                return redirect('gestionar_sesion', horario_id=horario.pk)

            socios_ids = request.POST.getlist('socios')

            if not socios_ids:
                messages.warning(request, 'Selecciona al menos un socio.')
                return redirect('gestionar_sesion', horario_id=horario.pk)

            asignados = 0
            duplicados = 0
            sin_cupo = 0

            with transaction.atomic():
                horario_bloqueado = (
                    HorarioEntrenamiento.objects
                    .select_for_update()
                    .get(pk=horario.pk)
                )

                for socio in Socio.objects.filter(
                    pk__in=socios_ids,
                    activo=True,
                ):
                    asignacion = (
                        AsignacionSocio.objects
                        .select_for_update()
                        .filter(horario=horario_bloqueado, socio=socio)
                        .first()
                    )

                    if asignacion and asignacion.estado == 'ACTIVA':
                        duplicados += 1
                        continue

                    inscritos = AsignacionSocio.objects.filter(
                        horario=horario_bloqueado,
                        estado='ACTIVA',
                    ).count()

                    capacidad = horario_bloqueado.entrenamiento.capacidad

                    if capacidad > 0 and inscritos >= capacidad:
                        sin_cupo += 1
                        continue

                    if asignacion:
                        asignacion.estado = 'ACTIVA'
                        asignacion.observacion = ''
                        asignacion.save(
                            update_fields=['estado', 'observacion']
                        )
                    else:
                        AsignacionSocio.objects.create(
                            horario=horario_bloqueado,
                            socio=socio,
                        )

                    asignados += 1

            if asignados:
                messages.success(
                    request,
                    f'Se asignaron {asignados} socio(s) correctamente.'
                )
            if duplicados:
                messages.info(
                    request,
                    f'{duplicados} socio(s) ya estaban inscritos.'
                )
            if sin_cupo:
                messages.warning(
                    request,
                    f'No se asignaron {sin_cupo} socio(s) porque no hay cupos.'
                )

            return redirect('gestionar_sesion', horario_id=horario.pk)

        # --------------------------------------------------
        # CANCELAR INSCRIPCIÓN
        # --------------------------------------------------
        elif accion == 'cancelar':
            asignacion_id = request.POST.get('asignacion_id')

            asignacion = get_object_or_404(
                AsignacionSocio,
                pk=asignacion_id,
                horario=horario,
            )

            asignacion.estado = 'CANCELADA'
            asignacion.save(update_fields=['estado'])

            messages.success(
                request,
                f'Se canceló la inscripción de {asignacion.socio}. '
                'El historial se conserva.'
            )

            return redirect('gestionar_sesion', horario_id=horario.pk)

        # --------------------------------------------------
        # REGISTRAR ASISTENCIA
        # --------------------------------------------------
        elif accion == 'asistencia':
            if horario.estado == 'CANCELADO':
                messages.error(
                    request,
                    'No se puede registrar asistencia en una sesión cancelada.'
                )
                return redirect('gestionar_sesion', horario_id=horario.pk)

            estados_validos = {
                'PRESENTE',
                'AUSENTE',
                'TARDANZA',
                'JUSTIFICADO',
            }

            with transaction.atomic():
                asignaciones = AsignacionSocio.objects.filter(
                    horario=horario,
                    estado='ACTIVA',
                )

                for asignacion in asignaciones:
                    estado = request.POST.get(
                        f'estado_{asignacion.pk}',
                        'PRESENTE',
                    )

                    if estado not in estados_validos:
                        continue

                    observacion = request.POST.get(
                        f'observacion_{asignacion.pk}',
                        '',
                    ).strip()

                    AsistenciaEntrenamiento.objects.update_or_create(
                        asignacion=asignacion,
                        defaults={
                            'estado': estado,
                            'observacion': observacion,
                        },
                    )

            messages.success(
                request,
                'La asistencia se guardó correctamente.'
            )

            return redirect('gestionar_sesion', horario_id=horario.pk)

    # ------------------------------------------------------
    # INFORMACIÓN PARA LA PLANTILLA
    # ------------------------------------------------------
    asignaciones = (
        AsignacionSocio.objects
        .filter(horario=horario)
        .select_related('socio', 'asistencia')
        .order_by('socio__apellidos', 'socio__nombres')
    )

    inscritos = asignaciones.filter(estado='ACTIVA').count()
    capacidad = horario.entrenamiento.capacidad

    if capacidad > 0:
        cupos_disponibles = max(capacidad - inscritos, 0)
    else:
        cupos_disponibles = None

    socios_disponibles = Socio.objects.filter(
        activo=True,
    ).exclude(
        asignaciones_entrenamiento__horario=horario,
        asignaciones_entrenamiento__estado='ACTIVA',
    ).order_by('apellidos', 'nombres')

    return render(
        request,
        'accounts/entrenamientos/gestionar_sesion.html',
        {
            'sesion': horario,
            'asignaciones': asignaciones,
            'socios_disponibles': socios_disponibles,
            'inscritos': inscritos,
            'capacidad': capacidad,
            'cupos_disponibles': cupos_disponibles,
        }
    )


# ==========================================================
# MANTENIMIENTO DE USUARIOS GIMM
# ==========================================================

from functools import wraps
from django.views.decorators.http import require_POST


def solo_administrador(vista):
    @wraps(vista)
    @login_required
    def protegida(request, *args, **kwargs):
        perfil = getattr(request.user, 'profile', None)

        autorizado = (
            request.user.is_superuser
            or (
                perfil is not None
                and perfil.role == 'ADMIN'
                and perfil.active
            )
        )

        if not autorizado:
            return HttpResponseForbidden(
                'No tienes permisos para administrar usuarios.'
            )

        return vista(request, *args, **kwargs)

    return protegida


def total_administradores_activos():
    return User.objects.filter(
        is_active=True,
        profile__active=True,
        profile__role='ADMIN',
    ).count()


@solo_administrador
def lista_usuarios(request):
    usuarios = User.objects.select_related(
        'profile'
    ).all().order_by('username')

    buscar = request.GET.get('buscar', '').strip()
    rol = request.GET.get('rol', '').strip()
    estado = request.GET.get('estado', '').strip()

    if buscar:
        usuarios = usuarios.filter(
            Q(username__icontains=buscar)
            | Q(first_name__icontains=buscar)
            | Q(last_name__icontains=buscar)
            | Q(email__icontains=buscar)
            | Q(profile__phone__icontains=buscar)
        )

    if rol in ['ADMIN', 'RECEPTION', 'INSTRUCTOR']:
        usuarios = usuarios.filter(profile__role=rol)

    if estado == 'activo':
        usuarios = usuarios.filter(
            is_active=True,
            profile__active=True,
        )
    elif estado == 'inactivo':
        usuarios = usuarios.filter(
            Q(is_active=False) | Q(profile__active=False)
        )

    return render(
        request,
        'accounts/usuarios/lista.html',
        {
            'usuarios': usuarios,
            'buscar': buscar,
            'rol_seleccionado': rol,
            'estado_seleccionado': estado,
            'total_usuarios': User.objects.count(),
            'roles': Profile.ROLE_CHOICES,
        },
    )


@solo_administrador
def nuevo_usuario(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        nombres = request.POST.get('first_name', '').strip()
        apellidos = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        telefono = request.POST.get('phone', '').strip()
        rol = request.POST.get('role', 'RECEPTION')
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if not all([username, nombres, apellidos, password1, password2]):
            messages.error(request, 'Completa los campos obligatorios.')
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, 'Ese nombre de usuario ya existe.')
        elif rol not in dict(Profile.ROLE_CHOICES):
            messages.error(request, 'El rol seleccionado no es válido.')
        elif len(password1) < 8:
            messages.error(request, 'La contraseña debe tener al menos 8 caracteres.')
        elif password1 != password2:
            messages.error(request, 'Las contraseñas no coinciden.')
        else:
            with transaction.atomic():
                usuario = User.objects.create_user(
                    username=username,
                    password=password1,
                    first_name=nombres,
                    last_name=apellidos,
                    email=email,
                )

                Profile.objects.create(
                    user=usuario,
                    phone=telefono,
                    role=rol,
                    active=True,
                )

            messages.success(request, 'Usuario creado correctamente.')
            return redirect('lista_usuarios')

    return render(
        request,
        'accounts/usuarios/formulario.html',
        {
            'modo': 'nuevo',
            'roles': Profile.ROLE_CHOICES,
        },
    )


@solo_administrador
def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(User, pk=usuario_id)
    perfil, _ = Profile.objects.get_or_create(user=usuario)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        nombres = request.POST.get('first_name', '').strip()
        apellidos = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        telefono = request.POST.get('phone', '').strip()
        rol = request.POST.get('role', '')

        if not all([username, nombres, apellidos]):
            messages.error(request, 'Completa los campos obligatorios.')
        elif User.objects.filter(
            username__iexact=username
        ).exclude(pk=usuario.pk).exists():
            messages.error(request, 'Ese nombre de usuario ya pertenece a otra cuenta.')
        elif rol not in dict(Profile.ROLE_CHOICES):
            messages.error(request, 'El rol seleccionado no es válido.')
        elif (
            perfil.role == 'ADMIN'
            and rol != 'ADMIN'
            and usuario.is_active
            and perfil.active
            and total_administradores_activos() <= 1
        ):
            messages.error(request, 'No puedes quitar el rol al último administrador activo.')
        elif usuario.pk == request.user.pk and rol != 'ADMIN':
            messages.error(request, 'No puedes quitarte tu propio rol de administrador.')
        else:
            usuario.username = username
            usuario.first_name = nombres
            usuario.last_name = apellidos
            usuario.email = email
            usuario.save()

            perfil.phone = telefono
            perfil.role = rol
            perfil.save()

            messages.success(request, 'Usuario actualizado correctamente.')
            return redirect('lista_usuarios')

    return render(
        request,
        'accounts/usuarios/formulario.html',
        {
            'modo': 'editar',
            'usuario': usuario,
            'perfil': perfil,
            'roles': Profile.ROLE_CHOICES,
        },
    )


@solo_administrador
@require_POST
def cambiar_estado_usuario(request, usuario_id):
    usuario = get_object_or_404(User, pk=usuario_id)
    perfil, _ = Profile.objects.get_or_create(user=usuario)

    if usuario.pk == request.user.pk:
        messages.error(request, 'No puedes desactivar tu propia cuenta.')
    elif (
        usuario.is_active
        and perfil.active
        and perfil.role == 'ADMIN'
        and total_administradores_activos() <= 1
    ):
        messages.error(request, 'No puedes desactivar al último administrador activo.')
    else:
        nuevo_estado = not (usuario.is_active and perfil.active)
        usuario.is_active = nuevo_estado
        usuario.save(update_fields=['is_active'])

        perfil.active = nuevo_estado
        perfil.save(update_fields=['active'])

        messages.success(
            request,
            'Usuario activado correctamente.' if nuevo_estado
            else 'Usuario desactivado correctamente.'
        )

    return redirect('lista_usuarios')


@solo_administrador
def cambiar_password_usuario(request, usuario_id):
    usuario = get_object_or_404(User, pk=usuario_id)

    if request.method == 'POST':
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if len(password1) < 8:
            messages.error(request, 'La contraseña debe tener al menos 8 caracteres.')
        elif password1 != password2:
            messages.error(request, 'Las contraseñas no coinciden.')
        else:
            usuario.set_password(password1)
            usuario.save(update_fields=['password'])
            messages.success(request, 'Contraseña actualizada correctamente.')
            return redirect('lista_usuarios')

    return render(
        request,
        'accounts/usuarios/password.html',
        {'usuario': usuario},
    )
# ==========================================================
# ELIMINAR SESION DEL CALENDARIO
# ==========================================================

@login_required
@require_POST
def eliminar_sesion(request, horario_id):

    horario = get_object_or_404(
        HorarioEntrenamiento,
        pk=horario_id,
        eliminada=False,
    )

    horario.eliminada = True
    horario.save(update_fields=['eliminada'])

    messages.success(
        request,
        'La sesión fue eliminada del calendario correctamente.'
    )

    return redirect('calendario_entrenamientos')

# ==========================================================
# REPORTE DE ENTRENAMIENTOS
# ==========================================================

@login_required
def reporte_entrenamientos(request):

    from django.db.models import Prefetch

    fecha_desde = request.GET.get('fecha_desde', '').strip()
    fecha_hasta = request.GET.get('fecha_hasta', '').strip()
    entrenamiento_id = request.GET.get('entrenamiento', '').strip()
    instructor_id = request.GET.get('instructor', '').strip()

    sesiones = HorarioEntrenamiento.objects.filter(
        eliminada=False
    ).select_related(
        'entrenamiento',
        'entrenamiento__instructor',
    ).prefetch_related(
        Prefetch(
            'asignaciones',
            queryset=AsignacionSocio.objects.filter(
                estado='ACTIVA'
            ).select_related(
                'socio',
                'asistencia',
            )
        )
    )

    if fecha_desde:
        try:
            date_desde = date.fromisoformat(fecha_desde)
            sesiones = sesiones.filter(fecha__gte=date_desde)
        except ValueError:
            fecha_desde = ''

    if fecha_hasta:
        try:
            date_hasta = date.fromisoformat(fecha_hasta)
            sesiones = sesiones.filter(fecha__lte=date_hasta)
        except ValueError:
            fecha_hasta = ''

    if entrenamiento_id:
        sesiones = sesiones.filter(
            entrenamiento_id=entrenamiento_id
        )

    if instructor_id:
        sesiones = sesiones.filter(
            entrenamiento__instructor_id=instructor_id
        )

    sesiones = list(sesiones.order_by('fecha', 'hora_inicio'))

    detalle = []

    total_inscritos = 0
    total_presentes = 0
    total_ausentes = 0
    total_tardanzas = 0
    total_justificados = 0
    total_pendientes = 0

    for sesion in sesiones:

        asignaciones = list(sesion.asignaciones.all())

        conteos = {
            'PRESENTE': 0,
            'AUSENTE': 0,
            'TARDANZA': 0,
            'JUSTIFICADO': 0,
            'PENDIENTE': 0,
        }

        socios = []

        for asignacion in asignaciones:

            asistencia = getattr(asignacion, 'asistencia', None)

            estado = (
                asistencia.estado
                if asistencia else 'PENDIENTE'
            )

            if estado not in conteos:
                estado = 'PENDIENTE'

            conteos[estado] += 1

            socios.append({
                'nombre': (
                    f'{asignacion.socio.apellidos} '
                    f'{asignacion.socio.nombres}'
                ),
                'cedula': asignacion.socio.cedula,
                'estado': estado,
                'observacion': (
                    asistencia.observacion
                    if asistencia else ''
                ),
            })

        inscritos = len(asignaciones)

        total_inscritos += inscritos
        total_presentes += conteos['PRESENTE']
        total_ausentes += conteos['AUSENTE']
        total_tardanzas += conteos['TARDANZA']
        total_justificados += conteos['JUSTIFICADO']
        total_pendientes += conteos['PENDIENTE']

        detalle.append({
            'sesion': sesion,
            'socios': socios,
            'inscritos': inscritos,
            'presentes': conteos['PRESENTE'],
            'ausentes': conteos['AUSENTE'],
            'tardanzas': conteos['TARDANZA'],
            'justificados': conteos['JUSTIFICADO'],
            'pendientes': conteos['PENDIENTE'],
        })

    total_sesiones = len(sesiones)

    total_realizadas = sum(
        1 for s in sesiones if s.estado == 'REALIZADO'
    )

    total_programadas = sum(
        1 for s in sesiones if s.estado == 'PROGRAMADO'
    )

    total_canceladas = sum(
        1 for s in sesiones if s.estado == 'CANCELADO'
    )

    entrenamientos = Entrenamiento.objects.filter(
        activo=True
    ).order_by('nombre')

    instructores = User.objects.filter(
        is_active=True,
        entrenamientos_asignados__isnull=False,
    ).distinct().order_by('username')

    contexto = {
        'detalle': detalle,
        'entrenamientos': entrenamientos,
        'instructores': instructores,

        'fecha_desde': fecha_desde,
        'fecha_hasta': fecha_hasta,
        'entrenamiento_seleccionado': entrenamiento_id,
        'instructor_seleccionado': instructor_id,

        'total_sesiones': total_sesiones,
        'total_realizadas': total_realizadas,
        'total_programadas': total_programadas,
        'total_canceladas': total_canceladas,

        'total_inscritos': total_inscritos,
        'total_presentes': total_presentes,
        'total_ausentes': total_ausentes,
        'total_tardanzas': total_tardanzas,
        'total_justificados': total_justificados,
        'total_pendientes': total_pendientes,

        'es_pdf': False,
    }

    formato = request.GET.get('formato', '')

    if formato == 'pdf':

        contexto['es_pdf'] = True

        html = render_to_string(
            'reportes/entrenamientos.html',
            contexto,
            request=request,
        )

        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri('/')
        ).write_pdf()

        respuesta = HttpResponse(
            pdf,
            content_type='application/pdf'
        )

        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_entrenamientos.pdf"'
        )

        return respuesta

    if formato == 'excel':

        libro = Workbook()

        hoja = libro.active
        hoja.title = 'Resumen'

        hoja.append(['REPORTE DE ENTRENAMIENTOS GIMM'])
        hoja.append([])
        hoja.append(['INDICADOR', 'RESULTADO'])

        indicadores = [
            ('Total de sesiones', total_sesiones),
            ('Sesiones realizadas', total_realizadas),
            ('Sesiones programadas', total_programadas),
            ('Sesiones canceladas', total_canceladas),
            ('Socios inscritos', total_inscritos),
            ('Presentes', total_presentes),
            ('Ausentes', total_ausentes),
            ('Tardanzas', total_tardanzas),
            ('Justificados', total_justificados),
            ('Pendientes de asistencia', total_pendientes),
        ]

        for indicador in indicadores:
            hoja.append(list(indicador))

        for celda in hoja[1]:
            celda.font = Font(bold=True, size=14)

        for celda in hoja[3]:
            celda.font = Font(bold=True, color='FFFFFF')
            celda.fill = PatternFill(
                fill_type='solid',
                fgColor='2563EB'
            )

        hoja.column_dimensions['A'].width = 35
        hoja.column_dimensions['B'].width = 22

        detalle_excel = libro.create_sheet('Detalle')

        detalle_excel.append([
            'Fecha',
            'Hora',
            'Entrenamiento',
            'Instructor',
            'Estado sesión',
            'Socio',
            'Cédula',
            'Asistencia',
            'Observación',
        ])

        for celda in detalle_excel[1]:
            celda.font = Font(bold=True, color='FFFFFF')
            celda.fill = PatternFill(
                fill_type='solid',
                fgColor='2563EB'
            )

        for fila in detalle:

            sesion = fila['sesion']

            if fila['socios']:

                for socio in fila['socios']:
                    detalle_excel.append([
                        sesion.fecha,
                        sesion.hora_inicio.strftime('%H:%M'),
                        sesion.entrenamiento.nombre,
                        sesion.entrenamiento.instructor.username
                        if sesion.entrenamiento.instructor else '',
                        sesion.get_estado_display(),
                        socio['nombre'],
                        socio['cedula'],
                        socio['estado'],
                        socio['observacion'],
                    ])

            else:
                detalle_excel.append([
                    sesion.fecha,
                    sesion.hora_inicio.strftime('%H:%M'),
                    sesion.entrenamiento.nombre,
                    sesion.entrenamiento.instructor.username
                    if sesion.entrenamiento.instructor else '',
                    sesion.get_estado_display(),
                    'Sin socios inscritos',
                    '',
                    '',
                    '',
                ])

        anchos = [15, 12, 25, 22, 18, 30, 15, 18, 35]

        for numero, ancho in enumerate(anchos, start=1):
            letra = detalle_excel.cell(
                row=1,
                column=numero
            ).column_letter

            detalle_excel.column_dimensions[letra].width = ancho

        detalle_excel.freeze_panes = 'A2'
        detalle_excel.auto_filter.ref = detalle_excel.dimensions

        respuesta = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        respuesta['Content-Disposition'] = (
            'attachment; filename="reporte_entrenamientos.xlsx"'
        )

        libro.save(respuesta)

        return respuesta

    return render(
        request,
        'reportes/entrenamientos.html',
        contexto,
    )
