from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):

    ROLE_CHOICES = [
        ('ADMIN', 'Administrador'),
        ('RECEPTION', 'Recepción'),
        ('INSTRUCTOR', 'Instructor'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='RECEPTION'
    )

    active = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

class Socio(models.Model):

    nombres = models.CharField(
        max_length=100
    )

    apellidos = models.CharField(
        max_length=100
    )

    cedula = models.CharField(
        max_length=10,
        unique=True
    )

    telefono = models.CharField(
        max_length=20,
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    fecha_nacimiento = models.DateField(
        null=True,
        blank=True
    )

    fecha_registro = models.DateField(
        auto_now_add=True
    )

    activo = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.nombres} {self.apellidos}"


class Cobro(models.Model):

    METODOS_PAGO = [
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia'),
        ('TARJETA', 'Tarjeta'),
        ('OTRO', 'Otro'),
    ]

    ESTADOS = [
        ('PAGADO', 'Pagado'),
        ('PENDIENTE', 'Pendiente'),
        ('ANULADO', 'Anulado'),
    ]

    socio = models.ForeignKey(
        Socio,
        on_delete=models.PROTECT,
        related_name='cobros'
    )

    concepto = models.CharField(
        max_length=200
    )

    fecha_cobro = models.DateField(
        auto_now_add=True
    )

    fecha_vencimiento = models.DateField(
        null=True,
        blank=True
    )

    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    metodo_pago = models.CharField(
        max_length=20,
        choices=METODOS_PAGO,
        default='EFECTIVO'
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default='PAGADO'
    )

    observacion = models.TextField(
        blank=True
    )

    def __str__(self):
        return f"{self.socio} - ${self.valor}"

        

class TipoArticulo(models.Model):

        nombre = models.CharField(
        max_length=100,
        unique=True
    )

        descripcion = models.TextField(
            blank=True
        )

        activo = models.BooleanField(
            default=True
        )

        def __str__(self):
            return self.nombre


class CategoriaArticulo(models.Model):

    nombre = models.CharField(
        max_length=100
    )

    tipo = models.ForeignKey(
        TipoArticulo,
        on_delete=models.PROTECT,
        related_name='categorias'
    )

    descripcion = models.TextField(
        blank=True
    )

    activo = models.BooleanField(
        default=True
    )

    class Meta:
        unique_together = ('nombre', 'tipo')
        ordering = ['nombre']

    def __str__(self):
        return f"{self.tipo.nombre} - {self.nombre}"

class Producto(models.Model):

    UNIDADES_MEDIDA = [
        ('UNIDAD', 'Unidad'),
        ('CAJA', 'Caja'),
        ('PAQUETE', 'Paquete'),
        ('PAR', 'Par'),
        ('DOCENA', 'Docena'),
        ('KILOGRAMO', 'Kilogramo'),
        ('GRAMO', 'Gramo'),
        ('LITRO', 'Litro'),
        ('MILILITRO', 'Mililitro'),
    ]

    codigo = models.CharField(
        max_length=50,
        unique=True
    )

    nombre = models.CharField(
        max_length=150
    )

    tipo = models.ForeignKey(
        TipoArticulo,
        on_delete=models.PROTECT,
        related_name='productos'
    )

    categoria = models.ForeignKey(
        CategoriaArticulo,
        on_delete=models.PROTECT,
        related_name='productos'
    )

    descripcion = models.TextField(
        blank=True
    )

    proveedor = models.CharField(
        max_length=150,
        blank=True
    )

    precio_compra = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    precio_venta = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    stock = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    stock_minimo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    unidad_medida = models.CharField(
        max_length=20,
        choices=UNIDADES_MEDIDA,
        default='UNIDAD'
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    activo = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class MovimientoInventario(models.Model):

    TIPOS_MOVIMIENTO = [
        ('ENTRADA', 'Entrada'),
        ('SALIDA', 'Salida'),
        ('AJUSTE', 'Ajuste'),
    ]

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name='movimientos'
    )

    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TIPOS_MOVIMIENTO
    )

    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    motivo = models.CharField(
        max_length=200
    )

    observacion = models.TextField(
        blank=True
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='movimientos_inventario'
    )

    def __str__(self):
        return (
            f"{self.producto.nombre} - "
            f"{self.tipo_movimiento} - "
            f"{self.cantidad}"
        )

    
# ============================================================
# MODULO DE ENTRENAMIENTOS
# ============================================================

class Entrenamiento(models.Model):
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    instructor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='entrenamientos_asignados'
    )
    capacidad = models.PositiveIntegerField(
        default=0,
        help_text='0 significa capacidad ilimitada.'
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class ProgramacionRecurrente(models.Model):
    entrenamiento = models.ForeignKey(
        Entrenamiento,
        on_delete=models.PROTECT,
        related_name='programaciones'
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    dias_semana = models.JSONField(
        default=list,
        help_text='0 lunes, 1 martes, 2 miércoles, 3 jueves, 4 viernes, 5 sábado, 6 domingo.'
    )
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    intervalo_semanas = models.PositiveSmallIntegerField(default=1)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha_inicio', 'hora_inicio']

    def clean(self):
        from django.core.exceptions import ValidationError

        if not isinstance(self.dias_semana, list):
            raise ValidationError({
                'dias_semana': 'Debe seleccionar una lista de días.'
            })

        if not self.dias_semana or any(
            type(dia) is not int or dia < 0 or dia > 6
            for dia in self.dias_semana
        ):
            raise ValidationError({
                'dias_semana': 'Seleccione días válidos entre 0 y 6.'
            })

        if self.hora_fin <= self.hora_inicio:
            raise ValidationError({
                'hora_fin': 'La hora de fin debe ser posterior a la hora de inicio.'
            })

        if self.fecha_fin and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({
                'fecha_fin': 'La fecha final no puede ser anterior a la inicial.'
            })

        if self.intervalo_semanas < 1:
            raise ValidationError({
                'intervalo_semanas': 'El intervalo debe ser de al menos una semana.'
            })

    def __str__(self):
        return f'{self.entrenamiento.nombre} - {self.fecha_inicio}'


class HorarioEntrenamiento(models.Model):
    ESTADOS = [
        ('PROGRAMADO', 'Programado'),
        ('REALIZADO', 'Realizado'),
        ('CANCELADO', 'Cancelado'),
    ]

    entrenamiento = models.ForeignKey(
        Entrenamiento,
        on_delete=models.PROTECT,
        related_name='sesiones'
    )
    programacion = models.ForeignKey(
        ProgramacionRecurrente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sesiones_generadas'
    )
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='PROGRAMADO'
    )
    observacion = models.TextField(blank=True)
    eliminada = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha', 'hora_inicio']
        constraints = [
            models.UniqueConstraint(
                fields=['programacion', 'fecha'],
                name='unique_programacion_fecha_gimm'
            )
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.hora_fin <= self.hora_inicio:
            raise ValidationError({
                'hora_fin': 'La hora de fin debe ser posterior a la hora de inicio.'
            })

        if (
            self.programacion_id
            and self.entrenamiento_id
            and self.programacion.entrenamiento_id != self.entrenamiento_id
        ):
            raise ValidationError(
                'La programación debe pertenecer al mismo entrenamiento.'
            )

    def __str__(self):
        return f'{self.entrenamiento.nombre} - {self.fecha}'


class AsignacionSocio(models.Model):
    ESTADOS = [
        ('ACTIVA', 'Activa'),
        ('CANCELADA', 'Cancelada'),
    ]

    horario = models.ForeignKey(
        HorarioEntrenamiento,
        on_delete=models.CASCADE,
        related_name='asignaciones'
    )
    socio = models.ForeignKey(
        Socio,
        on_delete=models.PROTECT,
        related_name='asignaciones_entrenamiento'
    )
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='ACTIVA'
    )
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    observacion = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['horario', 'socio'],
                name='unique_socio_horario_gimm'
            )
        ]

    def __str__(self):
        return f'{self.socio} - {self.horario}'


class AsistenciaEntrenamiento(models.Model):
    ESTADOS = [
        ('PRESENTE', 'Presente'),
        ('AUSENTE', 'Ausente'),
        ('TARDANZA', 'Tardanza'),
        ('JUSTIFICADO', 'Justificado'),
    ]

    asignacion = models.OneToOneField(
        AsignacionSocio,
        on_delete=models.CASCADE,
        related_name='asistencia'
    )
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='PRESENTE'
    )
    hora_registro = models.DateTimeField(auto_now_add=True)
    observacion = models.TextField(blank=True)

    def __str__(self):
        return f'{self.asignacion} - {self.estado}'


class Ejercicio(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    grupo_muscular = models.CharField(max_length=100, blank=True)
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Rutina(models.Model):
    NIVELES = [
        ('PRINCIPIANTE', 'Principiante'),
        ('INTERMEDIO', 'Intermedio'),
        ('AVANZADO', 'Avanzado'),
    ]

    entrenamiento = models.ForeignKey(
        Entrenamiento,
        on_delete=models.PROTECT,
        related_name='rutinas'
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    nivel = models.CharField(
        max_length=20,
        choices=NIVELES,
        default='PRINCIPIANTE'
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class DetalleRutina(models.Model):
    rutina = models.ForeignKey(
        Rutina,
        on_delete=models.CASCADE,
        related_name='detalles'
    )
    ejercicio = models.ForeignKey(
        Ejercicio,
        on_delete=models.PROTECT,
        related_name='detalles_rutina'
    )
    orden = models.PositiveSmallIntegerField(default=1)
    series = models.PositiveSmallIntegerField(default=3)
    repeticiones = models.CharField(
        max_length=30,
        default='12',
        help_text='Ejemplos: 12, 8-12 o 30 segundos.'
    )
    peso = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True
    )
    descanso_segundos = models.PositiveSmallIntegerField(default=60)
    observacion = models.TextField(blank=True)

    class Meta:
        ordering = ['orden']
        constraints = [
            models.UniqueConstraint(
                fields=['rutina', 'orden'],
                name='unique_orden_rutina_gimm'
            )
        ]

    def __str__(self):
        return f'{self.rutina.nombre} - {self.ejercicio.nombre}'    