from django.urls import path

from . import views

urlpatterns = [
    path("", views.listaactividades, name="listaactividades"),
    path("actividades/nueva", views.nuevaactividad, name="nuevaactividad"),
    path("actividades/cancelar", views.cancelaractividad, name="cancelaractividad"),
    path("inscribirse", views.inscribirse, name="inscribirse"),
    path("actividades/<int:pk>", views.detalleactividad, name="detalleactividad"),
    path("actividades/<int:pk>/editar", views.editaractividad, name="editaractividad"),
    path("actividades/<int:pk>/eliminar", views.eliminaractividad, name="eliminaractividad"),
]
