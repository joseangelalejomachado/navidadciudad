from django.urls import path

from . import views

urlpatterns = [
    path("", views.listaactividades, name="listaactividades"),
    path("inscribirse", views.inscribirse, name="inscribirse"),
    path("actividades/nueva", views.nuevaactividad, name="nuevaactividad"),
    path("actividades/detalle/<int:pk>", views.detalleactividad, name="detalleactividad"),
    path("actividades/editar/<int:pk>", views.editaractividad, name="editaractividad"),
    path("actividades/eliminar/<int:pk>", views.eliminaractividad, name="eliminaractividad"),
]
