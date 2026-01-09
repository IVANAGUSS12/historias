import uuid, hashlib
from django.db import models
from django.contrib.auth import get_user_model


User = get_user_model()


def upload_to_uuid(instance, filename: str) -> str:
ext = filename.split('.')[-1].lower() if '.' in filename else ''
return f"docs/{instance.created_at:%Y/%m}/{uuid.uuid4().hex}{('.' + ext) if ext else ''}"


class Document(models.Model):
id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)


original_name = models.CharField(max_length=255, db_index=True)
file = models.FileField(upload_to=upload_to_uuid)
size_bytes = models.BigIntegerField(default=0)
content_type = models.CharField(max_length=120, blank=True)


sha256 = models.CharField(max_length=64, unique=True, db_index=True)
version = models.PositiveIntegerField(default=1)


uploaded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="uploaded_docs")
created_at = models.DateTimeField(auto_now_add=True, db_index=True)
updated_at = models.DateTimeField(auto_now=True)


# Campos de negocio opcionales
patient_id = models.CharField(max_length=64, blank=True, db_index=True)
coverage = models.CharField(max_length=128, blank=True, db_index=True)
notes = models.TextField(blank=True)


class Meta:
indexes = [
models.Index(fields=["created_at"]),
models.Index(fields=["coverage", "created_at"]),
]
ordering = ["-created_at"]


def set_sha256(self):
h = hashlib.sha256()
for chunk in self.file.chunks():
h.update(chunk)
self.sha256 = h.hexdigest()


def save(self, *args, **kwargs):
is_new = self._state.adding and self.file
super().save(*args, **kwargs)
if is_new:
self.size_bytes = self.file.size or 0
if not self.sha256:
self.set_sha256()
super().save(update_fields=["size_bytes", "sha256"])