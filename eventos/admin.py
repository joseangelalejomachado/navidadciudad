from django.contrib import admin

from .models import Actividad, FichaActividad, Inscripcion, Lugar, Organizador

admin.site.register(Lugar)
admin.site.register(Organizador)
admin.site.register(Actividad)
admin.site.register(FichaActividad)
admin.site.register(Inscripcion)
