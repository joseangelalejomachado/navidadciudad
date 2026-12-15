from django.contrib import admin

from .models import Actividad, FichaActividad, Lugar, Organizador

admin.site.register(Lugar)
admin.site.register(Organizador)
admin.site.register(Actividad)
admin.site.register(FichaActividad)
