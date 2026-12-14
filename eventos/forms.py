from django import forms

from .models import Actividad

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
