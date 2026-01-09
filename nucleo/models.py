from django.db import models
from django.contrib.auth.models import User
import uuid

# -------------------------
#  Catalogs / Config
# -------------------------

class Cobertura(models.Model):
    nombre = models.CharField(max_length=120, unique=True)
    plan = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        verbose_name = "Cobertura"
        verbose_name_plural = "Coberturas"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre}{(' - ' + self.plan) if self.plan else ''}"

ROLE_CHOICES = (
    ("admin", "Admin"),
    ("auditor_interno", "Auditor interno"),
    ("cobertura", "Cobertura/Externo"),
    ("lectura", "Solo lectura"),
)

class PerfilUsuario(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    rol = models.CharField(max_length=30, choices=ROLE_CHOICES, default="lectura")
    coberturas = models.ManyToManyField(Cobertura, blank=True)

    class Meta:
        verbose_name = "Perfil de usuario"
        verbose_name_plural = "Perfiles de usuario"

    def __str__(self):
        return f"{self.user.username} ({self.get_rol_display()})"

# -------------------------
#  Core: Paciente / Internación
# -------------------------

ESTADO_CHOICES = (
    ('pendiente_carga', 'Pendiente de carga'),
    ('sin_auditar', 'Sin Auditar'),
    ('auditada', 'Auditada'),
    ('retenida', 'Retenida'),
    ('observada', 'Observada'),
    ('corte_facturacion', 'Corte para Facturación'),
)

class Paciente(models.Model):
    dni = models.CharField(max_length=20, unique=True, verbose_name="DNI")
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=20, blank=True, default="")
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ["apellido", "nombre"]

    def __str__(self):
        return f"{self.apellido}, {self.nombre} ({self.dni})"

class HistoriaClinica(models.Model):
    """Modelo legacy que en la práctica representa una INTERNACIÓN.

    Se mantiene el nombre para no romper rutas y plantillas existentes.
    """
    # IDs
    id_internacion = models.CharField(max_length=100, blank=True, null=True, verbose_name="ID de Rastreo")
    nro_internacion = models.CharField(max_length=60, verbose_name="Nro. Internación", blank=True, default="")  # manual
    paciente = models.ForeignKey(Paciente, on_delete=models.PROTECT, related_name="internaciones", null=True, blank=True)

    # Datos (legacy / transición)
    paciente_nombre = models.CharField(max_length=100)
    paciente_apellido = models.CharField(max_length=100)
    dni = models.CharField(max_length=20, verbose_name="DNI")  # ya NO es único (migración)
    cobertura = models.CharField(max_length=100)
    plan = models.CharField(max_length=120, blank=True, default="")
    centro = models.CharField(max_length=120, blank=True, default="")
    servicio = models.CharField(max_length=120, blank=True, default="")
    sector = models.CharField(max_length=120, blank=True, default="")
    fecha_ingreso = models.DateField()
    fecha_egreso = models.DateField(null=True, blank=True)

    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='sin_auditar')
    auditor_asignado = models.ForeignKey(User, related_name='internaciones_asignadas', on_delete=models.SET_NULL, null=True, blank=True)

    usuario_carga = models.ForeignKey(User, related_name='internaciones_cargadas', on_delete=models.SET_NULL, null=True, editable=False)
    usuario_ultima_modificacion = models.ForeignKey(User, related_name='internaciones_modificadas', on_delete=models.SET_NULL, null=True, blank=True, editable=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    # Flags simples para UI
    tiene_novedades_docs = models.BooleanField(default=False)
    tiene_novedades_notas = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "Internaciones (Historias Clínicas)"
        ordering = ['-fecha_creacion']
        indexes = [
            models.Index(fields=["estado"]),
            models.Index(fields=["dni"]),
            models.Index(fields=["nro_internacion"]),
            models.Index(fields=["cobertura"]),
            models.Index(fields=["fecha_ingreso"]),
        ]

    def __str__(self):
        return f"{self.paciente_apellido}, {self.paciente_nombre} — {self.nro_internacion}"

    def save(self, *args, **kwargs):
        # Genera ID de rastreo si no viene
        if not self.id_internacion:
            self.id_internacion = str(uuid.uuid4()).replace('-', '')[:8].upper()

        # Sincroniza paciente si existe por DNI
        if self.dni and not self.paciente_id:
            dni_norm = str(self.dni).strip()
            pac, _ = Paciente.objects.get_or_create(
                dni=dni_norm,
                defaults={"nombre": self.paciente_nombre, "apellido": self.paciente_apellido}
            )
            # si cambió nombre/apellido, no sobreescribimos automáticamente (auditoría manda)
            self.paciente = pac

        super().save(*args, **kwargs)

    def get_documentos_agrupados(self):
        documentos_agrupados = {}
        for categoria_id, categoria_nombre in DocumentoAdjunto.CATEGORIA_CHOICES:
            documentos = self.documentos.filter(categoria=categoria_id).order_by('fecha_carga')
            if documentos.exists():
                documentos_agrupados[categoria_nombre] = documentos
        return documentos_agrupados

# -------------------------
#  Documentos / Notas / Timeline
# -------------------------

class DocumentoAdjunto(models.Model):
    CATEGORIA_CHOICES = [
        ('orden_internacion', 'Orden de internación'),
        ('consentimientos', 'Consentimiento/s'),
        ('autorizaciones', 'Autorizaciones'),
        ('evoluciones', 'Historia Clínica (Evoluciones)'),
        ('epicrisis', 'Epicrisis'),
        ('laboratorio', 'Carpeta de Laboratorio (kern)'),
        ('medicacion', 'Carpeta de Medicación (TS - AS400)'),
        ('boletines_operatorios', 'Boletines operatorios'),
        ('imagenes', 'Imágenes / Diagnóstico'),
        ('otros', 'Otros'),
    ]

    historia_clinica = models.ForeignKey(HistoriaClinica, related_name='documentos', on_delete=models.CASCADE)
    archivo = models.FileField(upload_to='documentos/%Y/%m/', blank=True, null=True)
    categoria = models.CharField(max_length=50, choices=CATEGORIA_CHOICES)
    descripcion = models.CharField(max_length=255, blank=True, default="")
    fecha_carga = models.DateTimeField(auto_now_add=True)
    usuario_carga = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    principal_facturacion = models.BooleanField(default=False)
    marcado_clave = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "Documentos adjuntos"
        ordering = ['-fecha_carga']
        indexes = [
            models.Index(fields=["categoria"]),
            models.Index(fields=["principal_facturacion"]),
        ]

    def __str__(self):
        return f"Documento {self.get_categoria_display()} — {self.historia_clinica.nro_internacion}"

class Nota(models.Model):
    historia_clinica = models.ForeignKey(HistoriaClinica, related_name='notas', on_delete=models.CASCADE)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    texto = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Notas"
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"Nota de {self.usuario.username} en {self.historia_clinica.nro_internacion}"

EVENTO_CHOICES = (
    ("estado", "Cambio de estado"),
    ("nota", "Nueva nota"),
    ("documento", "Nuevo documento"),
    ("asignacion", "Asignación de auditor"),
    ("edicion", "Edición de datos"),
)

class HistorialInternacion(models.Model):
    historia_clinica = models.ForeignKey(HistoriaClinica, related_name="historial", on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=EVENTO_CHOICES)
    descripcion = models.CharField(max_length=255, blank=True, default="")
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Historial de internación"
        ordering = ["-creado"]

    def __str__(self):
        return f"{self.historia_clinica.nro_internacion} - {self.tipo}"
