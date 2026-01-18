from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Avg, Q
from .models import Autor, Categoria, Editorial, Libro, Prestamo
from .serializers import (
    AutorSerializer, CategoriaSerializer, EditorialSerializer,
    LibroListSerializer, LibroDetailSerializer, PrestamoSerializer
)


class AutorViewSet(viewsets.ModelViewSet):
    """
    API endpoint para gestionar autores.
    
    list: Obtener lista de autores
    retrieve: Obtener detalle de un autor
    create: Crear nuevo autor
    update: Actualizar autor completo
    partial_update: Actualizar campos específicos
    destroy: Eliminar autor
    """
    queryset = Autor.objects.all().order_by('nombre')
    serializer_class = AutorSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre', 'pais_origen']
    ordering_fields = ['nombre', 'fecha_nacimiento']
    
    @action(detail=True, methods=['get'])
    def libros(self, request, pk=None):
        """Obtener libros de un autor específico"""
        autor = self.get_object()
        libros = Libro.objects.filter(autor=autor)
        serializer = LibroListSerializer(libros, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def top_autores(self, request):
        """Top 10 autores con más libros"""
        autores = Autor.objects.annotate(
            total_libros=Count('libro')
        ).order_by('-total_libros')[:10]
        serializer = self.get_serializer(autores, many=True)
        return Response(serializer.data)


class CategoriaViewSet(viewsets.ModelViewSet):
    """API endpoint para categorías"""
    queryset = Categoria.objects.all().order_by('nombre')
    serializer_class = CategoriaSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre']
    
    @action(detail=True, methods=['get'])
    def libros(self, request, pk=None):
        """Obtener libros de una categoría"""
        categoria = self.get_object()
        libros = Libro.objects.filter(categorias=categoria)
        serializer = LibroListSerializer(libros, many=True)
        return Response(serializer.data)


class EditorialViewSet(viewsets.ModelViewSet):
    """API endpoint para editoriales"""
    queryset = Editorial.objects.all().order_by('nombre')
    serializer_class = EditorialSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'pais']


class LibroViewSet(viewsets.ModelViewSet):
    """API endpoint para libros"""
    queryset = Libro.objects.select_related('autor', 'editorial').prefetch_related('categorias')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['titulo', 'isbn', 'autor__nombre']
    ordering_fields = ['titulo', 'fecha_publicacion', 'precio', 'calificacion']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return LibroListSerializer
        return LibroDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtros personalizados
        estado = self.request.query_params.get('estado', None)
        categoria = self.request.query_params.get('categoria', None)
        autor = self.request.query_params.get('autor', None)
        precio_min = self.request.query_params.get('precio_min', None)
        precio_max = self.request.query_params.get('precio_max', None)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        if categoria:
            queryset = queryset.filter(categorias__id=categoria)
        if autor:
            queryset = queryset.filter(autor__id=autor)
        if precio_min:
            queryset = queryset.filter(precio__gte=precio_min)
        if precio_max:
            queryset = queryset.filter(precio__lte=precio_max)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """Obtener solo libros disponibles"""
        libros = self.queryset.filter(estado='disponible')
        page = self.paginate_queryset(libros)
        serializer = LibroListSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def destacados(self, request):
        """Libros mejor calificados"""
        libros = self.queryset.filter(calificacion__gte=4.0).order_by('-calificacion')[:10]
        serializer = LibroListSerializer(libros, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """Estadísticas generales de libros"""
        total = self.queryset.count()
        disponibles = self.queryset.filter(estado='disponible').count()
        prestados = self.queryset.filter(estado='prestado').count()
        promedio_precio = self.queryset.aggregate(Avg('precio'))['precio__avg']
        promedio_calificacion = self.queryset.aggregate(Avg('calificacion'))['calificacion__avg']
        
        return Response({
            'total_libros': total,
            'disponibles': disponibles,
            'prestados': prestados,
            'promedio_precio': round(promedio_precio, 2) if promedio_precio else 0,
            'promedio_calificacion': round(promedio_calificacion, 2) if promedio_calificacion else 0,
        })


class PrestamoViewSet(viewsets.ModelViewSet):
    """API endpoint para préstamos"""
    queryset = Prestamo.objects.select_related('libro').all()
    serializer_class = PrestamoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre_usuario', 'email_usuario', 'libro__titulo']
    ordering_fields = ['fecha_prestamo', 'fecha_devolucion_esperada']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        estado = self.request.query_params.get('estado', None)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def activos(self, request):
        """Préstamos activos"""
        prestamos = self.queryset.filter(estado='activo')
        page = self.paginate_queryset(prestamos)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def devolver(self, request, pk=None):
        """Marcar préstamo como devuelto"""
        prestamo = self.get_object()
        
        if prestamo.estado == 'devuelto':
            return Response(
                {'error': 'El préstamo ya fue devuelto'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        prestamo.estado = 'devuelto'
        prestamo.save()
        
        # Actualizar estado del libro
        libro = prestamo.libro
        libro.estado = 'disponible'
        libro.save()
        
        serializer = self.get_serializer(prestamo)
        return Response(serializer.data)