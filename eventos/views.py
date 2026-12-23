from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    ActividadForm,
    CancelarActividadForm,
    FichaActividadForm,
    FiltroActividadForm,
    InscripcionForm,
)
from .models import Actividad, FichaActividad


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


# Sin sesión -> login. Con sesión pero sin permiso -> 403
@login_required
@permission_required("eventos.add_actividad", raise_exception=True)
def nuevaactividad(request):
    if request.method == "POST":
        # request.FILES contiene el cartel subido: los ficheros no viajan en request.POST
        formulario = ActividadForm(request.POST, request.FILES)
        # Dos formularios en una página: el prefijo evita que se mezclen sus campos
        ficha_form = FichaActividadForm(request.POST, prefix="ficha")

        if formulario.is_valid() and ficha_form.is_valid():
            # atomic: o se guardan la actividad y su ficha, o no se guarda nada
            with transaction.atomic():
                actividad = formulario.save()
                ficha = ficha_form.save(commit=False)
                ficha.actividad = actividad
                ficha.save()
            messages.success(request, f"La actividad «{actividad.nombre}» se ha creado correctamente.")
            # Post/Redirect/Get: evita reenviar el formulario al recargar la página
            return redirect("listaactividades")
    else:
        formulario = ActividadForm()
        ficha_form = FichaActividadForm(prefix="ficha")

    return render(
        request,
        "eventos/evento_form.html",
        {"formulario": formulario, "ficha_form": ficha_form, "action": "new"},
    )


def detalleactividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)
    ficha = FichaActividad.objects.filter(actividad=actividad).first()
    formulario = ActividadForm(instance=actividad)
    ficha_form = FichaActividadForm(instance=ficha, prefix="ficha")
    return render(
        request,
        "eventos/evento_form.html",
        {
            "formulario": formulario,
            "ficha_form": ficha_form,
            "actividad": actividad,
            "action": "detail",
        },
    )


# Sin sesión -> login. Con sesión pero sin permiso -> 403
@login_required
@permission_required("eventos.change_actividad", raise_exception=True)
def editaractividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)
    ficha = FichaActividad.objects.filter(actividad=actividad).first()
    
    if request.method == "POST":
        # instance=...: así se actualiza la actividad existente y no se crea otra (sin duplicar)
        formulario = ActividadForm(request.POST, request.FILES, instance=actividad)
        ficha_form = FichaActividadForm(request.POST, instance=ficha, prefix="ficha")
        
        if formulario.is_valid() and ficha_form.is_valid():
            with transaction.atomic():
                actividad = formulario.save()
                ficha = ficha_form.save(commit=False)
                ficha.actividad = actividad
                ficha.save()
            messages.success(request, f"La actividad «{actividad.nombre}» se ha modificado correctamente.")
            return redirect("listaactividades")
    else:
        formulario = ActividadForm(instance=actividad)
        ficha_form = FichaActividadForm(instance=ficha, prefix="ficha")

    return render(
        request,
        "eventos/evento_form.html",
        {
            "formulario": formulario,
            "ficha_form": ficha_form,
            "actividad": actividad,
            "action": "edit",
        },
    )


# Sin sesión -> login. Con sesión pero sin permiso -> 403
@login_required
@permission_required("eventos.delete_actividad", raise_exception=True)
def eliminaractividad(request, pk):
    actividad = get_object_or_404(Actividad, pk=pk)

    # El borrado solo se hace por POST: un GET nunca debe modificar datos
    if request.method == "POST":
        nombre = actividad.nombre
        actividad.delete()
        messages.success(request, f"La actividad «{nombre}» se ha eliminado.")
        return redirect("listaactividades")
    
    return render(request, "eventos/evento_confirmar.html", {"actividad": actividad})


# Sin sesión -> login. Con sesión pero sin permiso -> 403
@login_required
@permission_required("eventos.change_actividad", raise_exception=True)
def cancelaractividad(request):
    if request.method == "POST":
        formulario = CancelarActividadForm(request.POST)

        if formulario.is_valid():
            # Si hay errores no se toca la base de datos: solo se llega aquí con todo válido
            actividad = formulario.cleaned_data["actividad"]
            actividad.cancelada = True
            actividad.motivo_cancelacion = formulario.cleaned_data["motivo"]
            actividad.save(update_fields=["cancelada", "motivo_cancelacion"])
            messages.success(request, f"La actividad «{actividad.nombre}» se ha cancelado correctamente.")
            return redirect("listaactividades")
    else:
        formulario = CancelarActividadForm()

    return render(request, "eventos/cancelar_form.html", {"formulario": formulario})


def inscribirse(request):
    if request.method == "POST":
        formulario = InscripcionForm(request.POST)
        
        if formulario.is_valid():
            inscripcion = formulario.save()
            messages.success(request, "Tu inscripción se ha registrado correctamente.")
            return redirect("detalleactividad", pk=inscripcion.actividad.pk)
    else:
        # ?actividad=<pk> deja la actividad preseleccionada desde el detalle o la lista
        formulario = InscripcionForm(initial={"actividad": request.GET.get("actividad")})
        
    return render(request, "eventos/inscripcion_form.html", {"formulario": formulario})


def login_vista(request):
    if request.method == "POST":
        formulario = AuthenticationForm(request, data=request.POST)
        if formulario.is_valid():
            login(request, formulario.get_user())
            destino = request.POST.get("next", "")
            # Solo se redirige a URLs propias: evita el "open redirect"
            if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
                return redirect(destino)
            return redirect("listaactividades")
    else:
        formulario = AuthenticationForm(request)
        
    return render(
        request,
        "eventos/login.html",
        {"formulario": formulario, "next": request.GET.get("next", "")},
    )


@require_POST
def logout_vista(request):
    logout(request)
    return redirect("listaactividades")
