"""Carga de datos de ejemplo para probar la aplicación.

Uso:  python manage.py shell < carga_datos.py

No crea usuarios ni contraseñas: el superusuario se crea con
`python manage.py createsuperuser` y los permisos se asignan desde /admin.
"""
import datetime

from django.utils import timezone

from eventos.models import Actividad, FichaActividad, Lugar, Organizador

hoy = timezone.localdate()

plaza, _ = Lugar.objects.get_or_create(nombre="Plaza Mayor", defaults={"direccion": "Plaza Mayor s/n", "aforo": 300})
teatro, _ = Lugar.objects.get_or_create(nombre="Teatro Municipal", defaults={"direccion": "Calle Real 12", "aforo": 120})
centro, _ = Lugar.objects.get_or_create(nombre="Centro Cívico", defaults={"direccion": "Avenida de la Paz 4", "aforo": 60})

ayto, _ = Organizador.objects.get_or_create(nombre="Ayuntamiento", defaults={"email": "cultura@ayuntamiento.example"})
asoc, _ = Organizador.objects.get_or_create(nombre="Asociación Vecinal", defaults={"email": "vecinos@asociacion.example"})
Organizador.objects.get_or_create(nombre="Coro antiguo", defaults={"email": "coro@antiguo.example", "activo": False})

datos = [
    ("Concierto de villancicos", 5, "concierto", plaza, 200, 0, [ayto], "Villancicos tradicionales.", 0),
    ("Obra de teatro infantil", 7, "infantil", teatro, 100, 3.5, [ayto, asoc], "Cuento de Navidad para niños.", 4),
    ("Taller de adornos navideños", 9, "taller", centro, 30, 2, [asoc], "Manualidades con material reciclado.", 6),
    ("Mercadillo navideño", 12, "mercadillo", plaza, 250, 0, [asoc], "Puestos de artesanía y dulces.", 0),
]
for nombre, dias, cat, lugar, plazas, precio, orgs, desc, edad in datos:
    act, creada = Actividad.objects.get_or_create(
        nombre=nombre,
        defaults={"fecha": hoy + datetime.timedelta(days=dias), "precio": precio, "categoria": cat, "lugar": lugar, "plazas": plazas},
    )
    if creada:
        act.organizadores.set(orgs)
        FichaActividad.objects.create(actividad=act, descripcion=desc, edad_minima=edad)

print("Datos de ejemplo cargados:", Actividad.objects.count(), "actividades")
