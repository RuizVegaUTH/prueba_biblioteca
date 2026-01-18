from rest_framework import serializers
from .models import Autor, Categoria, Editorial, Libro, Prestamo


class AutorSerializer(serializers.ModelSerializer):
    total_libros = serializers.SerializerMethodField()
    
    class Meta:
        model = Autor
        fields = ['id', 'nombre', 'fecha_nacimiento', 'pais_origen', 
                    'biografia', 'foto', 'total_libros']
    
    def get_total_libros(self, obj):
        return obj.libro_set.count()


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion', 'activa']


class EditorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Editorial
        fields = ['id', 'nombre', 'pais', 'sitio_web', 'email']


class LibroListSerializer(serializers.ModelSerializer):
    """Serializer simplificado para listados"""
    autor_nombre = serializers.CharField(source='autor.nombre', read_only=True)
    editorial_nombre = serializers.CharField(source='editorial.nombre', read_only=True)
    categorias_nombres = serializers.StringRelatedField(source='categorias', many=True, read_only=True)
    
    class Meta:
        model = Libro
        fields = ['id', 'isbn', 'titulo', 'autor_nombre', 'editorial_nombre', 
                    'categorias_nombres', 'precio', 'stock', 'estado', 'calificacion']


class LibroDetailSerializer(serializers.ModelSerializer):
    """Serializer completo para detalles"""
    autor = AutorSerializer(read_only=True)
    categorias = CategoriaSerializer(many=True, read_only=True)
    editorial = EditorialSerializer(read_only=True)
    
    # Para escritura
    autor_id = serializers.PrimaryKeyRelatedField(
        queryset=Autor.objects.all(), source='autor', write_only=True
    )
    categorias_ids = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(), source='categorias', many=True, write_only=True
    )
    editorial_id = serializers.PrimaryKeyRelatedField(
        queryset=Editorial.objects.all(), source='editorial', write_only=True, required=False
    )
    
    class Meta:
        model = Libro
        fields = '__all__'


class PrestamoSerializer(serializers.ModelSerializer):
    libro_titulo = serializers.CharField(source='libro.titulo', read_only=True)
    libro = LibroListSerializer(read_only=True)
    libro_id = serializers.PrimaryKeyRelatedField(
        queryset=Libro.objects.all(), source='libro', write_only=True
    )
    
    class Meta:
        model = Prestamo
        fields = '__all__'
    
    def validate_libro_id(self, value):
        """Validar que el libro esté disponible"""
        if value.estado != 'disponible':
            raise serializers.ValidationError("El libro no está disponible para préstamo.")
        return value
