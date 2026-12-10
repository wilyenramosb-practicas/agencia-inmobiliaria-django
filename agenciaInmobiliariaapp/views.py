from datetime import timedelta
from functools import wraps
from django.contrib.auth import authenticate
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, OpenApiExample

from .models import Arriendo, SesionUsuario
from .forms import FormCrear, FormEditar

SESSION_COOKIE_NAME = "sesion_inmobiliaria"
SESSION_MAX_AGE = 60 * 60 * 24 * 7  # 7 días en segundos


def sesion_requerida(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        token_sesion = request.COOKIES.get(SESSION_COOKIE_NAME)
        if not token_sesion:
            return redirect("login_html")

        sesion = SesionUsuario.objects.filter(token_sesion=token_sesion).first()
        if not sesion or not sesion.esta_vigente():
            response = redirect("login_html")
            response.delete_cookie(SESSION_COOKIE_NAME)
            return response

        request.sesion_activa = sesion
        request.usuario_sesion = sesion.usuario
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@sesion_requerida
def crear_arriendo(request):
    if request.method == "POST":
        form = FormCrear(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("listar_arriendo")
    else:
        form = FormCrear()
    return render(request, "crear_arriendo.html", {"form": form})


@sesion_requerida
def editar_arriendo(request, id):
    arriendo = get_object_or_404(Arriendo, id=id)
    if request.method == "POST":
        form = FormEditar(request.POST, request.FILES, instance=arriendo)
        if form.is_valid():
            form.save()
            return redirect("listar_arriendo")
    else:
        form = FormEditar(instance=arriendo)
    return render(request, "editar_arriendo.html", {"form": form, "arriendo": arriendo})


@sesion_requerida
def listar_arriendos(request):
    todos_los_arriendos = Arriendo.objects.all()
    return render(request, "listar_arriendo.html", {"arriendos": todos_los_arriendos})


@sesion_requerida
def eliminar_arriendo(request, id):
    arriendo = get_object_or_404(Arriendo, pk=id)
    if request.method == "POST":
        arriendo.delete()
        return redirect("listar_arriendo")
    return render(request, "eliminar_arriendo.html", {"arriendo": arriendo})


class LoginApiView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Autenticacion"],
        summary="Iniciar sesion y obtener tokens JWT",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "usuario": {"type": "string"},
                    "clave": {"type": "string"},
                },
                "required": ["usuario", "clave"],
            }
        },
        examples=[
            OpenApiExample(
                "Credenciales de ejemplo",
                value={"usuario": "admin", "clave": "tu_password"},
                request_only=True,
            )
        ],
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            401: OpenApiTypes.OBJECT,
        },
    )
    def post(self, request):
        usuario = request.data.get("usuario")
        clave = request.data.get("clave")

        if not usuario or not clave:
            return Response(
                {"detail": "Debe ingresar usuario y contraseña"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request, username=usuario, password=clave)
        if user is None:
            return Response(
                {"detail": "Usuario o contraseña incorrectos"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        expira_en = timezone.now() + timedelta(days=7)

        sesion = SesionUsuario.objects.create(
            usuario=user,
            refresh_jti=str(refresh["jti"]),
            activa=True,
            expira_en=expira_en,
        )

        response = Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "token_sesion": str(sesion.token_sesion),
                "usuario": user.username,
            },
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=str(sesion.token_sesion),
            max_age=SESSION_MAX_AGE,
            httponly=True,
            samesite="Lax",
            secure=False,
        )
        return response


class RefreshJWTView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Autenticacion"],
        summary="Renovar Access Token",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "refresh": {"type": "string"},
                },
                "required": ["refresh"],
            }
        },
        examples=[
            OpenApiExample(
                "Refresh token",
                value={"refresh": "PEGAR_REFRESH_TOKEN"},
                request_only=True,
            )
        ],
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            401: OpenApiTypes.OBJECT,
        },
    )
    def post(self, request):
        refresh_token_str = request.data.get("refresh")
        if not refresh_token_str:
            return Response(
                {"detail": "El campo refresh es obligatorio."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token_str)
            jti = str(refresh["jti"])
        except TokenError:
            return Response(
                {"detail": "Refresh token inválido o expirado."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        sesion = SesionUsuario.objects.filter(refresh_jti=jti).first()
        if not sesion or not sesion.esta_vigente():
            return Response(
                {"detail": "La sesión ha sido cerrada o no es válida."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {"access": str(refresh.access_token)},
            status=status.HTTP_200_OK,
        )


class LogoutApiView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Autenticacion"],
        summary="Cerrar sesion y revocar en MySQL",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "refresh": {"type": "string"},
                    "token_sesion": {"type": "string"},
                },
            }
        },
        examples=[
            OpenApiExample(
                "Cerrar por refresh token",
                value={"refresh": "PEGAR_REFRESH_TOKEN"},
                request_only=True,
            )
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request):
        token_sesion = request.data.get("token_sesion") or request.COOKIES.get(SESSION_COOKIE_NAME)
        refresh_token_str = request.data.get("refresh")

        sesion = None
        if token_sesion:
            sesion = SesionUsuario.objects.filter(token_sesion=token_sesion).first()
        elif refresh_token_str:
            try:
                refresh = RefreshToken(refresh_token_str)
                sesion = SesionUsuario.objects.filter(refresh_jti=str(refresh["jti"])).first()
            except TokenError:
                pass

        if sesion:
            SesionUsuario.objects.filter(usuario=sesion.usuario, activa=True).update(activa=False)

        response = Response(
            {"detail": "Sesion cerrada y revocada correctamente"},
            status=status.HTTP_200_OK,
        )
        response.delete_cookie(SESSION_COOKIE_NAME)
        return response


class ArriendoApiView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Arriendos"],
        summary="Listar arriendos",
        responses={200: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        arriendos = Arriendo.objects.all()
        datos = [
            {
                "id": arriendo.id,
                "descripcion": arriendo.descripcion,
                "tipo_inmueble": arriendo.tipo_inmueble,
                "direccion": arriendo.direccion,
                "numero_depto": arriendo.numero_depto,
                "precio": arriendo.precio,
                "gastos_comunes": arriendo.gastos_comunes,
                "cuartos": arriendo.cuartos,
                "banos": arriendo.banos,
                "disponible": arriendo.disponible,
                "correo_contacto": arriendo.correo_contacto,
                "imagen": arriendo.imagen.url if arriendo.imagen else None,
            }
            for arriendo in arriendos
        ]
        return Response(datos, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Arriendos"],
        summary="Crear arriendo",
        description="Crea un nuevo registro de arriendo autenticado mediante Bearer JWT.",
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "tipo_inmueble": {"type": "string"},
                    "direccion": {"type": "string"},
                    "numero_depto": {"type": "string", "nullable": True},
                    "letra_depto": {"type": "string", "nullable": True},
                    "descripcion": {"type": "string"},
                    "precio": {"type": "integer"},
                    "gastos_comunes": {"type": "integer"},
                    "banos": {"type": "integer"},
                    "cuartos": {"type": "integer"},
                    "correo_contacto": {"type": "string", "format": "email"},
                    "disponible": {"type": "boolean"},
                    "imagen": {"type": "string", "format": "binary", "nullable": True},
                },
                "required": ["tipo_inmueble", "direccion", "precio", "correo_contacto"],
            }
        },
        examples=[
            OpenApiExample(
                "Ejemplo Casa",
                value={
                    "tipo_inmueble": "Casa",
                    "direccion": "Av. Concha y Toro 1234",
                    "numero_depto": "",
                    "letra_depto": "",
                    "descripcion": "Casa amplia con patio y antejardín en buen estado",
                    "precio": 650000,
                    "gastos_comunes": 0,
                    "banos": 2,
                    "cuartos": 3,
                    "correo_contacto": "contacto@inmobiliaria.cl",
                    "disponible": True,
                },
                request_only=True,
            ),
            OpenApiExample(
                "Ejemplo Departamento",
                value={
                    "tipo_inmueble": "Departamento",
                    "direccion": "San Carlos 450",
                    "numero_depto": "1204",
                    "letra_depto": "B",
                    "descripcion": "Departamento luminoso cerca del metro",
                    "precio": 480000,
                    "gastos_comunes": 85000,
                    "banos": 1,
                    "cuartos": 2,
                    "correo_contacto": "arriendos@inmobiliaria.cl",
                    "disponible": True,
                },
                request_only=True,
            ),
        ],
    )
    def post(self, request):
        form = FormCrear(request.data, request.FILES)
        if form.is_valid():
            arriendo = form.save()
            return Response(
                {
                    "mensaje": "Creada correctamente",
                    "arriendo": {"id": arriendo.id, "direccion": arriendo.direccion},
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)


class ArriendoDetalleApiView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Arriendos"],
        summary="Obtener arriendo por ID",
        responses={200: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def get(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)
        return Response(
            {
                "id": arriendo.id,
                "descripcion": arriendo.descripcion,
                "tipo_inmueble": arriendo.tipo_inmueble,
                "direccion": arriendo.direccion,
                "numero_depto": arriendo.numero_depto,
                "precio": arriendo.precio,
                "gastos_comunes": arriendo.gastos_comunes,
                "cuartos": arriendo.cuartos,
                "banos": arriendo.banos,
                "disponible": arriendo.disponible,
                "correo_contacto": arriendo.correo_contacto,
                "imagen": arriendo.imagen.url if arriendo.imagen else None,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Arriendos"],
        summary="Actualizar arriendo por ID",
        request=FormEditar,
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            401: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        },
    )
    def put(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)

        if not isinstance(request.data, dict):
            return Response(
                {"detail": "El cuerpo de la solicitud debe ser un objeto JSON válido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        form = FormEditar(request.data, request.FILES, instance=arriendo)
        if form.is_valid():
            form.save()
            return Response(
                {
                    "mensaje": "Arriendo actualizado correctamente",
                    "arriendo": {"id": arriendo.id, "direccion": arriendo.direccion},
                },
                status=status.HTTP_200_OK,
            )
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)
    @extend_schema(
        tags=["Arriendos"],
        summary="Eliminar arriendo por ID",
        responses={200: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def delete(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)
        arriendo.delete()
        return Response({"mensaje": "Arriendo eliminado correctamente"}, status=status.HTTP_200_OK)