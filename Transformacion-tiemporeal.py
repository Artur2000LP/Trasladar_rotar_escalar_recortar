"""Interfaz para transformar imágenes y video con OpenCV."""

import base64
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np


class TransformacionesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Transformaciones de imágenes | Proyecto 3")
        self.root.geometry("1120x740")
        self.root.minsize(900, 620)
        self.root.configure(bg="#111827")

        self.original = None
        self.camera = None
        self.camera_running = False
        self.current_frame = None
        self.photo = None
        self.display_rect = None
        self.selection_start = None
        self.selection_id = None

        self.tx = tk.IntVar(value=0)
        self.ty = tk.IntVar(value=0)
        self.angle = tk.IntVar(value=0)
        self.scale = tk.DoubleVar(value=1.0)
        self.flip_horizontal = tk.BooleanVar(value=False)
        self.flip_vertical = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Carga una imagen o inicia la cámara.")

        self._configure_style()
        self._build_menu()
        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Escape>", lambda _event: self.stop_camera())

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#111827")
        style.configure("Panel.TFrame", background="#1f2937")
        style.configure("TLabel", background="#111827", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#1f2937", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#111827", foreground="#f9fafb", font=("Segoe UI", 19, "bold"))
        style.configure("Hint.TLabel", background="#1f2937", foreground="#9ca3af", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9), padding=(7, 4))
        style.configure("Accent.TButton", background="#2563eb", foreground="white", padding=(7, 4))
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("Horizontal.TScale", background="#1f2937", troughcolor="#374151")
        style.configure("Panel.TCheckbutton", background="#1f2937", foreground="#e5e7eb", font=("Segoe UI", 9))
        style.map("Panel.TCheckbutton", background=[("active", "#1f2937")], foreground=[("active", "#f9fafb")])

    def _build_menu(self):
        menu = tk.Menu(self.root)
        archivo = tk.Menu(menu, tearoff=False)
        archivo.add_command(label="Cargar imagen…", command=self.load_image, accelerator="Ctrl+O")
        archivo.add_command(label="Guardar resultado…", command=self.save_image, accelerator="Ctrl+S")
        archivo.add_separator()
        archivo.add_command(label="Iniciar cámara", command=self.start_camera)
        archivo.add_command(label="Detener cámara", command=self.stop_camera)
        archivo.add_separator()
        archivo.add_command(label="Cerrar", command=self.close)
        menu.add_cascade(label="Archivo", menu=archivo)
        self.root.configure(menu=menu)
        self.root.bind("<Control-o>", lambda _event: self.load_image())
        self.root.bind("<Control-s>", lambda _event: self.save_image())

    def _build_layout(self):
        header = ttk.Frame(self.root, padding=(22, 14, 22, 10))
        header.pack(fill="x")
        ttk.Label(header, text="Transformaciones de imágenes", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="＋  Cargar imagen", style="Accent.TButton", command=self.load_image).pack(side="right", padx=(8, 0))
        ttk.Button(header, text="▶  Cámara en vivo", command=self.start_camera).pack(side="right")

        body = ttk.Frame(self.root, padding=(22, 0, 22, 14))
        body.pack(fill="both", expand=True)
        preview_panel = ttk.Frame(body, style="Panel.TFrame", padding=12)
        preview_panel.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(preview_panel, bg="#0b1220", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _event: self.render())
        self.canvas.bind("<ButtonPress-1>", self.crop_start)
        self.canvas.bind("<B1-Motion>", self.crop_drag)
        self.canvas.bind("<ButtonRelease-1>", self.crop_end)

        controls = ttk.Frame(body, style="Panel.TFrame", padding=12, width=255)
        controls.pack(side="right", fill="y", padx=(14, 0))
        controls.pack_propagate(False)
        ttk.Label(controls, text="Ajustes", style="Panel.TLabel", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 9))

        self._add_slider(controls, "Desplazamiento horizontal", self.tx, -500, 500, " px")
        self._add_slider(controls, "Desplazamiento vertical", self.ty, -500, 500, " px")
        self._add_slider(controls, "Rotación", self.angle, -180, 180, "°")
        self._add_slider(controls, "Escala", self.scale, 0.1, 3.0, "×", resolution=0.05)

        ttk.Separator(controls).pack(fill="x", pady=8)
        ttk.Label(controls, text="Modo espejo", style="Panel.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        mirror_options = ttk.Frame(controls, style="Panel.TFrame")
        mirror_options.pack(fill="x", pady=(3, 0))
        ttk.Checkbutton(mirror_options, text="Horizontal", variable=self.flip_horizontal, command=self.render, style="Panel.TCheckbutton").pack(side="left")
        ttk.Checkbutton(mirror_options, text="Vertical", variable=self.flip_vertical, command=self.render, style="Panel.TCheckbutton").pack(side="left", padx=(8, 0))
        ttk.Separator(controls).pack(fill="x", pady=8)
        ttk.Label(controls, text="Recorte", style="Panel.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(controls, text="Arrastra sobre la imagen para marcar el área.", style="Hint.TLabel", wraplength=220).pack(anchor="w", pady=(3, 6))
        actions = ttk.Frame(controls, style="Panel.TFrame")
        actions.pack(fill="x")
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)
        ttk.Button(actions, text="Aplicar recorte", command=self.apply_crop).grid(row=0, column=0, sticky="ew", padx=(0, 3), pady=2)
        ttk.Button(actions, text="Guardar", command=self.save_image).grid(row=0, column=1, sticky="ew", padx=(3, 0), pady=2)
        ttk.Separator(controls).pack(fill="x", pady=8)
        ttk.Button(actions, text="Restablecer", command=self.reset).grid(row=1, column=0, sticky="ew", padx=(0, 3), pady=2)
        ttk.Button(actions, text="Detener cámara", command=self.stop_camera).grid(row=1, column=1, sticky="ew", padx=(3, 0), pady=2)
        ttk.Button(actions, text="Cerrar aplicación", command=self.close).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(2, 0))

        footer = ttk.Frame(self.root, padding=(22, 0, 22, 14))
        footer.pack(fill="x")
        ttk.Label(footer, textvariable=self.status).pack(side="left")
        ttk.Label(footer, text="Esc: detener cámara  ·  Ctrl+O: abrir  ·  Ctrl+S: guardar").pack(side="right")

    def _add_slider(self, parent, label, variable, minimum, maximum, suffix, resolution=1):
        group = ttk.Frame(parent, style="Panel.TFrame")
        group.pack(fill="x", pady=(0, 6))
        heading = ttk.Frame(group, style="Panel.TFrame")
        heading.pack(fill="x")
        ttk.Label(heading, text=label, style="Panel.TLabel").pack(side="left")
        value_label = ttk.Label(heading, style="Panel.TLabel", foreground="#93c5fd")
        value_label.pack(side="right")

        def update_label(*_args):
            value = variable.get()
            shown = f"{value:.2f}" if isinstance(value, float) else str(value)
            value_label.configure(text=shown + suffix)
            self.render()

        variable.trace_add("write", update_label)
        ttk.Scale(group, from_=minimum, to=maximum, variable=variable, orient="horizontal").pack(fill="x", pady=(1, 0))
        update_label()

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Selecciona una imagen",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp"), ("Todos los archivos", "*.*")],
        )
        if not path:
            return
        image = cv2.imread(path)
        if image is None:
            messagebox.showerror("No se pudo abrir", "El archivo seleccionado no es una imagen compatible.")
            return
        self.stop_camera()
        self.original = image
        self.reset()
        self.status.set(f"Imagen cargada: {path.rsplit('/', 1)[-1].rsplit(chr(92), 1)[-1]}  ·  {image.shape[1]} × {image.shape[0]} px")

    def start_camera(self):
        if self.camera_running:
            return
        camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            camera.release()
            messagebox.showerror("Cámara no disponible", "No se pudo acceder a la cámara. Comprueba que esté conectada y disponible.")
            return
        self.camera = camera
        self.camera_running = True
        self.selection_start = None
        self.status.set("Cámara en vivo. Ajusta los controles para transformar el video; pulsa Esc para detener.")
        self._camera_frame()

    def _camera_frame(self):
        if not self.camera_running or self.camera is None:
            return
        ok, frame = self.camera.read()
        if ok:
            self.current_frame = self._transform(frame)
            self._show(self.current_frame)
        self.root.after(15, self._camera_frame)

    def stop_camera(self):
        self.camera_running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        if self.original is not None:
            self.render()
        elif self.current_frame is not None:
            self.current_frame = None
            self.canvas.delete("all")
            self.status.set("Cámara detenida. Carga una imagen o inicia la cámara.")

    def _transform(self, image):
        if self.flip_horizontal.get() and self.flip_vertical.get():
            image = cv2.flip(image, -1)
        elif self.flip_horizontal.get():
            image = cv2.flip(image, 1)
        elif self.flip_vertical.get():
            image = cv2.flip(image, 0)
        height, width = image.shape[:2]
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), float(self.angle.get()), float(self.scale.get()))
        matrix[0, 2] += int(self.tx.get())
        matrix[1, 2] += int(self.ty.get())
        return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(17, 24, 39))

    def render(self):
        if self.camera_running:
            return
        if self.original is None:
            return
        self.current_frame = self._transform(self.original)
        self._show(self.current_frame)

    def _show(self, image):
        if image is None:
            return
        canvas_width = max(self.canvas.winfo_width(), 2)
        canvas_height = max(self.canvas.winfo_height(), 2)
        height, width = image.shape[:2]
        factor = min(canvas_width / width, canvas_height / height)
        shown_width = max(1, int(width * factor))
        shown_height = max(1, int(height * factor))
        resized = cv2.resize(image, (shown_width, shown_height), interpolation=cv2.INTER_AREA if factor < 1 else cv2.INTER_LINEAR)
        ok, encoded = cv2.imencode(".png", resized)
        if not ok:
            return
        self.photo = tk.PhotoImage(master=self.root, data=base64.b64encode(encoded.tobytes()))
        x = (canvas_width - shown_width) // 2
        y = (canvas_height - shown_height) // 2
        self.canvas.delete("all")
        self.canvas.create_image(x, y, anchor="nw", image=self.photo)
        self.display_rect = (x, y, shown_width, shown_height)
        self.selection_id = None

    def crop_start(self, event):
        if self.camera_running or self.current_frame is None or self.display_rect is None:
            return
        x, y, width, height = self.display_rect
        if x <= event.x <= x + width and y <= event.y <= y + height:
            self.selection_start = (event.x, event.y)
            if self.selection_id:
                self.canvas.delete(self.selection_id)
            self.selection_id = self.canvas.create_rectangle(event.x, event.y, event.x, event.y, outline="#38bdf8", width=2, dash=(5, 3))

    def crop_drag(self, event):
        if self.selection_start is not None and self.selection_id is not None:
            self.canvas.coords(self.selection_id, *self.selection_start, event.x, event.y)

    def crop_end(self, event):
        if self.selection_start is not None:
            self.crop_drag(event)

    def apply_crop(self):
        if self.camera_running:
            messagebox.showinfo("Recorte", "Detén la cámara para recortar una imagen.")
            return
        if self.current_frame is None or self.selection_start is None or self.display_rect is None:
            messagebox.showinfo("Recorte", "Arrastra sobre la imagen para seleccionar el área que quieres conservar.")
            return
        x0, y0, shown_width, shown_height = self.display_rect
        sx, sy = self.selection_start
        ex, ey = self.canvas.coords(self.selection_id)[2:]
        left, right = sorted((sx, ex))
        top, bottom = sorted((sy, ey))
        frame_h, frame_w = self.current_frame.shape[:2]
        factor_x = frame_w / shown_width
        factor_y = frame_h / shown_height
        left = int(np.clip((left - x0) * factor_x, 0, frame_w))
        right = int(np.clip((right - x0) * factor_x, 0, frame_w))
        top = int(np.clip((top - y0) * factor_y, 0, frame_h))
        bottom = int(np.clip((bottom - y0) * factor_y, 0, frame_h))
        if right - left < 2 or bottom - top < 2:
            messagebox.showinfo("Recorte", "Selecciona un área más grande.")
            return
        self.original = self.current_frame[top:bottom, left:right].copy()
        self.tx.set(0)
        self.ty.set(0)
        self.angle.set(0)
        self.scale.set(1.0)
        self.flip_horizontal.set(False)
        self.flip_vertical.set(False)
        self.selection_start = None
        self.status.set(f"Recorte aplicado  ·  {right - left} × {bottom - top} px")
        self.render()

    def save_image(self):
        if self.current_frame is None:
            messagebox.showinfo("Guardar", "Primero carga una imagen o inicia la cámara.")
            return
        path = filedialog.asksaveasfilename(
            title="Guardar imagen transformada",
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("BMP", "*.bmp")],
        )
        if path:
            if cv2.imwrite(path, self.current_frame):
                self.status.set(f"Resultado guardado: {path.rsplit('/', 1)[-1].rsplit(chr(92), 1)[-1]}")
            else:
                messagebox.showerror("No se pudo guardar", "Comprueba la ruta y vuelve a intentarlo.")

    def reset(self):
        self.tx.set(0)
        self.ty.set(0)
        self.angle.set(0)
        self.scale.set(1.0)
        self.selection_start = None
        if self.original is not None:
            self.status.set(f"Imagen lista  ·  {self.original.shape[1]} × {self.original.shape[0]} px")
            self.render()

    def close(self):
        self.stop_camera()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = TransformacionesApp(window)
    window.mainloop()
