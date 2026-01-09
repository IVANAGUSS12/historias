from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from nucleo import views as nucleo_views

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', nucleo_views.login_view, name='login'),
    path('logout/', nucleo_views.logout_view, name='logout'),

    path('panel/', nucleo_views.panel_view, name='panel'),

    path('historia/nueva/', nucleo_views.crear_historia_view, name='crear_historia'),
    path('historia/<int:pk>/', nucleo_views.historia_detalle_view, name='historia_detalle'),

    # Listados por estado
    path('historias/sin-auditar/', nucleo_views.historias_sin_auditar_view, name='historias_sin_auditar'),
    path('historias/auditadas/', nucleo_views.historias_auditadas_view, name='historias_auditadas'),
    path('historias/retenidas/', nucleo_views.historias_retenidas_view, name='historias_retenidas'),

    # Documentos
    path('documento/<int:doc_id>/ver/', nucleo_views.ver_documento, name='ver_documento'),
    path('documento/<int:doc_id>/descargar/', nucleo_views.descargar_documento, name='descargar_documento'),

    # Usuarios (solo admin)
    path('admin-usuarios/', nucleo_views.usuarios_list_view, name='usuarios_list'),
    path('admin-usuarios/nuevo/', nucleo_views.usuario_edit_view, name='usuario_new'),
    path('admin-usuarios/<int:user_id>/', nucleo_views.usuario_edit_view, name='usuario_edit'),

    # API básica
    path('api/internaciones/', nucleo_views.api_internaciones_list, name='api_internaciones_list'),
    path('api/internaciones/<int:pk>/', nucleo_views.api_internacion_detalle, name='api_internacion_detalle'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
