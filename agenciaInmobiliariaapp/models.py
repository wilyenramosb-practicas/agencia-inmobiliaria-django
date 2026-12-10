import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone

class SesionUsuario(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sesiones'
    )
    token_sesion = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    refresh_jti = models.CharField(max_length=255, unique=True)
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField()

    def esta_vigente(self):
        return self.activa and timezone.now() < self.expira_en

    def __str__(self):
        estado = "Activa" if self.esta_vigente() else "Inactiva/Expirada"
        return f"{self.usuario.username} - {self.token_sesion ({estado})}"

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