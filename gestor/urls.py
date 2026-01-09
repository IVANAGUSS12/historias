from django.urls import path
from .views import home, document_hub, view_document, download_document

app_name = "gestor"
urlpatterns = [
    path("", home, name="home"),
    path("documentos/<int:historia_id>/", document_hub, name="document_hub"),
    path("doc/<uuid:pk>/ver/", view_document, name="doc_view"),
    path("doc/<uuid:pk>/descargar/", download_document, name="doc_download"),
]
