from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ActividadForm
from .models import Actividad


def listaactividades(request):
    actividades = Actividad.objects.select_related("lugar")
    
    # Filtro por nombre, por GET
    nombre = request.GET.get("nombre", "")
    if nombre:
        actividades = actividades.filter(nombre__icontains=nombre)
        
    return render(request, "eventos/lista_eventos.html", {"actividades": actividades, "nombre": nombre})


def detalleactividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)
    formulario = ActividadForm(instance=actividad)
    return render(request, "eventos/evento_form.html", {"formulario": formulario, "actividad": actividad, "action": "detail"})


def nuevaactividad(request):
    if request.method == "POST":
        # request.FILES contiene el cartel subido: los ficheros no viajan en request.POST
        formulario = ActividadForm(request.POST, request.FILES)

        if formulario.is_valid():
            formulario.save()
            messages.success(request, "Actividad creada correctamente.")
            return redirect("listaactividades")
    else:
        formulario = ActividadForm()
        
    return render(request, "eventos/evento_form.html", {"formulario": formulario, "action": "new"})


def editaractividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)
    
    if request.method == "POST":
        formulario = ActividadForm(request.POST, request.FILES, instance=actividad)

        if formulario.is_valid():
            formulario.save()
            messages.success(request, "Actividad actualizada correctamente.")
            return redirect("listaactividades")
    else:
        formulario = ActividadForm(instance=actividad)

    return render(request, "eventos/evento_form.html", {"formulario": formulario, "actividad": actividad, "action": "edit"})


def eliminaractividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)
    
    if request.method == "POST":
        actividad.delete()
        messages.success(request, "Actividad eliminada correctamente.")
        return redirect("listaactividades")
    
    return render(request, "eventos/evento_confirmar.html", {"actividad": actividad})
