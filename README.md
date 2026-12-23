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

## Permisos

La lista, el detalle y la inscripción son públicos. Crear, editar y eliminar actividades requieren el permiso `add_actividad`, `change_actividad` o `delete_actividad` (`permission_required` en la vista). Sin el permiso, la respuesta es 403.

Se inicia sesión desde `/admin/` y los permisos se asignan al usuario también desde `/admin/`.

## Modelo

- `Lugar` 1:N `Actividad` (ForeignKey, `on_delete=PROTECT`).
- `Organizador` N:M `Actividad` (ManyToManyField).
- `Actividad` 1:0..1 `FichaActividad` (OneToOneField).
- `Actividad` 1:N `Inscripcion` (ForeignKey).

Las plazas disponibles no se guardan: se calculan restando a `plazas` los asistentes inscritos.

## Extras sobre lo pedido en el enunciado

Además de los requisitos de la práctica, se han añadido estas mejoras.

### Validaciones y reglas de negocio

- Las plazas de una actividad no pueden superar el aforo del lugar (`ActividadForm.clean`).
- Al editar, no se pueden ofertar menos plazas que las ya reservadas (`ActividadForm.clean`).
- Validadores reutilizables en `validators.py`: teléfono de 9 cifras, cartel de 5 MB como máximo, edad mínima de 120 como máximo y valores mayores que cero.
- Al editar, la fecha solo se exige futura si se ha cambiado, de modo que una actividad ya celebrada puede modificarse sin tocar su fecha.
- El formulario de actividad solo ofrece organizadores activos, pero conserva los que la actividad ya tenía.

### Interfaz y flujo

- La ficha se crea y se edita en la misma pantalla que la actividad, con dos formularios y `commit=False`.
- Buscador con filtros adicionales: nombre, fecha desde y hasta, precio mínimo y máximo, categoría y lugar (opciones cargadas dinámicamente).
- Cartel por defecto (`sin_cartel.svg`) para las actividades sin imagen.
- Página de inscripción independiente y botones de inscripción en la lista.

### Modelo y organización

- `ordering` y `verbose_name` en los modelos, para que el administrador y las listas salgan ordenados y en español.
- Plazas disponibles calculadas con los métodos `plazas_ocupadas()` y `plazas_disponibles()`, sin guardarlas en la base de datos.

### Calidad y entrega

- `carga_datos.py`: datos de ejemplo (lugares, organizadores y actividades).
- Historial de Git en commits pequeños, uno por mejora.

## Fuera de alcance

No hay control de concurrencia: dos inscripciones simultáneas podrían superar las plazas. Una aplicación real necesitaría controlar la concurrencia con transacciones y mecanismos de base de datos.
