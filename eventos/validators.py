import re

from django.core.exceptions import ValidationError
from django.utils import timezone

TAMANO_MAXIMO_ARCHIVO = 5 * 1024 * 1024  # 5 MB


def validar_precio_positivo(valor):
    if valor is not None and valor < 0:
        raise ValidationError("El precio no puede ser negativo.")


def validar_fecha_no_pasada(valor):
    if valor is not None and valor < timezone.localdate():
        raise ValidationError("La fecha no puede ser anterior a hoy.")


def validar_mayor_que_cero(valor):
    if valor is not None and valor < 1:
        raise ValidationError("El valor debe ser al menos 1.")


def validar_telefono(valor):
    # Nueve cifras seguidas, sin espacios ni prefijo
    if not re.fullmatch(r"[0-9]{9}", valor or ""):
        raise ValidationError("Introduce un teléfono de 9 cifras.")


def validar_tamano_archivo(archivo):
    if archivo.size > TAMANO_MAXIMO_ARCHIVO:
        raise ValidationError("El archivo no puede superar los 5 MB.")
