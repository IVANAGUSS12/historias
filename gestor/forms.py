from django import forms
from django.core.exceptions import ValidationError

ALLOWED_TYPES = {"application/pdf","image/jpeg","image/png","image/tiff"}
MAX_MB = 25

class UploadForm(forms.Form):
    file = forms.FileField()

    def clean_file(self):
        f = self.cleaned_data["file"]
        ctype = getattr(f, "content_type", "") or ""
        if ctype not in ALLOWED_TYPES:
            raise ValidationError("Tipo de archivo no permitido.")
        if f.size > MAX_MB * 1024 * 1024:
            raise ValidationError(f"El archivo supera {MAX_MB}MB.")
        return f
