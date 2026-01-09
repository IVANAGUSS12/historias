from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404, JsonResponse
from django.db.models import Q, Count
from django.utils import timezone
from django.urls import reverse

from .models import HistoriaClinica, DocumentoAdjunto, Nota, HistorialInternacion, Cobertura, PerfilUsuario
from .forms import (
    HistoriaClinicaForm, DocumentoForm, CambiarEstadoForm, NotaForm,
    AsignarAuditorForm, UsuarioForm, BootstrapAuthenticationForm
)
from .permissions import (
    can_view_internacion, can_edit_internacion, can_change_estado,
    can_upload_docs, can_add_notas, can_manage_users, get_user_role
)

# -------------------------
# Auth
# -------------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect('panel')
    if request.method == 'POST':
        form = BootstrapAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('panel')
    else:
        form = BootstrapAuthenticationForm()
    return render(request, 'nucleo/login.html', {'form': form})

def logout_view(request):
    if request.method == "POST":
        logout(request)
    return redirect('login')

# -------------------------
# Queryset visibility
# -------------------------
def historias_visibles_queryset(user, qs):
    role = get_user_role(user)
    if role in ("admin", "auditor_interno"):
        return qs

    # externos/lectura: auditadas/corte + (para cobertura_externo) NUEVAS sin asignación
    if role == 'cobertura_externo':
        base_filter = Q(estado='auditada') | Q(estado='corte_facturacion') | Q(estado='sin_auditar', auditor_asignado__isnull=True)
    else:
        base_filter = Q(estado='auditada') | Q(estado='corte_facturacion')
    qs = qs.filter(base_filter)

    # filtrar por coberturas asignadas
    try:
        perfil = getattr(user, "perfilusuario", None)
        if perfil and perfil.coberturas.exists():
            nombres = list(perfil.coberturas.values_list("nombre", flat=True))
            qs = qs.filter(cobertura__in=nombres)
    except Exception:
        pass

    # backward compat
    if user.username.upper() == "DIEGO":
        qs = qs.filter(cobertura__iexact="OSDE")
    return qs

def apply_filters(request, qs):
    q = request.GET.get("q","").strip()
    dni = request.GET.get("dni","").strip()
    apellido = request.GET.get("apellido","").strip()
    nro = request.GET.get("nro","").strip()
    cobertura = request.GET.get("cobertura","").strip()
    f_desde = request.GET.get("desde","").strip()
    f_hasta = request.GET.get("hasta","").strip()

    if q:
        qs = qs.filter(
            Q(nro_internacion__icontains=q) |
            Q(id_internacion__icontains=q) |
            Q(dni__icontains=q) |
            Q(paciente_apellido__icontains=q) |
            Q(paciente_nombre__icontains=q) |
            Q(cobertura__icontains=q)
        )
    if dni:
        qs = qs.filter(dni__icontains=dni)
    if apellido:
        qs = qs.filter(paciente_apellido__icontains=apellido)
    if nro:
        qs = qs.filter(Q(nro_internacion__icontains=nro) | Q(id_internacion__icontains=nro))
    if cobertura:
        qs = qs.filter(cobertura__icontains=cobertura)
    if f_desde:
        qs = qs.filter(fecha_ingreso__gte=f_desde)
    if f_hasta:
        qs = qs.filter(fecha_ingreso__lte=f_hasta)
    return qs

# -------------------------
# Dashboard
# -------------------------
@login_required
def panel_view(request):
    role = get_user_role(request.user)
    if role == 'cobertura_externo':
        return panel_externo_view(request)
    qs = historias_visibles_queryset(request.user, HistoriaClinica.objects.all())

    counts = qs.values("estado").annotate(c=Count("id"))
    counts_map = {x["estado"]: x["c"] for x in counts}
    kpi = {
        "pendiente_carga": counts_map.get("pendiente_carga", 0),
        "sin_auditar": counts_map.get("sin_auditar", 0),
        "auditada": counts_map.get("auditada", 0),
        "retenida": counts_map.get("retenida", 0),
        "observada": counts_map.get("observada", 0),
        "corte_facturacion": counts_map.get("corte_facturacion", 0),
    }

    recientes = qs.select_related("auditor_asignado").order_by("-fecha_actualizacion")[:8]

    # Mis asignadas
    mis_asignadas = HistoriaClinica.objects.filter(auditor_asignado=request.user).order_by("-fecha_actualizacion")[:8] if get_user_role(request.user) in ("admin","auditor_interno") else []

    # Coberturas top
    cob_top = qs.values("cobertura").annotate(c=Count("id")).order_by("-c")[:6]

    return render(request, "nucleo/panel.html", {
        "kpi": kpi,
        "recientes": recientes,
        "mis_asignadas": mis_asignadas,
        "cob_top": cob_top,
    })

# -------------------------
# Lists
# -------------------------
@login_required
def historias_por_estado_view(request, estado):
    qs = historias_visibles_queryset(request.user, HistoriaClinica.objects.filter(estado=estado))
    qs = apply_filters(request, qs).order_by("-fecha_actualizacion")
    # simple pagination
    page = int(request.GET.get("page","1") or 1)
    per_page = 20
    start = (page-1)*per_page
    end = start+per_page
    total = qs.count()
    items = qs[start:end]
    pages = (total + per_page - 1)//per_page
    return render(request, "nucleo/lista_historias.html", {
        "historias": items,
        "estado": estado,
        "total": total,
        "page": page,
        "pages": pages,
    })

@login_required
def historias_sin_auditar_view(request):
    role = get_user_role(request.user)
    if role == 'cobertura_externo':
        return redirect('historias_auditadas')
    return historias_por_estado_view(request, "sin_auditar")

@login_required
def historias_auditadas_view(request):
    return historias_por_estado_view(request, "auditada")

@login_required
def historias_retenidas_view(request):
    role = get_user_role(request.user)
    if role == 'cobertura_externo':
        return redirect('historias_auditadas')
    return historias_por_estado_view(request, "retenida")

# -------------------------
# Create / Detail / Actions
# -------------------------
@login_required
def crear_historia_view(request):
    if not can_edit_internacion(request.user):
        raise PermissionDenied("No tenés permisos para crear internaciones.")
    if request.method == "POST":
        form = HistoriaClinicaForm(request.POST)
        doc_form = DocumentoForm(request.POST, request.FILES)
        if form.is_valid():
            hc = form.save(commit=False)
            hc.usuario_carga = request.user
            hc.usuario_ultima_modificacion = request.user
            hc.save()
            HistorialInternacion.objects.create(historia_clinica=hc, tipo="edicion", descripcion="Creación de internación", usuario=request.user)

            # Documentos (opcional)
            if request.FILES.getlist("archivos"):
                categoria = request.POST.get("categoria")
                descripcion = request.POST.get("descripcion","")
                principal_facturacion = bool(request.POST.get("principal_facturacion"))
                marcado_clave = bool(request.POST.get("marcado_clave"))
                for f in request.FILES.getlist("archivos"):
                    DocumentoAdjunto.objects.create(
                        historia_clinica=hc,
                        categoria=categoria,
                        descripcion=descripcion,
                        archivo=f,
                        usuario_carga=request.user,
                        principal_facturacion=principal_facturacion,
                        marcado_clave=marcado_clave,
                    )
                hc.tiene_novedades_docs = True
                hc.save(update_fields=["tiene_novedades_docs","fecha_actualizacion"])
                HistorialInternacion.objects.create(historia_clinica=hc, tipo="documento", descripcion="Carga inicial de documentos", usuario=request.user)

            messages.success(request, "Internación creada correctamente.")
            return redirect("historia_detalle", pk=hc.pk)
        else:
            messages.error(request, "Revisá los campos marcados.")
    else:
        form = HistoriaClinicaForm()
        doc_form = DocumentoForm()
    return render(request, "nucleo/crear_historia.html", {"form": form, "doc_form": doc_form})

@login_required
def historia_detalle_view(request, pk):
    hc = get_object_or_404(HistoriaClinica.objects.select_related("auditor_asignado"), pk=pk)
    if not can_view_internacion(request.user, hc):
        raise PermissionDenied("No tenés permisos para ver esta internación.")

    # Forms
    edit_form = HistoriaClinicaForm(instance=hc)
    estado_form = CambiarEstadoForm(initial={"estado": hc.estado})
    nota_form = NotaForm()
    doc_form = DocumentoForm()
    asignar_form = AsignarAuditorForm(initial={"auditor_asignado": hc.auditor_asignado})

    if request.method == "POST":
        action = request.POST.get("action","").strip()

        if action == "editar":
            if not can_edit_internacion(request.user):
                raise PermissionDenied
            edit_form = HistoriaClinicaForm(request.POST, instance=hc)
            if edit_form.is_valid():
                obj = edit_form.save(commit=False)
                obj.usuario_ultima_modificacion = request.user
                obj.save()
                HistorialInternacion.objects.create(historia_clinica=hc, tipo="edicion", descripcion="Edición de datos", usuario=request.user)
                messages.success(request, "Datos actualizados.")
                return redirect("historia_detalle", pk=hc.pk)
            messages.error(request, "No se pudo guardar. Revisá los campos.")

        elif action == "cambiar_estado":
            if not can_change_estado(request.user):
                raise PermissionDenied
            estado_form = CambiarEstadoForm(request.POST)
            if estado_form.is_valid():
                nuevo = estado_form.cleaned_data["estado"]
                comentario = estado_form.cleaned_data.get("comentario","").strip()
                anterior = hc.estado
                if nuevo != anterior:
                    hc.estado = nuevo
                    hc.usuario_ultima_modificacion = request.user
                    hc.save(update_fields=["estado","usuario_ultima_modificacion","fecha_actualizacion"])
                    desc = f"Estado: {anterior} → {nuevo}" + (f" — {comentario}" if comentario else "")
                    HistorialInternacion.objects.create(historia_clinica=hc, tipo="estado", descripcion=desc[:255], usuario=request.user)
                    messages.success(request, "Estado actualizado.")
                return redirect("historia_detalle", pk=hc.pk)

        elif action == "asignar_auditor":
            if not can_edit_internacion(request.user):
                raise PermissionDenied
            asignar_form = AsignarAuditorForm(request.POST)
            if asignar_form.is_valid():
                auditor = asignar_form.cleaned_data["auditor_asignado"]
                comentario = asignar_form.cleaned_data.get("comentario","").strip()
                hc.auditor_asignado = auditor
                hc.usuario_ultima_modificacion = request.user
                hc.save(update_fields=["auditor_asignado","usuario_ultima_modificacion","fecha_actualizacion"])
                desc = f"Asignado a: {auditor.username if auditor else '—'}" + (f" — {comentario}" if comentario else "")
                HistorialInternacion.objects.create(historia_clinica=hc, tipo="asignacion", descripcion=desc[:255], usuario=request.user)
                messages.success(request, "Asignación actualizada.")
                return redirect("historia_detalle", pk=hc.pk)

        elif action == "nueva_nota":
            if not can_add_notas(request.user):
                raise PermissionDenied
            nota_form = NotaForm(request.POST)
            if nota_form.is_valid():
                texto = nota_form.cleaned_data["texto"].strip()
                if texto:
                    Nota.objects.create(historia_clinica=hc, usuario=request.user, texto=texto)
                    hc.tiene_novedades_notas = True
                    hc.save(update_fields=["tiene_novedades_notas","fecha_actualizacion"])
                    HistorialInternacion.objects.create(historia_clinica=hc, tipo="nota", descripcion="Nueva nota interna", usuario=request.user)
                    messages.success(request, "Nota agregada.")
                return redirect("historia_detalle", pk=hc.pk)

        elif action == "subir_docs":
            if not can_upload_docs(request.user):
                raise PermissionDenied
            doc_form = DocumentoForm(request.POST, request.FILES)
            if doc_form.is_valid():
                categoria = doc_form.cleaned_data["categoria"]
                descripcion = doc_form.cleaned_data.get("descripcion","")
                principal_facturacion = doc_form.cleaned_data.get("principal_facturacion", False)
                marcado_clave = doc_form.cleaned_data.get("marcado_clave", False)
                files = request.FILES.getlist("archivos")
                if not files:
                    messages.warning(request, "No seleccionaste archivos.")
                    return redirect("historia_detalle", pk=hc.pk)
                for f in files:
                    DocumentoAdjunto.objects.create(
                        historia_clinica=hc,
                        categoria=categoria,
                        descripcion=descripcion,
                        archivo=f,
                        usuario_carga=request.user,
                        principal_facturacion=principal_facturacion,
                        marcado_clave=marcado_clave,
                    )
                hc.tiene_novedades_docs = True
                hc.save(update_fields=["tiene_novedades_docs","fecha_actualizacion"])
                HistorialInternacion.objects.create(historia_clinica=hc, tipo="documento", descripcion=f"Subida masiva ({len(files)} archivo/s)", usuario=request.user)
                messages.success(request, "Documentos cargados.")
                return redirect("historia_detalle", pk=hc.pk)

        elif action == "limpiar_novedades":
            # cualquier usuario que pueda verla puede limpiar sus flags
            hc.tiene_novedades_docs = False
            hc.tiene_novedades_notas = False
            hc.save(update_fields=["tiene_novedades_docs","tiene_novedades_notas","fecha_actualizacion"])
            messages.success(request, "Novedades limpiadas.")
            return redirect("historia_detalle", pk=hc.pk)

    # Data
    documentos = hc.documentos.all()
    notas = hc.notas.select_related("usuario").all()
    historial = hc.historial.select_related("usuario").all()[:50]

    return render(request, "nucleo/historia_detalle.html", {
        "historia": hc,
        "documentos": documentos,
        "notas": notas,
        "historial": historial,
        "edit_form": edit_form,
        "estado_form": estado_form,
        "nota_form": nota_form,
        "doc_form": doc_form,
        "asignar_form": asignar_form,
        "can_edit": can_edit_internacion(request.user),
        "can_change_estado": can_change_estado(request.user),
        "can_upload": can_upload_docs(request.user),
        "can_add_notas": can_add_notas(request.user),
    })

# -------------------------
# File serving (inline)
# -------------------------
@login_required
def ver_documento(request, doc_id):
    doc = get_object_or_404(DocumentoAdjunto, pk=doc_id)
    hc = doc.historia_clinica
    if not can_view_internacion(request.user, hc):
        raise PermissionDenied
    if not doc.archivo:
        raise Http404("Archivo no disponible")
    response = FileResponse(doc.archivo.open("rb"))
    response["Content-Disposition"] = f'inline; filename="{doc.archivo.name}"'
    return response

@login_required
def descargar_documento(request, doc_id):
    doc = get_object_or_404(DocumentoAdjunto, pk=doc_id)
    hc = doc.historia_clinica
    if not can_view_internacion(request.user, hc):
        raise PermissionDenied
    if not doc.archivo:
        raise Http404("Archivo no disponible")
    return FileResponse(doc.archivo.open("rb"), as_attachment=True)

# -------------------------
# Admin: Users
# -------------------------
@login_required
@user_passes_test(can_manage_users)

def usuarios_list_view(request):
    users = User.objects.all().order_by("username")
    perfiles = {p.user_id: p for p in PerfilUsuario.objects.prefetch_related("coberturas").all()}
    rows = []
    for u in users:
        p = perfiles.get(u.id)
        rows.append({
            "user": u,
            "perfil": p,
            "coberturas": list(p.coberturas.all()) if p else [],
        })
    return render(request, "nucleo/usuarios_list.html", {"rows": rows})

@login_required
@user_passes_test(can_manage_users)
def usuario_edit_view(request, user_id=None):
    if user_id:
        user = get_object_or_404(User, pk=user_id)
        perfil = PerfilUsuario.objects.filter(user=user).first()
    else:
        user = User()
        perfil = None

    if request.method == "POST":
        form = UsuarioForm(request.POST, instance=user, perfil=perfil)
        if form.is_valid():
            form.save()
            messages.success(request, "Usuario guardado.")
            return redirect("usuarios_list")
        messages.error(request, "Revisá los campos.")
    else:
        form = UsuarioForm(instance=user, perfil=perfil)

    return render(request, "nucleo/usuarios_form.html", {"form": form, "edit_user": user})

# -------------------------
# Basic API (token header)
# -------------------------
def api_guard(view_func):
    def wrapper(request, *args, **kwargs):
        token = request.headers.get("X-API-TOKEN","").strip()
        expected = (request.META.get("API_TOKEN") or "").strip()  # fallback
        expected = expected or request.GET.get("token","").strip()
        expected = expected or ""
        # Prefer env var via settings
        from django.conf import settings
        expected = getattr(settings, "API_TOKEN", "") or expected
        if not expected or token != expected:
            return JsonResponse({"detail":"Unauthorized"}, status=401)
        return view_func(request, *args, **kwargs)
    return wrapper

@api_guard
def api_internaciones_list(request):
    qs = HistoriaClinica.objects.all().order_by("-fecha_actualizacion")[:200]
    data = [{
        "id": x.id,
        "nro_internacion": x.nro_internacion,
        "id_rastreo": x.id_internacion,
        "dni": x.dni,
        "apellido": x.paciente_apellido,
        "nombre": x.paciente_nombre,
        "cobertura": x.cobertura,
        "fecha_ingreso": x.fecha_ingreso.isoformat() if x.fecha_ingreso else None,
        "fecha_egreso": x.fecha_egreso.isoformat() if x.fecha_egreso else None,
        "estado": x.estado,
        "auditor_asignado": x.auditor_asignado.username if x.auditor_asignado else None,
        "updated_at": x.fecha_actualizacion.isoformat() if x.fecha_actualizacion else None,
    } for x in qs]
    return JsonResponse({"results": data})

@api_guard
def api_internacion_detalle(request, pk):
    x = get_object_or_404(HistoriaClinica, pk=pk)
    docs = list(x.documentos.values("id","categoria","descripcion","fecha_carga","principal_facturacion","marcado_clave"))
    return JsonResponse({
        "id": x.id,
        "nro_internacion": x.nro_internacion,
        "id_rastreo": x.id_internacion,
        "dni": x.dni,
        "apellido": x.paciente_apellido,
        "nombre": x.paciente_nombre,
        "cobertura": x.cobertura,
        "plan": x.plan,
        "centro": x.centro,
        "servicio": x.servicio,
        "sector": x.sector,
        "fecha_ingreso": x.fecha_ingreso.isoformat() if x.fecha_ingreso else None,
        "fecha_egreso": x.fecha_egreso.isoformat() if x.fecha_egreso else None,
        "estado": x.estado,
        "docs": docs,
    })


@login_required
def panel_externo_view(request):
    """Panel simplificado para Auditor Cobertura/Externo.
    - Filtra primero por cobertura (solo las permitidas al usuario)
    - Permite ver 'Nuevas sin asignación' y autoasignarse
    - Muestra 'Mis casos' (asignados a mí) en estado sin_auditar
    - También permite ver 'Auditadas' (solo lectura)
    """
    role = get_user_role(request.user)
    if role != 'cobertura_externo':
        return redirect('panel')

    qs = historias_visibles_queryset(request.user, HistoriaClinica.objects.all())

    # Coberturas disponibles (solo las asignadas al usuario)
    perfil = getattr(request.user, 'perfilusuario', None)
    allowed_coberturas = []
    if perfil:
        allowed_coberturas = list(perfil.coberturas.values_list('nombre', flat=True))

    cobertura = (request.GET.get('cobertura') or '').strip()
    if cobertura:
        qs = qs.filter(cobertura__iexact=cobertura)

    # Tabs
    tab = (request.GET.get('tab') or 'nuevas').strip()
    if tab == 'nuevas':
        historias = qs.filter(estado='sin_auditar', auditor_asignado__isnull=True).order_by('-fecha_ingreso', '-id')
    elif tab == 'mias':
        historias = qs.filter(estado='sin_auditar', auditor_asignado=request.user).order_by('-fecha_ingreso', '-id')
    else:
        tab = 'auditadas'
        historias = qs.filter(estado__in=['auditada', 'corte_facturacion']).order_by('-fecha_ingreso', '-id')

    # Autoasignación
    if request.method == 'POST' and request.POST.get('action') == 'auto_asignar':
        historia_id = request.POST.get('historia_id')
        historia = get_object_or_404(HistoriaClinica, id=historia_id)
        # Revalidar visibilidad + que no esté asignada
        if historias_visibles_queryset(request.user, HistoriaClinica.objects.filter(id=historia.id)).exists() and historia.auditor_asignado_id is None:
            historia.auditor_asignado = request.user
            historia.save(update_fields=['auditor_asignado'])
            messages.success(request, 'Caso asignado correctamente. Ya podés auditarlo.')
        return redirect(f"{reverse('panel')}?tab=mias" + (f"&cobertura={cobertura}" if cobertura else ""))

    return render(request, 'nucleo/panel_externo.html', {
        'tab': tab,
        'cobertura': cobertura,
        'allowed_coberturas': allowed_coberturas,
        'historias': historias,
    })
