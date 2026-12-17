import datetime
import io

from django.test import TestCase
from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from .forms import ActividadForm, FiltroActividadForm, InscripcionForm
from .models import Actividad, FichaActividad, Inscripcion, Lugar, Organizador


# Create your tests here.

def manana():
    return timezone.localdate() + datetime.timedelta(days=1)

def crear_lugar(nombre="Plaza Mayor", aforo=100):
    return Lugar.objects.create(nombre=nombre, direccion="Calle Real 1", aforo=aforo)

def crear_actividad(nombre="Concierto de villancicos", lugar=None, plazas=10, **extra):
    datos = dict(
        nombre=nombre,
        fecha=manana(),
        precio=5,
        categoria="concierto",
        lugar=lugar or crear_lugar(nombre=f"Lugar de {nombre}"),
        plazas=plazas,
    )
    datos.update(extra)
    return Actividad.objects.create(**datos)

def datos_actividad(lugar, **extra):
    datos = {
        "nombre": "Taller de adornos",
        "fecha": manana().isoformat(),
        "precio": "3.50",
        "categoria": "taller",
        "lugar": lugar.pk,
        "plazas": 20,
        "ficha-descripcion": "Taller para toda la familia",
        "ficha-edad_minima": 6,
        "ficha-requiere_inscripcion": "on",
    }
    datos.update(extra)
    return datos

class ModelosTests(TestCase):
    def test_plazas_disponibles_se_calculan(self):
        actividad = crear_actividad(plazas=10)
        Inscripcion.objects.create(actividad=actividad, nombre="Ana", email="a@a.es", telefono="600111222", asistentes=3)
        Inscripcion.objects.create(actividad=actividad, nombre="Luis", email="l@l.es", telefono="600111333", asistentes=2)
        self.assertEqual(actividad.plazas_ocupadas(), 5)
        self.assertEqual(actividad.plazas_disponibles(), 5)
        
    def test_admite_reservas(self):
        self.assertTrue(crear_actividad("Abierta").admite_reservas())
        self.assertFalse(crear_actividad("Cancelada", cancelada=True).admite_reservas())
        self.assertFalse(crear_actividad("Pasada", fecha=timezone.localdate() - datetime.timedelta(days=1)).admite_reservas())
        llena = crear_actividad("Llena", plazas=1)
        Inscripcion.objects.create(actividad=llena, nombre="Ana", email="a@a.es", telefono="600111222", asistentes=1)
        self.assertFalse(llena.admite_reservas())
        
    def test_lugar_protegido_al_borrar(self):
        from django.db.models import ProtectedError
        
        actividad = crear_actividad()
        with self.assertRaises(ProtectedError):
            actividad.lugar.delete()
            
    def test_borrar_actividad_borra_ficha_e_inscripciones(self):
        actividad = crear_actividad()
        FichaActividad.objects.create(actividad=actividad, descripcion="x")
        Inscripcion.objects.create(actividad=actividad, nombre="Ana", email="a@a.es", telefono="600111222")
        actividad.delete()
        self.assertEqual(FichaActividad.objects.count(), 0)
        self.assertEqual(Inscripcion.objects.count(), 0)

class ValidacionesTests(TestCase):
    def setUp(self):
        self.lugar = crear_lugar(aforo=50)

    def form(self, **extra):
        datos = {
            "nombre": "Mercadillo",
            "fecha": manana().isoformat(),
            "precio": "0",
            "categoria": "mercadillo",
            "lugar": self.lugar.pk,
            "plazas": 10,
        }
        datos.update(extra)
        return ActividadForm(datos)
    
    def test_formulario_valido(self):
        self.assertTrue(self.form().is_valid())
        
    def test_precio_negativo(self):
        self.assertIn("precio", self.form(precio="-1").errors)
        
    def test_plazas_cero(self):
        self.assertIn("plazas", self.form(plazas=0).errors)
        
    def test_fecha_pasada(self):
        ayer = (timezone.localdate() - datetime.timedelta(days=1)).isoformat()
        self.assertIn("fecha", self.form(fecha=ayer).errors)
        
    def test_plazas_mayores_que_aforo(self):
        self.assertIn("plazas", self.form(plazas=51).errors)
        
    def test_nombre_duplicado(self):
        crear_actividad("Mercadillo", lugar=self.lugar)
        self.assertIn("nombre", self.form().errors)
        
    def test_imagen_demasiado_grande(self):
        grande = SimpleUploadedFile("c.jpg", b"0" * (5 * 1024 * 1024 + 1), content_type="image/jpeg")
        f = ActividadForm(
            {"nombre": "X", "fecha": manana().isoformat(), "precio": "1", "categoria": "taller", "lugar": self.lugar.pk, "plazas": 5},
            {"imagen": grande},
        )
        self.assertIn("imagen", f.errors)
    
    def test_organizadores_inactivos_no_se_ofrecen(self):
        Organizador.objects.create(nombre="Activo", email="a@a.es", activo=True)
        Organizador.objects.create(nombre="Inactivo", email="i@i.es", activo=False)
        nombres = [o.nombre for o in ActividadForm().fields["organizadores"].queryset]
        self.assertEqual(nombres, ["Activo"])
        
    def test_no_bajar_plazas_por_debajo_de_las_reservadas(self):
        actividad = crear_actividad(lugar=self.lugar, plazas=10)
        Inscripcion.objects.create(actividad=actividad, nombre="Ana", email="a@a.es", telefono="600111222", asistentes=6)
        f = ActividadForm(
            {"nombre": actividad.nombre, "fecha": actividad.fecha.isoformat(), "precio": "5", "categoria": "concierto", "lugar": self.lugar.pk, "plazas": 4},
            instance=actividad,
        )
        self.assertIn("plazas", f.errors)
        
    def test_filtro_rangos_incoherentes(self):
        f = FiltroActividadForm({"fecha_desde": "2026-12-20", "fecha_hasta": "2026-12-10", "precio_min": "10", "precio_max": "5"})
        self.assertFalse(f.is_valid())
        self.assertIn("fecha_hasta", f.errors)
        self.assertIn("precio_max", f.errors)

class InscripcionTests(TestCase):
    def datos(self, actividad, **extra):
        d = {"actividad": actividad.pk, "nombre": "Ana", "email": "ana@correo.es", "telefono": "600111222", "asistentes": 2}
        d.update(extra)
        return d
    
    def test_inscripcion_valida(self):
        actividad = crear_actividad(plazas=5)
        self.assertTrue(InscripcionForm(self.datos(actividad)).is_valid())
        
    def test_asistentes_superan_plazas_libres(self):
        actividad = crear_actividad(plazas=3)
        f = InscripcionForm(self.datos(actividad, asistentes=4))
        self.assertIn("asistentes", f.errors)
        
    def test_telefono_invalido(self):
        actividad = crear_actividad()
        self.assertIn("telefono", InscripcionForm(self.datos(actividad, telefono="12ab")).errors)
        
    def test_no_se_ofrecen_actividades_canceladas_ni_pasadas(self):
        crear_actividad("Cancelada", cancelada=True)
        crear_actividad("Pasada", fecha=timezone.localdate() - datetime.timedelta(days=2))
        abierta = crear_actividad("Abierta")
        self.assertEqual(list(InscripcionForm().fields["actividad"].queryset), [abierta])
        
    def test_vista_inscribirse_redirige_al_detalle(self):
        actividad = crear_actividad(plazas=5)
        r = self.client.post(reverse("inscribirse"), self.datos(actividad))
        self.assertRedirects(r, reverse("detalleactividad", args=[actividad.pk]))
        self.assertEqual(actividad.plazas_disponibles(), 3)

class PermisosTests(TestCase):
    def setUp(self):
        self.lugar = crear_lugar()
        self.actividad = crear_actividad(lugar=self.lugar)
        self.sin_permisos = User.objects.create_user("lector", password="clave-de-prueba-1")
        self.gestor = User.objects.create_user("gestor", password="clave-de-prueba-2")
        self.gestor.user_permissions.add(*Permission.objects.filter(codename__in=["add_actividad", "change_actividad", "delete_actividad"]))
        
    def urls(self):
        return [
            reverse("nuevaactividad"),
            reverse("editaractividad", args=[self.actividad.pk]),
            reverse("eliminaractividad", args=[self.actividad.pk]),
        ]
        
    def test_anonimo_va_al_login(self):
        for url in self.urls():
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("login"), r["Location"])
            
    def test_usuario_sin_permiso_recibe_403(self):
        self.client.force_login(self.sin_permisos)
        for url in self.urls():
            self.assertEqual(self.client.get(url).status_code, 403)
            
    def test_usuario_con_permiso_accede(self):
        self.client.force_login(self.gestor)
        for url in self.urls():
            self.assertEqual(self.client.get(url).status_code, 200)
            
    def test_lista_detalle_e_inscripcion_son_publicos(self):
        for url in (reverse("listaactividades"), reverse("detalleactividad", args=[self.actividad.pk]), reverse("inscribirse")):
            self.assertEqual(self.client.get(url).status_code, 200)
            
    def test_los_botones_dependen_de_los_permisos(self):
        r = self.client.get(reverse("listaactividades"))
        self.assertNotContains(r, "Nueva actividad")
        self.client.force_login(self.gestor)
        r = self.client.get(reverse("listaactividades"))
        self.assertContains(r, "Nueva actividad")
        
    def test_login_y_logout(self):
        r = self.client.post(reverse("login"), {"username": "gestor", "password": "clave-de-prueba-2"})
        self.assertRedirects(r, reverse("listaactividades"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("nuevaactividad")).status_code, 302)
        
    def test_login_no_redirige_a_webs_externas(self):
        r = self.client.post(reverse("login"), {"username": "gestor", "password": "clave-de-prueba-2", "next": "https://malo.example/"})
        self.assertRedirects(r, reverse("listaactividades"))
        
    def test_eliminar_no_borra_con_get(self):
        self.client.force_login(self.gestor)
        self.client.get(reverse("eliminaractividad", args=[self.actividad.pk]))
        self.assertTrue(Actividad.objects.filter(pk=self.actividad.pk).exists())


class CrudTests(TestCase):
    def setUp(self):
        self.lugar = crear_lugar()
        self.gestor = User.objects.create_user("gestor", password="clave-de-prueba-2")
        self.gestor.user_permissions.add(*Permission.objects.filter(codename__in=["add_actividad", "change_actividad", "delete_actividad"]))
        self.client.force_login(self.gestor)
        
    def test_crear_actividad_con_ficha_y_prg(self):
        r = self.client.post(reverse("nuevaactividad"), datos_actividad(self.lugar))
        self.assertRedirects(r, reverse("listaactividades"))
        actividad = Actividad.objects.get(nombre="Taller de adornos")
        self.assertEqual(actividad.ficha.edad_minima, 6)
        
    def test_error_conserva_los_datos_y_no_guarda(self):
        r = self.client.post(reverse("nuevaactividad"), datos_actividad(self.lugar, precio="-3"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Taller de adornos")
        self.assertEqual(Actividad.objects.count(), 0)
        
    def test_si_la_ficha_falla_no_se_crea_la_actividad(self):
        r = self.client.post(reverse("nuevaactividad"), datos_actividad(self.lugar, **{"ficha-descripcion": ""}))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Actividad.objects.count(), 0)
        
    def test_crear_con_imagen(self):
        from PIL import Image
        import tempfile
        from django.test import override_settings
        
        buf = io.BytesIO()
        Image.new("RGB", (4, 4), "red").save(buf, "PNG")
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            datos = datos_actividad(self.lugar)
            datos["imagen"] = SimpleUploadedFile("cartel.png", buf.getvalue(), content_type="image/png")
            r = self.client.post(reverse("nuevaactividad"), datos)
            self.assertRedirects(r, reverse("listaactividades"))
            self.assertTrue(Actividad.objects.get(nombre="Taller de adornos").imagen.name.startswith("actividades/"))
    
    def test_editar_no_duplica(self):
        self.client.post(reverse("nuevaactividad"), datos_actividad(self.lugar))
        actividad = Actividad.objects.get()
        r = self.client.post(reverse("editaractividad", args=[actividad.pk]), datos_actividad(self.lugar, nombre="Taller nuevo", **{"ficha-edad_minima": 8}))
        self.assertRedirects(r, reverse("listaactividades"))
        self.assertEqual(Actividad.objects.count(), 1)
        self.assertEqual(FichaActividad.objects.count(), 1)
        actividad.refresh_from_db()
        self.assertEqual(actividad.nombre, "Taller nuevo")
        self.assertEqual(actividad.ficha.edad_minima, 8)
        
    def test_editar_actividad_ya_pasada_sin_tocar_la_fecha(self):
        actividad = crear_actividad(lugar=self.lugar, fecha=timezone.localdate() - datetime.timedelta(days=3))
        FichaActividad.objects.create(actividad=actividad, descripcion="x")
        datos = datos_actividad(self.lugar, nombre=actividad.nombre, fecha=actividad.fecha.isoformat())
        r = self.client.post(reverse("editaractividad", args=[actividad.pk]), datos)
        self.assertRedirects(r, reverse("listaactividades"))
        
    def test_eliminar_por_post(self):
        actividad = crear_actividad(lugar=self.lugar)
        r = self.client.post(reverse("eliminaractividad", args=[actividad.pk]))
        self.assertRedirects(r, reverse("listaactividades"))
        self.assertFalse(Actividad.objects.exists())
        
    def test_post_sin_csrf_es_rechazado(self):
        from django.test import Client
        
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.gestor)
        self.assertEqual(c.post(reverse("nuevaactividad"), datos_actividad(self.lugar)).status_code, 403)

    def test_detalle_404(self):
        self.assertEqual(self.client.get(reverse("detalleactividad", args=[9999])).status_code, 404)

class FiltroTests(TestCase):
    def setUp(self):
        self.a = crear_actividad("Concierto navideño", precio=10, categoria="concierto")
        self.b = crear_actividad("Taller infantil", precio=0, categoria="taller")
        
    def nombres(self, **params):
        r = self.client.get(reverse("listaactividades"), params)
        return sorted(a.nombre for a in r.context["actividades"])
    
    def test_sin_filtros_lista_todo(self):
        self.assertEqual(len(self.nombres()), 2)
        
    def test_por_nombre_categoria_y_precio(self):
        self.assertEqual(self.nombres(nombre="navide"), ["Concierto navideño"])
        self.assertEqual(self.nombres(categoria="taller"), ["Taller infantil"])
        self.assertEqual(self.nombres(precio_max="0"), ["Taller infantil"])
        self.assertEqual(self.nombres(precio_min="5"), ["Concierto navideño"])
        
    def test_solo_lugares_con_actividades(self):
        crear_lugar("Lugar vacío")
        nombres = [l.nombre for l in FiltroActividadForm().fields["lugar"].queryset]
        self.assertNotIn("Lugar vacío", nombres)
