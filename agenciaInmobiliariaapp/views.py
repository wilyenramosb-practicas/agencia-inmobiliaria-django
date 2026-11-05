from .models import Arriendo
from .forms import FormCrear, FormEditar
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from django.contrib.auth.decorators import login_required


def crear_arriendo(request):
    if request.method == 'POST':
        form = FormCrear(request.POST, request.FILES)
        if form.is_valid():
            print("ARCHIVOS RECIBIDOS:", request.FILES)
            form.save()
            return redirect('listar_arriendo')  # Usa 'listar_arriendos' igual que en urls.py
    else:
        form = FormCrear()
    return render(request, 'crear_arriendo.html', {'form': form})

def editar_arriendo(request, id):
    arriendo = Arriendo.objects.get(id=id)

    if request.method == 'POST':
        form = FormEditar(request.POST, request.FILES, instance=arriendo)
        if form.is_valid():
            form.save()
            return redirect('listar_arriendo')
    else:
        form = FormEditar(instance=arriendo)
        
    return render(request, 'editar_arriendo.html', {'form': form, 'arriendo': arriendo})


def listar_arriendos(request):
    todos_los_arriendos = Arriendo.objects.all()
    # Enviamos 'arriendos' (en plural) al HTML
    return render(request, 'listar_arriendo.html', {'arriendos': todos_los_arriendos})

def eliminar_arriendo(request, id):
    # Recupera el objeto exacto desde MySQL
    arriendo = get_object_or_404(Arriendo, pk=id)
    
    if request.method == 'POST':
        arriendo.delete()
        return redirect('listar_arriendo')
        
    return render(request, 'eliminar_arriendo.html', {'arriendo': arriendo})

class LoginApiView (APIView):
    permission_classes = [AllowAny]

    def post (self,request):

        usuario = request.data.get('usuario')
        clave = request.data.get('clave')

        user = authenticate(username=usuario, password=clave)

        if user is not None:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token':token.key,
                'mensaje':'¡Inicio de sesion exitoso!'
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'error': 'Usuario o contraseña incorrectos'
            }, status=status.HTTP_400_BAD_REQUEST)

class LogoutApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post (self,request):
        try:
            request.user.auth_token.delete()
            return Response({
                'mensaje':'Se ha cerrado sesion con exito'
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'error':'Ocurrio un error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
class ArriendoApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        arriendos = Arriendo.objects.all()
        datos = []

        for arriendo in arriendos:
            datos.append({
                'id': arriendo.id,
                'descripcion': arriendo.descripcion,
                'tipo_inmueble': arriendo.tipo_inmueble,
                'direccion': arriendo.direccion,
                'numero_depto': arriendo.numero_depto,
                'precio': arriendo.precio,
                'gastos_comunes': arriendo.gastos_comunes,
                'cuartos': arriendo.cuartos,
                'banos': arriendo.banos,
                'disponible': arriendo.disponible,
                'correo_contacto': arriendo.correo_contacto,
                'imagen': arriendo.imagen.url if arriendo.imagen else None
            })

        return Response(datos, status=status.HTTP_200_OK)

    def post(self, request):
        # Usamos tu FormCrear para que ejecute todas las validaciones de forms.py automáticamente
        form = FormCrear(request.POST, request.FILES)
        
        if form.is_valid():
            arriendo = form.save()
            return Response({
                'mensaje': 'Creada correctamente',
                'arriendo': {'id': arriendo.id, 'direccion': arriendo.direccion}
            }, status=status.HTTP_201_CREATED)
        
        # Si falla alguna validación de forms.py, devolvemos los errores exactos al frontend
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)


class ArriendoDetalleApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)

        return Response({
            'id': arriendo.id,
            'descripcion': arriendo.descripcion,
            'tipo_inmueble': arriendo.tipo_inmueble,
            'direccion': arriendo.direccion,
            'numero_depto': arriendo.numero_depto,
            'precio': arriendo.precio,
            'gastos_comunes': arriendo.gastos_comunes,
            'cuartos': arriendo.cuartos,
            'banos': arriendo.banos,
            'disponible': arriendo.disponible,
            'correo_contacto': arriendo.correo_contacto,
            'imagen': arriendo.imagen.url if arriendo.imagen else None
        }, status=status.HTTP_200_OK)

    def put(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)
        
        # Usamos tu FormEditar pasando la instancia para que aplique todas las reglas de edición
        form = FormEditar(request.POST, request.FILES, instance=arriendo)
        
        if form.is_valid():
            form.save()
            return Response({
                'mensaje': 'Arriendo actualizado correctamente',
                'arriendo': {'id': arriendo.id, 'direccion': arriendo.direccion}
            }, status=status.HTTP_200_OK)
            
        # Devolvemos los errores estructurados de forms.py si algo falla
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, id):
        arriendo = get_object_or_404(Arriendo, id=id)
        arriendo.delete()

        return Response({
            'mensaje': 'Arriendo eliminado correctamente'
        }, status=status.HTTP_200_OK)