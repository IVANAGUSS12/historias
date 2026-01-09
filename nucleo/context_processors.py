from .permissions import get_user_role, ROLE_LABELS, can_manage_users, can_create_internacion

def user_context(request):
    role = get_user_role(request.user) if request.user.is_authenticated else None
    return {
        "user_role": role,
        "user_role_label": ROLE_LABELS.get(role, role or ""),
        "can_manage_users": can_manage_users(request.user) if request.user.is_authenticated else False,
        "can_create_internacion": can_create_internacion(request.user) if request.user.is_authenticated else False,
    }
