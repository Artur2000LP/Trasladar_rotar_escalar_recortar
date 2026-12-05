# Trasladar, rotar, escalar y recortar imágenes

Aplicación de transformaciones geométricas con Python, OpenCV y NumPy, con una interfaz gráfica para aplicar los cambios a imágenes y video en tiempo real.

**Autor:** Arturo Letona Porras
**Contacto:** [arturoletonaporras.com](https://arturoletonaporras.com)

![Demostración de las transformaciones](tranformacion.gif)

## Interfaz gráfica

Desde esta carpeta, instala las dependencias y ejecuta:

```bash
python -m pip install opencv-python numpy
python Transformacion-tiemporeal.py
```

La ventana permite:

- Abrir una imagen desde el equipo y previsualizar los cambios.
- Desplazarla horizontal y verticalmente, rotarla y ajustar su escala con controles deslizantes.
- Reflejarla horizontal o verticalmente.
- Seleccionar un área con el mouse y aplicar el recorte.
- Guardar el resultado como PNG, JPEG o BMP, o restablecer los ajustes.
- Iniciar la cámara predeterminada y aplicar las transformaciones al video en vivo.

**Controles:** `Ctrl+O` abre una imagen, `Ctrl+S` guarda el resultado y `Esc` detiene la cámara. También puedes usar los botones del menú y de la ventana. Para recortar, detén la cámara, arrastra el mouse sobre el área que quieras conservar y pulsa **Aplicar recorte**.
