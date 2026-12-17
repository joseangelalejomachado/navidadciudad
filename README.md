# Navidad en la ciudad

Proyecto de la unidad UT5 (formularios y validaciones) de Desarrollo Web en Entorno Servidor.
Django, aplicación `eventos`, vistas de función.

## Puesta en marcha

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

- Web: <http://127.0.0.1:8000/>
- Administración: <http://127.0.0.1:8000/admin/>
- Datos de ejemplo (opcional): `python manage.py shell < carga_datos.py`
- Pruebas: `python manage.py test`

## Permisos

La lista, el detalle y la inscripción son públicos. Crear, editar y eliminar actividades requieren iniciar sesión y tener el permiso `add_actividad`, `change_actividad` o `delete_actividad`.

Los permisos se asignan al usuario desde `/admin/`.

## Modelo

- `Lugar` 1:N `Actividad` (ForeignKey, `on_delete=PROTECT`).
- `Organizador` N:M `Actividad` (ManyToManyField).
- `Actividad` 1:0..1 `FichaActividad` (OneToOneField).
- `Actividad` 1:N `Inscripcion` (ForeignKey).

Las plazas disponibles no se guardan: se calculan restando a `plazas` los asistentes inscritos.

## Fuera de alcance

No hay control de concurrencia: dos inscripciones simultáneas podrían superar las plazas.
