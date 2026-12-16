from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ActividadForm, FiltroActividadForm
from .models import Actividad


def listaactividades(request):
    actividades = Actividad.objects.select_related("lugar")
    
    # El filtro viaja por GET. Sin parámetros, el formulario queda sin vincular
    filtro = FiltroActividadForm(request.GET or None)
    
    if filtro.is_valid():
        datos = filtro.cleaned_data
        
        if datos["nombre"]:
            actividades = actividades.filter(nombre__icontains=datos["nombre"])
        if datos["categoria"]:
            actividades = actividades.filter(categoria=datos["categoria"])
        if datos["lugar"]:
            actividades = actividades.filter(lugar=datos["lugar"])
        if datos["fecha_desde"]:
            actividades = actividades.filter(fecha__gte=datos["fecha_desde"])
        if datos["fecha_hasta"]:
            actividades = actividades.filter(fecha__lte=datos["fecha_hasta"])
        # El precio puede valer 0, por eso se compara con None y no con if
        if datos["precio_min"] is not None:
            actividades = actividades.filter(precio__gte=datos["precio_min"])
        if datos["precio_max"] is not None:
            actividades = actividades.filter(precio__lte=datos["precio_max"])

    return render(request, "eventos/lista_eventos.html", {"actividades": actividades, "filtro": filtro})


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
