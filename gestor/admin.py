from django.contrib import admin
from .models import Document

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("original_name","coverage","patient_id","size_bytes","created_at","uploaded_by","version")
    search_fields = ("original_name","coverage","patient_id","sha256")
    list_filter = ("coverage","created_at")
