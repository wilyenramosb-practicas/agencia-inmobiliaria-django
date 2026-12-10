from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from .models import SesionUsuario


class SesionActivaJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None

        user, validated_token = result

        tiene_sesion_activa = SesionUsuario.objects.filter(
            usuario=user,
            activa=True,
            expira_en__gt=timezone.now(),
        ).exists()

        if not tiene_sesion_activa:
            raise AuthenticationFailed("La sesión ha sido cerrada o revocada.")

        return (user, validated_token)


class SesionActivaJWTAuthenticationExtension(OpenApiAuthenticationExtension):
    target_class = "agenciaInmobiliariaapp.authentication.SesionActivaJWTAuthentication"
    name = "BearerAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Ingresar el Access Token JWT",
        }