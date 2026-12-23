from crispy_forms.helper import FormHelper
from crispy_forms.layout import Column, Layout, Row
from django import forms
from django.db.models import F, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import Actividad, FichaActividad, Inscripcion, Lugar, Organizador


class FiltroActividadForm(forms.Form):
    """Buscador de actividades. Viaja por GET, por eso es un Form y no un ModelForm."""

    nombre = forms.CharField(required=False, label="Nombre")
    categoria = forms.ChoiceField(
        required=False,
        choices=[("", "Todas")] + Actividad.CATEGORIAS,
        label="Categoría",
    )
    lugar = forms.ModelChoiceField(
        queryset=Lugar.objects.none(),
        required=False,
        empty_label="Todos",
        label="Lugar",
    )
    fecha_desde = forms.DateField(
        required=False, label="Desde", widget=forms.DateInput(attrs={"type": "date"})
    )
    fecha_hasta = forms.DateField(
        required=False, label="Hasta", widget=forms.DateInput(attrs={"type": "date"})
    )
    precio_min = forms.DecimalField(
        required=False, min_value=0, max_digits=6, decimal_places=2, label="Precio mínimo"
    )
    precio_max = forms.DecimalField(
        required=False, min_value=0, max_digits=6, decimal_places=2, label="Precio máximo"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Formulario dinámico, solo se ofrecen los lugares que tienen alguna actividad
        self.fields["lugar"].queryset = (
            Lugar.objects.filter(actividades__isnull=False).distinct().order_by("nombre")
        )

    def clean(self):
        datos = super().clean()
        desde, hasta = datos.get("fecha_desde"), datos.get("fecha_hasta")
        minimo, maximo = datos.get("precio_min"), datos.get("precio_max")

        if desde and hasta and hasta < desde:
            self.add_error("fecha_hasta", "La fecha final no puede ser anterior a la inicial.")
        if minimo is not None and maximo is not None and maximo < minimo:
            self.add_error("precio_max", "El precio máximo no puede ser menor que el mínimo.")
        return datos


class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        # motivo_cancelacion no se edita aquí: solo se rellena desde el formulario de cancelación
        exclude = ["motivo_cancelacion"]
        labels = {
            "nombre": "Nombre de la actividad",
            "precio": "Precio (€)",
            "plazas": "Plazas ofertadas",
        }
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "organizadores": forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # FormHelper: form_tag=False porque el <form> y el csrf_token los pone la plantilla
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            "nombre",
            Row(Column("fecha"), Column("precio"), Column("categoria")),
            Row(Column("lugar"), Column("plazas")),
            "imagen",
            "organizadores",
            "cancelada",
        )
        # Formulario dinámico: solo se ofrecen organizadores activos.
        # Si se edita, se mantienen los que ya tenía la actividad aunque ahora estén inactivos
        activos = Organizador.objects.filter(activo=True)
        if self.instance.pk:
            activos = Organizador.objects.filter(activo=True) | self.instance.organizadores.all()
        self.fields["organizadores"].queryset = activos.distinct().order_by("nombre")

    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        
        if precio is not None and precio < 0:
            raise forms.ValidationError("El precio no puede ser negativo.")
        
        return precio

    def clean_fecha(self):
        fecha = self.cleaned_data["fecha"]
        # Al editar, solo se exige fecha futura si el usuario ha cambiado la fecha
        # Así se puede modificar una actividad que ya ha pasado sin tocar su fecha
        if "fecha" in self.changed_data and fecha < timezone.localdate():
            raise forms.ValidationError("La fecha no puede ser anterior a hoy.")
        return fecha

    def clean(self):
        datos = super().clean()
        plazas = datos.get("plazas")
        lugar = datos.get("lugar")

        # Validación entre campos: se usa add_error para que el mensaje salga junto al campo
        if plazas and lugar and plazas > lugar.aforo:
            self.add_error("plazas", f"Las plazas no pueden superar el aforo del lugar ({lugar.aforo}).")

        # Al editar no se pueden dejar menos plazas que las ya reservadas
        if plazas and self.instance.pk:
            ocupadas = self.instance.plazas_ocupadas()
            if plazas < ocupadas:
                self.add_error("plazas", f"Ya hay {ocupadas} plazas reservadas: no puedes ofertar menos.")
        return datos


class FichaActividadForm(forms.ModelForm):
    class Meta:
        model = FichaActividad
        # La actividad no se pide: la asigna la vista al guardar
        fields = ["descripcion", "edad_minima", "requiere_inscripcion"]
        labels = {
            "descripcion": "Descripción",
            "edad_minima": "Edad mínima",
            "requiere_inscripcion": "Requiere inscripción",
        }
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"edad_minima": "Escribe 0 si no hay edad mínima."}


class InscripcionForm(forms.ModelForm):
    class Meta:
        model = Inscripcion
        fields = ["actividad", "nombre", "email", "telefono", "asistentes", "observaciones"]
        labels = {
            "actividad": "Actividad",
            "nombre": "Nombre",
            "email": "Correo electrónico",
            "telefono": "Teléfono",
            "asistentes": "Número de asistentes",
            "observaciones": "Observaciones",
        }
        widgets = {"observaciones": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Formulario dinámico, solo se pueden elegir actividades que admiten reservas
        self.fields["actividad"].queryset = (
            Actividad.objects.annotate(ocupadas=Coalesce(Sum("inscripciones__asistentes"), 0))
            .filter(cancelada=False, fecha__gte=timezone.localdate(), plazas__gt=F("ocupadas"))
            .order_by("fecha", "nombre")
        )

    def clean(self):
        datos = super().clean()
        actividad = datos.get("actividad")
        asistentes = datos.get("asistentes")

        if actividad:
            if not actividad.admite_reservas():
                self.add_error("actividad", "Esta actividad ya no admite reservas.")
            elif asistentes and asistentes > actividad.plazas_disponibles():
                self.add_error(
                    "asistentes",
                    f"Solo quedan {actividad.plazas_disponibles()} plazas disponibles.",
                )
        return datos


class CancelarActividadForm(forms.Form):
    """Formulario para cancelar una actividad sin borrarla. Es un Form: no guarda nada por sí mismo."""

    actividad = forms.ModelChoiceField(
        queryset=Actividad.objects.none(),
        empty_label="Selecciona una actividad",
        label="Actividad",
        error_messages={
            "required": "Debes seleccionar una actividad.",
            "invalid_choice": "La actividad seleccionada no existe o ya está cancelada.",
        },
    )
    motivo = forms.CharField(
        min_length=20,
        label="Motivo de cancelación de la reserva",
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Minimo 20 caracteres",
        error_messages={"required": "Debes indicar el motivo de cancelación"},
    )
    confirmacion = forms.BooleanField(
        label="Confirmar la cancelación",
        error_messages={"required": "Debe marcar esta casilla para poder confirmar la cancelación"}
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Formulario dinámico
        self.fields["actividad"].queryset = Actividad.objects.filter(cancelada=False).order_by("nombre")
    
    def clean_actividad(self):
        self.actividad = self.cleaned_data["actividad"]
        if self.actividad.inscripciones.exists():
            raise forms.ValidationError("No se puede cancelar una actividad con inscripciones activas")
        return self.actividad
        

    

