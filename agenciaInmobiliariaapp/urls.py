from django.urls import path
from . import views
from .views import (
    LoginApiView, 
    LogoutApiView, 
    ArriendoApiView, 
    ArriendoDetalleApiView
)
from django.views.generic import TemplateView

urlpatterns = [
    path('login_html/', TemplateView.as_view(template_name='login.html'), name='login_html'),
    path('login/', LoginApiView.as_view(), name='login'),
    path('logout/', LogoutApiView.as_view(), name='logout'),
    path('listar/', views.listar_arriendos, name='listar_arriendo'),
    path('crear/', views.crear_arriendo, name='crear_arriendo'),
    path('editar/<int:id>/', views.editar_arriendo, name='editar_arriendo'),
    path('eliminar/<int:id>/', views.eliminar_arriendo, name='eliminar_arriendo'),
    path('api/Arriendos/', ArriendoApiView.as_view(), name='listar_crear_Arriendos'),
    path('api/Arriendos/<int:id>/', ArriendoDetalleApiView.as_view(), name='editar_eliminar_Arriendos'),
]