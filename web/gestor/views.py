from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render
from .models import Document

# ===========================
#  A) UI: Cards por categoría
# ===========================
@login_required
def document_hub(request, historia_id: int):
    """
    Renderiza la página con 'cards' agrupadas por categoría.
    AJUSTÁ los filtros según cómo relaciones Document con tu historia/paciente.
    Aquí usamos patient_id == historia_id como ejemplo.
    """
    pid = str(historia_id)

    # Ejemplo de agrupación: cambiá estos queryset a tu realidad
    docs_historia = Document.objects.filter(patient_id=pid).order_by("-created_at")
    docs_estudios = Document.objects.filter(coverage__icontains="estudio", patient_id=pid)
    docs_otros = Document.objects.filter(patient_id=pid).exclude(id__in=docs_historia.values("id")).exclude(id__in=docs_estudios.values("id"))

    categories = {
        "Historia Clínica (Evoluciones)": list(docs_historia),
        "Carpeta de Reportes de Estudios": list(docs_estudios),
        "Otros": list(docs_otros),
    }

    return render(request, "gestor/document_hub.html", {
        "historia_id": historia_id,
        "categories": categories,
    })

# ===================================
#  B) Endpoints: ver/descargar seguro
# ===================================
@login_required
def view_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    if not doc.file:
        raise Http404("No existe el archivo")
    response = FileResponse(doc.file.open("rb"))
    response["Content-Disposition"] = f'inline; filename="{doc.original_name}"'
    return response

@login_required
def download_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    if not doc.file:
        raise Http404("No existe el archivo")
    return FileResponse(doc.file.open("rb"), as_attachment=True, filename=doc.original_name)
