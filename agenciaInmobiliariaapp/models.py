from django.db import models

class Arriendo(models.Model):
    tipo_inmueble = models.CharField(max_length=50, choices=[('Casa', 'Casa'), ('Departamento', 'Departamento')])
    direccion = models.CharField(max_length=20)
    numero_depto = models.CharField(max_length=50, blank=True, null=True)
    descripcion = models.CharField(max_length=300)
    precio = models.IntegerField(default=0)
    gastos_comunes = models.IntegerField(default=0)
    banos = models.IntegerField(default=1)
    cuartos = models.IntegerField(default=1)
    disponible = models.BooleanField(default=True)
    correo_contacto = models.EmailField(max_length=20)
    
    # Campo para la imagen de la propiedad
    imagen = models.ImageField(upload_to='arriendos/', blank=True, null=True)

    def __str__(self):
        return f"{self.tipo_inmueble} - {self.direccion} ({self.numero_depto or 'Principal'})"