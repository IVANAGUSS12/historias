from django.contrib.auth.models import Group

ROLE_ADMIN = "admin"
ROLE_AUDITOR_INTERNO = "auditor_interno"
ROLE_COBERTURA = "cobertura"
ROLE_LECTURA = "lectura"

ROLE_LABELS = {
    ROLE_ADMIN: "Admin",
    ROLE_AUDITOR_INTERNO: "Auditor interno",
    ROLE_COBERTURA: "Cobertura/Externo",
    ROLE_LECTURA: "Solo lectura",
}

def get_user_role(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return ROLE_ADMIN

    # Prefer PerfilUsuario if exists
    try:
        perfil = getattr(user, "perfilusuario", None)
        if perfil and perfil.rol:
            return perfil.rol
    except Exception:
        pass

    # Backward-compat: groups
    if user.groups.filter(name__iexact="auditores internos").exists():
        return ROLE_AUDITOR_INTERNO
    if user.groups.filter(name__iexact="auditores externos").exists():
        return ROLE_COBERTURA
    return ROLE_LECTURA

def can_edit_internacion(user):
    role = get_user_role(user)
    return role in (ROLE_ADMIN, ROLE_AUDITOR_INTERNO)

def can_change_estado(user):
    role = get_user_role(user)
    return role in (ROLE_ADMIN, ROLE_AUDITOR_INTERNO)

def can_upload_docs(user):
    role = get_user_role(user)
    return role in (ROLE_ADMIN, ROLE_AUDITOR_INTERNO)

def can_add_notas(user):
    role = get_user_role(user)
    return role in (ROLE_ADMIN, ROLE_AUDITOR_INTERNO)

def can_manage_users(user):
    return bool(user and user.is_authenticated and user.is_superuser)

def can_view_internacion(user, internacion):
    """Cobertura/lectura: solo auditadas (o corte facturación) y filtradas por cobertura asignada si aplica."""
    role = get_user_role(user)
    if role in (ROLE_ADMIN, ROLE_AUDITOR_INTERNO):
        return True

    # Solo historias auditadas (y con egreso) o corte facturación
    if internacion.estado not in ("auditada", "corte_facturacion"):
        return False

    # Si el usuario tiene coberturas asignadas, filtrar
    try:
        perfil = getattr(user, "perfilusuario", None)
        if perfil and perfil.coberturas.exists():
            return internacion.cobertura in [c.nombre for c in perfil.coberturas.all()]
    except Exception:
        pass

    # Backward-compat: un usuario externo fijo
    if role == ROLE_COBERTURA and user.username.upper() == "DIEGO":
        return internacion.cobertura.upper() == "OSDE"

    return True


# Puede crear nueva internación (nueva historia clínica)
def can_create_internacion(user):
    role = get_user_role(user)
    return role in {"admin", "operador", "auditor_interno"}
