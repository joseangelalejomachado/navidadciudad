from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Lugar(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    direccion = models.CharField(max_length=150)
    aforo = models.PositiveIntegerField()

    class Meta:
        verbose_name_plural = "lugares"
        ordering = ["nombre"]
        
    def __str__(self):
        return self.nombre


class Organizador(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    email = models.EmailField()
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name_plural = "organizadores"
        ordering = ["nombre"]
        
    def __str__(self):
        return self.nombre


class Actividad(models.Model):
    CATEGORIAS = [
        ("concierto", "Concierto"),
        ("teatro", "Teatro"),
        ("taller", "Taller"),
        ("mercadillo", "Mercadillo"),
        ("infantil", "Infantil"),
    ]
    
    nombre = models.CharField(max_length=100, unique=True)
    fecha = models.DateField()
    precio = models.DecimalField(max_digits=6, decimal_places=2)
    cancelada = models.BooleanField(default=False)
    lugar = models.ForeignKey(Lugar, on_delete=models.PROTECT, related_name="actividades")
    categoria = models.CharField(max_length=20, choices=CATEGORIAS)
    plazas = models.PositiveIntegerField()
    # El cartel es opcional. ImageField necesita Pillow
    imagen = models.ImageField(upload_to="actividades/", blank=True)
    organizadores = models.ManyToManyField(Organizador, related_name="actividades", blank=True)
    
    class Meta:
        verbose_name_plural = "actividades"
        ordering = ["fecha", "nombre"]
        
    def __str__(self):
        return self.nombre
    
    def plazas_ocupadas(self):
        """Suma de los asistentes de todas las inscripciones de la actividad."""
        total = self.inscripciones.aggregate(total=Sum("asistentes"))["total"]
        return total or 0
    
    def plazas_disponibles(self):
        """Atributo calculado: plazas totales menos plazas ocupadas."""
        return self.plazas - self.plazas_ocupadas()
    
    def admite_reservas(self):
        """Una actividad admite reservas si no está cancelada, no ha pasado y quedan plazas."""
        return (
            not self.cancelada
            and self.fecha >= timezone.localdate()
            and self.plazas_disponibles() > 0
        )


class FichaActividad(models.Model):
    # Relación 1:0..1: una actividad puede tener una única ficha
    actividad = models.OneToOneField(Actividad, on_delete=models.CASCADE, related_name="ficha")
    descripcion = models.TextField()
    edad_minima = models.PositiveSmallIntegerField(default=0)
    requiere_inscripcion = models.BooleanField(default=True)

    class Meta:
        verbose_name = "ficha de actividad"
        verbose_name_plural = "fichas de actividad"

    def __str__(self):
        return f"Ficha de {self.actividad}"


class Inscripcion(models.Model):
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name="inscripciones")
    nombre = models.CharField(max_length=100)
    email = models.EmailField()
    telefono = models.CharField(max_length=15)
    asistentes = models.PositiveIntegerField(default=1)
    observaciones = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "inscripción"
        verbose_name_plural = "inscripciones"
        
    def __str__(self):
        return f"{self.nombre} ({self.asistentes}) en {self.actividad}"
