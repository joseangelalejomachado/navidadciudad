from django import forms

from .models import Actividad, FichaActividad, Lugar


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
        # Formulario dinámico: solo se ofrecen los lugares que tienen alguna actividad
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
        fields = "__all__"
        labels = {
            "nombre": "Nombre de la actividad",
            "precio": "Precio (€)",
            "plazas": "Plazas ofertadas",
        }
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "organizadores": forms.CheckboxSelectMultiple,
        }
        
    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        
        if precio is not None and precio < 0:
            raise forms.ValidationError("El precio no puede ser negativo.")
        
        return precio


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
