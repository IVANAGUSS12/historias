from django.urls import path
from .views import (
    document_hub,         # página con las cards por categoría
    view_document,        # ver inline
    download_document,    # descargar adjunto
)

app_name = "gestor"

urlpatterns = [
    # UI principal: lista por historia
    path("documentos/<int:historia_id>/", document_hub, name="document_hub"),

    # Ver / Descargar SIN exponer /media/... en pantalla
    path("doc/<uuid:pk>/ver/", view_document, name="doc_view"),
    path("doc/<uuid:pk>/descargar/", download_document, name="doc_download"),
]
