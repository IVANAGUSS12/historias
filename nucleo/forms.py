from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from .models import HistoriaClinica, DocumentoAdjunto, PerfilUsuario, Cobertura, ROLE_CHOICES


class BootstrapAuthenticationForm(AuthenticationForm):
    """AuthenticationForm con clases Bootstrap sin depender de widget_tweaks."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Django trae username/password; agregamos estilos
        for name, field in self.fields.items():
            # Select no aplica acá, todo es input
            base = "form-control"
            field.widget.attrs.setdefault("class", base)
            # placeholders amigables
            if name == "username":
                field.widget.attrs.setdefault("placeholder", "Usuario")
            if name == "password":
                field.widget.attrs.setdefault("placeholder", "Contraseña")

class HistoriaClinicaForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nro_internacion'].required = True
        for name, field in self.fields.items():
            css = "form-control"
            if field.widget.__class__.__name__ in ("Select","SelectMultiple"):
                css = "form-select"
            field.widget.attrs.setdefault("class", css)

    class Meta:
        model = HistoriaClinica
        fields = [
            "nro_internacion",
            "id_internacion",
            "paciente_apellido",
            "paciente_nombre",
            "dni",
            "cobertura",
            "plan",
            "centro",
            "servicio",
            "sector",
            "fecha_ingreso",
            "fecha_egreso",
        ]
        widgets = {
            'fecha_ingreso': forms.DateInput(attrs={'type': 'date'}),
            'fecha_egreso': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'nro_internacion': 'Nro. Internación (manual)',
            'id_internacion': 'ID de Rastreo (auto si vacío)',
            'paciente_nombre': 'Nombre',
            'paciente_apellido': 'Apellido',
            'dni': 'DNI',
            'cobertura': 'Cobertura',
            'plan': 'Plan (opcional)',
            'centro': 'Centro (opcional)',
            'servicio': 'Servicio (opcional)',
            'sector': 'Sector (opcional)',
            'fecha_ingreso': 'Fecha de Ingreso',
            'fecha_egreso': 'Fecha de Egreso (opcional)',
        }

class DocumentoForm(forms.Form):
    categoria = forms.ChoiceField(choices=DocumentoAdjunto.CATEGORIA_CHOICES, label="Categoría", widget=forms.Select(attrs={'class':'form-select'}))
    descripcion = forms.CharField(max_length=255, required=False, label="Descripción (opcional, widget=forms.TextInput(attrs={'class':'form-control'}))")
    principal_facturacion = forms.BooleanField(required=False, label="Principal para facturación", widget=forms.CheckboxInput(attrs={'class':'form-check-input'}))
    marcado_clave = forms.BooleanField(required=False, label="Marcar como clave", widget=forms.CheckboxInput(attrs={'class':'form-check-input'}))
    archivos = forms.FileField(label="Archivo(s)", required=False)

class CambiarEstadoForm(forms.Form):
    estado = forms.ChoiceField(choices=HistoriaClinica._meta.get_field("estado").choices, label="Nuevo estado", widget=forms.Select(attrs={'class':'form-select'}))
    comentario = forms.CharField(widget=forms.Textarea(attrs={"rows":3, "class":"form-control"}), required=False, label="Comentario (opcional)")

class AsignarAuditorForm(forms.Form):
    auditor_asignado = forms.ModelChoiceField(queryset=User.objects.filter(is_active=True).order_by("username"), required=False, label="Auditor asignado", widget=forms.Select(attrs={"class":"form-select"}))
    comentario = forms.CharField(widget=forms.Textarea(attrs={"rows":2, "class":"form-control"}), required=False, label="Comentario (opcional)")

class NotaForm(forms.Form):
    texto = forms.CharField(widget=forms.Textarea(attrs={"rows":3, "class":"form-control"}), label="Nueva nota")

# -------------------------
# Users (Admin)
# -------------------------

class UsuarioForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}), required=False, label="Contraseña (si se quiere setear)")
    rol = forms.ChoiceField(choices=ROLE_CHOICES, required=True, label="Rol", widget=forms.Select(attrs={"class":"form-select"}))
    coberturas = forms.ModelMultipleChoiceField(queryset=Cobertura.objects.all().order_by("nombre"), required=False, widget=forms.SelectMultiple(attrs={"class":"form-select", "size":"10"}), label="Coberturas visibles")

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]

    def __init__(self, *args, **kwargs):
        perfil = kwargs.pop("perfil", None)
        super().__init__(*args, **kwargs)
        self.fields["coberturas"].queryset = Cobertura.objects.all().order_by("nombre")
        if perfil:
            self.fields["rol"].initial = perfil.rol
            self.fields["coberturas"].initial = perfil.coberturas.all()

    def save(self, commit=True):
        user = super().save(commit=False)
        pwd = self.cleaned_data.get("password1")
        if pwd:
            user.set_password(pwd)
        if commit:
            user.save()
            perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
            perfil.rol = self.cleaned_data["rol"]
            perfil.save()
            perfil.coberturas.set(self.cleaned_data.get("coberturas") or [])
        return user
