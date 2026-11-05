from django import forms
from .models import Arriendo

class FormCrear(forms.ModelForm):

    OPCIONES_LETRA = [
        ('', 'Sin letra / Torre principal'),
        ('A', 'Torre A'),
        ('B', 'Torre B'),
        ('C', 'Torre C'),
        ('D', 'Torre D')
    ]


    letra_depto = forms.ChoiceField(
        choices=OPCIONES_LETRA,
        required=False,
        label="Torre / Letra Adicional",
        widget=forms.Select(attrs={'class': 'form-select'})
    )


    class Meta:
        model = Arriendo
        fields = '__all__'
        widgets = {
                    'tipo_inmueble': forms.Select(attrs={'class': 'form-select'}),
                    'direccion': forms.TextInput(attrs={'class': 'form-control'}),
                    'numero_depto': forms.TextInput(attrs={'class': 'form-control'}),
                    'letra_depto': forms.Select(attrs={'class': 'form-select'}), # O TextInput si es texto libre
                    'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
                    'precio': forms.NumberInput(attrs={'class': 'form-control'}),
                    'gastos_comunes': forms.NumberInput(attrs={'class': 'form-control'}),
                    'banos': forms.NumberInput(attrs={'class': 'form-control'}),
                    'cuartos': forms.NumberInput(attrs={'class': 'form-control'}),
                    'correo_contacto': forms.EmailInput(attrs={'class': 'form-control'}),
                    'imagen': forms.FileInput(attrs={'class': 'form-control'}),
                    'disponible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
                }

    # Transformación automática de la dirección a MAYÚSCULAS
    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion')
        if direccion:
            direccion_limpia = direccion.strip().upper()
            if direccion_limpia.isdigit():
                raise forms.ValidationError("la direccion no puede contener solo numeros")
            return direccion_limpia
        return direccion

    def clean_numero_depto(self):
        numero_depto = self.cleaned_data.get('numero_depto')
        if numero_depto:
            numero_limpio = numero_depto.strip()
            
            # CORRECCIÓN: Si estamos editando y ya traía un guion (ej: "402-A"), 
            # nos quedamos solo con la parte numérica antes de validar con isdigit()
            if '-' in numero_limpio:
                numero_limpio = numero_limpio.split('-')[0]

            if not numero_limpio.isdigit():
                raise forms.ValidationError("El número de departamento debe contener únicamente dígitos numéricos.")
            return numero_limpio
        return numero_depto

    def clean(self):
        cleaned_data = super().clean()
        
        # 1. Si no viene tipo_inmueble en el formulario (caso FormEditar), lo obtenemos de la instancia guardada
        tipo_inmueble = cleaned_data.get('tipo_inmueble')
        if not tipo_inmueble and self.instance and self.instance.pk:
            tipo_inmueble = self.instance.tipo_inmueble

        # 2. Si tampoco viene direccion (caso FormEditar), la recuperamos de la instancia
        direccion = cleaned_data.get('direccion')
        if not direccion and self.instance and self.instance.pk:
            direccion = self.instance.direccion

        numero_depto = cleaned_data.get('numero_depto')
        letra = cleaned_data.get('letra_depto')
        precio = cleaned_data.get('precio')
        gastos_comunes = cleaned_data.get('gastos_comunes')
        banos = cleaned_data.get('banos')
        cuartos = cleaned_data.get('cuartos')

        # CORRECCIÓN: Limpiamos cualquier guion previo antes de unir con la nueva letra seleccionada
        if numero_depto:
            if '-' in numero_depto:
                numero_depto = numero_depto.split('-')[0]
            
            if letra:
                cleaned_data['numero_depto'] = f"{numero_depto}-{letra}"
            else:
                cleaned_data['numero_depto'] = numero_depto

        # A) Validaciones de montos
        if precio is not None and (precio <= 0 or precio > 100000000 ):
            self.add_error('precio', "El precio del arriendo debe ser uno realista.")

        if gastos_comunes is not None and (gastos_comunes<= 0 or gastos_comunes > 100000000 ):
            self.add_error('gastos_comunes', "Los gastos comunes deben ser realistas.")

        if banos is not None and (banos <= 0 or banos > 10):
            self.add_error('banos', "Por favor ingresar una cantidad realista de baños (1 a 10 ).")

        if cuartos is not None and (cuartos <= 0 or cuartos > 10):
            self.add_error('cuartos', "Por favor ingresar una cantidad realista de cuartos (1 a 10).")

        tipo_lower = tipo_inmueble.lower() if tipo_inmueble else ''
        final_depto = cleaned_data.get('numero_depto')

        if direccion:
            if self.instance and self.instance.pk:
                qs_base = Arriendo.objects.exclude(pk=self.instance.pk)
            else:
                qs_base = Arriendo.objects.all()

            # 1. Si el inmueble que se intenta crear/editar es una CASA:
            # No puede existir NINGÚN otro registro (ni casa ni depto) en esa misma dirección.
            if 'casa' in tipo_lower:
                cleaned_data['numero_depto'] = ''
                final_depto = ''
                if qs_base.filter(direccion=direccion).exists():
                    self.add_error(
                        'direccion', 
                        f"Ya existe una propiedad registrada en la dirección '{direccion}'. Una casa no puede compartir dirección."
                    )

            # 2. Si el inmueble es un DEPARTAMENTO:
            elif 'departamento' in tipo_lower:
                # Verificar si ya existe una CASA registrada en esa misma dirección exacta
                if qs_base.filter(direccion=direccion, tipo_inmueble__iexact='Casa').exists():
                    self.add_error(
                        'direccion', 
                        f"La dirección '{direccion}' ya está registrada como una Casa. No se puede agregar un departamento aquí."
                    )
                
                # Validar que el depto tenga número
                if not final_depto:
                    self.add_error('numero_depto', "Debe especificar el número o bloque del departamento.")
                else:
                    # Validar que no se repita el mismo número de departamento en la misma dirección
                    if qs_base.filter(direccion=direccion, numero_depto=final_depto).exists():
                        self.add_error(
                            'numero_depto', 
                            f"Ya existe un departamento con el número '{final_depto}' en la dirección '{direccion}'."
                        )

        return cleaned_data


class FormEditar(FormCrear):
    class Meta:
        model = Arriendo
        fields = ['descripcion', 'tipo_inmueble', 'direccion', 'numero_depto', 'precio', 'gastos_comunes','cuartos','banos', 'disponible', 'correo_contacto','imagen']