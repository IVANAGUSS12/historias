from django.contrib import admin
from .models import (
    Paciente, HistoriaClinica, DocumentoAdjunto, Nota,
    Cobertura, PerfilUsuario, HistorialInternacion
)

@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ("dni","apellido","nombre","fecha_nacimiento")
    search_fields = ("dni","apellido","nombre")

@admin.register(Cobertura)
class CoberturaAdmin(admin.ModelAdmin):
    list_display = ("nombre","plan")
    search_fields = ("nombre","plan")

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("user","rol")
    search_fields = ("user__username",)
    filter_horizontal = ("coberturas",)

class DocumentoAdjuntoInline(admin.TabularInline):
    model = DocumentoAdjunto
    extra = 0
    fields = ("categoria","descripcion","archivo","principal_facturacion","marcado_clave","fecha_carga","usuario_carga")
    readonly_fields = ("fecha_carga","usuario_carga")

class NotaInline(admin.TabularInline):
    model = Nota
    extra = 0
    fields = ("usuario","texto","fecha_creacion")
    readonly_fields = ("fecha_creacion",)

class HistorialInline(admin.TabularInline):
    model = HistorialInternacion
    extra = 0
    fields = ("tipo","descripcion","usuario","creado")
    readonly_fields = ("creado",)

@admin.register(HistoriaClinica)
class HistoriaClinicaAdmin(admin.ModelAdmin):
    list_display = ("nro_internacion","paciente_apellido","paciente_nombre","dni","cobertura","fecha_ingreso","estado","auditor_asignado")
    list_filter = ("estado","cobertura")
    search_fields = ("nro_internacion","dni","paciente_apellido","paciente_nombre","id_internacion")
    inlines = [DocumentoAdjuntoInline, NotaInline, HistorialInline]

@admin.register(DocumentoAdjunto)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = ("historia_clinica","categoria","principal_facturacion","marcado_clave","fecha_carga","usuario_carga")
    list_filter = ("categoria","principal_facturacion","marcado_clave")
    search_fields = ("historia_clinica__nro_internacion","historia_clinica__dni","descripcion")

@admin.register(Nota)
class NotaAdmin(admin.ModelAdmin):
    list_display = ("historia_clinica","usuario","fecha_creacion")
    search_fields = ("historia_clinica__nro_internacion","usuario__username","texto")

@admin.register(HistorialInternacion)
class HistorialAdmin(admin.ModelAdmin):
    list_display = ("historia_clinica","tipo","descripcion","usuario","creado")
    list_filter = ("tipo",)
    search_fields = ("historia_clinica__nro_internacion","descripcion","usuario__username")
