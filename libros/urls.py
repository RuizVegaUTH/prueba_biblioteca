from django.urls import path
from . import views, auth_views 

app_name = 'libros'

urlpatterns = [
    # Autenticación
    path('registro/', auth_views.registro_view, name='registro'),
    path('login/', auth_views.login_view, name='login'),
    path('logout/', auth_views.logout_view, name='logout'),
    path('perfil/', auth_views.perfil_view, name='perfil'),
    
    # Vistas públicas (sin login)
    path('', views.inicio, name='inicio'),
    path('libros/', views.lista_libros, name='lista_libros'),
    path('libro/<int:id>/', views.detalle_libro, name='detalle_libro'),
    path('autores/', views.lista_autores, name='lista_autores'),
    path('autor/<int:id>/', views.detalle_autor, name='detalle_autor'),
    path('busqueda/', views.busqueda_avanzada, name='busqueda_avanzada'),
    
    # Protegidas (requieren login)
    path('estadisticas/', views.estadisticas, name='estadisticas'),
]