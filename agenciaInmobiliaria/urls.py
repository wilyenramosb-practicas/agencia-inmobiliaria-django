from django.contrib import admin
from django.urls import path, include
from django.conf import settings 
from django.conf.urls.static import static 
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    # Redirige la página de bienvenida por defecto directamente al login
    path('', RedirectView.as_view(url='/login_html/', permanent=False)),
    # Carga todas las rutas de tu aplicación
    path('', include('agenciaInmobiliariaapp.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)