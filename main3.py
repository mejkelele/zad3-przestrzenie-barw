import tkinter as tk
from tkinter import ttk
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from math import floor, ceil

# --- Wzory Konwersji Barw ---


def rgb_to_cmyk(R, G, B):
    """Konwersja RGB (0-255) na CMYK (0-1) przy użyciu podanych wzorów."""

    # Normalizacja RGB do zakresu [0, 1]
    R_norm, G_norm, B_norm = R / 255.0, G / 255.0, B / 255.0

    if R_norm == 0 and G_norm == 0 and B_norm == 0:
        return 0, 0, 0, 1.0  # C=0, M=0, Y=0, K=1 (czarny)

    # Black = minimum(1-Red, 1-Green, 1-Blue)
    K = 1.0 - max(R_norm, G_norm, B_norm)

    # Mianownik (1-Black)
    if (1.0 - K) == 0:
        # Uniknięcie dzielenia przez zero (już obsłużone w przypadku czerni, ale jako zabezpieczenie)
        return 0, 0, 0, 1.0

    # Cyan = (1-Red-Black)/(1-Black)
    C = (1.0 - R_norm - K) / (1.0 - K)
    # Magenta = (1-Green-Black)/(1-Black)
    M = (1.0 - G_norm - K) / (1.0 - K)
    # Yellow = (1-Blue-Black)/(1-Black)
    Y = (1.0 - B_norm - K) / (1.0 - K)

    # Ograniczenie do zakresu [0, 1] i zwrócenie
    return (
        max(0, min(1.0, C)),
        max(0, min(1.0, M)),
        max(0, min(1.0, Y)),
        max(0, min(1.0, K)),
    )


def cmyk_to_rgb(C, M, Y, K):
    """Konwersja CMYK (0-1) na RGB (0-255) przy użyciu podanych wzorów."""

    # Red = 1 - minimum(1, Cyan*(1-Black)+Black)
    R_norm = 1.0 - min(1.0, C * (1.0 - K) + K)
    # Green = 1 - minimum(1, Magenta*(1-Black)+Black)
    G_norm = 1.0 - min(1.0, M * (1.0 - K) + K)
    # Blue = 1 - minimum(1, Yellow*(1-Black)+Black)
    B_norm = 1.0 - min(1.0, Y * (1.0 - K) + K)

    # Konwersja na zakres [0, 255] i zaokrąglenie do liczby całkowitej
    R = int(round(R_norm * 255))
    G = int(round(G_norm * 255))
    B = int(round(B_norm * 255))

    # Ograniczenie do zakresu [0, 255]
    return max(0, min(255, R)), max(0, min(255, G)), max(0, min(255, B))


# --- Główna Klasa Aplikacji ---


class ColorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Konwerter Barw (RGB/CMYK) i Kostka RGB 3D")

        # --- Zmienne stanu ---
        self.r_var = tk.IntVar(value=128)
        self.g_var = tk.IntVar(value=128)
        self.b_var = tk.IntVar(value=128)

        self.c_var = tk.DoubleVar()
        self.m_var = tk.DoubleVar()
        self.y_var = tk.DoubleVar()
        self.k_var = tk.DoubleVar()

        self.active_input = (
            "rgb"  # Śledzenie, który zestaw suwaków był ostatnio zmieniany
        )
        self.current_rgb_int = (128, 128, 128)  # Aktualny kolor

        # --- Konfiguracja UI ---
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        self._setup_color_converter(main_frame)
        self._setup_rgb_cube(main_frame)

        # Inicjalne przeliczenie i rysowanie
        self._rgb_updated(128)

    # --- Sekcja Konwertera Barw (a) ---
    def _setup_color_converter(self, parent):
        converter_frame = ttk.LabelFrame(
            parent, text="Konwerter Barw (RGB ↔ CMYK)", padding="10"
        )
        converter_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        # 1. Wejście RGB
        rgb_frame = ttk.LabelFrame(converter_frame, text="Wejście RGB (0-255)")
        rgb_frame.pack(pady=5, padx=5, fill=tk.X)
        self.r_slider = self._create_slider_input(
            rgb_frame, "R", self.r_var, 255, self._rgb_updated
        )
        self.g_slider = self._create_slider_input(
            rgb_frame, "G", self.g_var, 255, self._rgb_updated
        )
        self.b_slider = self._create_slider_input(
            rgb_frame, "B", self.b_var, 255, self._rgb_updated
        )

        # 2. Wejście CMYK
        cmyk_frame = ttk.LabelFrame(converter_frame, text="Wejście CMYK (0.0-1.0)")
        cmyk_frame.pack(pady=5, padx=5, fill=tk.X)
        self.c_slider = self._create_slider_input(
            cmyk_frame, "C", self.c_var, 1.0, self._cmyk_updated, step=0.01
        )
        self.m_slider = self._create_slider_input(
            cmyk_frame, "M", self.m_var, 1.0, self._cmyk_updated, step=0.01
        )
        self.y_slider = self._create_slider_input(
            cmyk_frame, "Y", self.y_var, 1.0, self._cmyk_updated, step=0.01
        )
        self.k_slider = self._create_slider_input(
            cmyk_frame, "K", self.k_var, 1.0, self._cmyk_updated, step=0.01
        )

        # 3. Prezentacja i Wyniki
        result_frame = ttk.Frame(converter_frame)
        result_frame.pack(pady=10, fill=tk.X)

        ttk.Label(result_frame, text="Wybrany Kolor:", font=("Arial", 10, "bold")).pack(
            pady=5
        )
        self.color_display = tk.Canvas(
            result_frame, width=150, height=50, bg="#808080", highlightthickness=1
        )
        self.color_display.pack(pady=5)

        ttk.Label(
            result_frame, text="Wyniki Konwersji:", font=("Arial", 10, "bold")
        ).pack(pady=5)
        self.rgb_result_label = ttk.Label(result_frame, text="RGB: ")
        self.rgb_result_label.pack(anchor=tk.W)
        self.cmyk_result_label = ttk.Label(result_frame, text="CMYK: ")
        self.cmyk_result_label.pack(anchor=tk.W)

    def _create_slider_input(
        self, parent, label_text, var_obj, max_val, callback, step=1
    ):
        """Tworzy suwak i pole tekstowe dla jednego kanału koloru."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, padx=5, pady=2)

        ttk.Label(row, text=label_text).pack(side=tk.LEFT, padx=5, anchor=tk.W)

        # Pole tekstowe do wprowadzania wartości
        entry = ttk.Entry(row, textvariable=var_obj, width=7)
        entry.pack(side=tk.RIGHT)

        # Suwak
        slider = ttk.Scale(
            row,
            from_=0,
            to=max_val,
            variable=var_obj,
            orient=tk.HORIZONTAL,
            command=callback,
        )
        slider.pack(side=tk.RIGHT, expand=True, fill=tk.X)

        # Zdarzenie dla pola tekstowego (Enter lub utrata fokusu)
        entry.bind("<Return>", lambda event: callback(var_obj.get()))
        entry.bind("<FocusOut>", lambda event: callback(var_obj.get()))

        return slider  # Zwracamy suwak, choć pole tekstowe jest równie ważne

    def _rgb_updated(self, value):
        """Aktualizuje stan po zmianie suwaka RGB."""
        self.active_input = "rgb"
        try:
            # Upewnij się, że wartość jest int i w zakresie 0-255
            R = int(self.r_var.get())
            G = int(self.g_var.get())
            B = int(self.b_var.get())
            self.current_rgb_int = (R, G, B)

            # Konwersja RGB -> CMYK
            C, M, Y, K = rgb_to_cmyk(R, G, B)

            # Aktualizacja zmiennych CMYK (bez wywoływania callbacku CMYK)
            self.c_var.set(round(C, 3))
            self.m_var.set(round(M, 3))
            self.y_var.set(round(Y, 3))
            self.k_var.set(round(K, 3))

            self._update_display(R, G, B, C, M, Y, K)

        except ValueError:
            # Obsługa błędów wprowadzania (np. tekst zamiast liczby)
            self.rgb_result_label.config(
                text="Błąd: Wprowadź liczby całkowite (0-255)."
            )

    def _cmyk_updated(self, value):
        """Aktualizuje stan po zmianie suwaka CMYK."""
        self.active_input = "cmyk"
        try:
            # Upewnij się, że wartość jest float i w zakresie 0.0-1.0
            C = float(self.c_var.get())
            M = float(self.m_var.get())
            Y = float(self.y_var.get())
            K = float(self.k_var.get())

            # Konwersja CMYK -> RGB
            R, G, B = cmyk_to_rgb(C, M, Y, K)
            self.current_rgb_int = (R, G, B)

            # Aktualizacja zmiennych RGB (bez wywoływania callbacku RGB)
            self.r_var.set(R)
            self.g_var.set(G)
            self.b_var.set(B)

            self._update_display(R, G, B, C, M, Y, K)

        except ValueError:
            # Obsługa błędów wprowadzania (np. tekst zamiast liczby)
            self.cmyk_result_label.config(
                text="Błąd: Wprowadź liczby dziesiętne (0.0-1.0)."
            )

    def _update_display(self, R, G, B, C, M, Y, K):
        """Odświeża próbkę koloru i etykiety wyników."""

        # Prezentacja koloru
        hex_color = f"#{R:02x}{G:02x}{B:02x}"
        self.color_display.config(bg=hex_color)

        # Wyświetlanie wyników
        self.rgb_result_label.config(text=f"RGB: R={R}, G={G}, B={B}")
        self.cmyk_result_label.config(
            text=f"CMYK: C={C:.3f}, M={M:.3f}, Y={Y:.3f}, K={K:.3f}"
        )

        # Aktualizacja Kostki RGB
        self.update_rgb_cube()

    # --- Sekcja Kostki RGB 3D (b) ---
    def _setup_rgb_cube(self, parent):
        cube_frame = ttk.LabelFrame(
            parent, text="Wizualizacja: Kostka RGB 3D", padding="10"
        )
        cube_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 1. Rysowanie Kostki Matplotlib
        self.fig = plt.Figure(figsize=(6, 6), dpi=100)
        self.ax = self.fig.add_subplot(111, projection="3d")
        self.canvas = FigureCanvasTkAgg(self.fig, master=cube_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self._initialize_cube()

        # 2. Narzędzia przekroju
        section_frame = ttk.LabelFrame(
            cube_frame, text="Przekrój Kostki (Selekcja)", padding="5"
        )
        section_frame.pack(fill=tk.X, pady=5)

        ttk.Label(section_frame, text="Wartość (0-255):").pack(side=tk.LEFT, padx=5)
        self.section_var = tk.IntVar(value=128)
        self.section_slider = ttk.Scale(
            section_frame,
            from_=0,
            to=255,
            variable=self.section_var,
            orient=tk.HORIZONTAL,
            command=self._draw_section,
        )
        self.section_slider.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.section_type = tk.StringVar(value="R")
        ttk.Radiobutton(
            section_frame,
            text="Stałe R",
            variable=self.section_type,
            value="R",
            command=lambda: self._draw_section(self.section_var.get()),
        ).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(
            section_frame,
            text="Stałe G",
            variable=self.section_type,
            value="G",
            command=lambda: self._draw_section(self.section_var.get()),
        ).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(
            section_frame,
            text="Stałe B",
            variable=self.section_type,
            value="B",
            command=lambda: self._draw_section(self.section_var.get()),
        ).pack(side=tk.LEFT, padx=5)

    def _initialize_cube(self):
        """Konfiguruje oś i rysuje siatkę kostki."""
        self.ax.set_xlabel("Red")
        self.ax.set_ylabel("Green")
        self.ax.set_zlabel("Blue")
        self.ax.set_xlim(0, 255)
        self.ax.set_ylim(0, 255)
        self.ax.set_zlim(0, 255)
        self.ax.set_title("Kostka RGB (0-255)")

        # Tworzenie siatki dla koloryzacji powierzchni (np. 10x10x10)
        resolution = 10
        x = np.linspace(0, 255, resolution)
        y = np.linspace(0, 255, resolution)

        # Rysowanie 6 płaszczyzn kostki z kolorami
        # Płaszczyzna Z=0 (B=0)
        X, Y = np.meshgrid(x, y)
        Z = np.zeros_like(X)
        self._plot_surface(X, Y, Z, self.ax)

        # Płaszczyzna Z=255 (B=255)
        Z = np.full_like(X, 255)
        self._plot_surface(X, Y, Z, self.ax)

        # Płaszczyzna Y=0 (G=0)
        X, Z = np.meshgrid(x, y)
        Y = np.zeros_like(X)
        self._plot_surface(X, Y, Z, self.ax, swap_axes=True, fixed_comp="G")

        # Płaszczyzna Y=255 (G=255)
        Y = np.full_like(X, 255)
        self._plot_surface(X, Y, Z, self.ax, swap_axes=True, fixed_comp="G")

        # Płaszczyzna X=0 (R=0)
        Y, Z = np.meshgrid(x, y)
        X = np.zeros_like(Y)
        self._plot_surface(X, Y, Z, self.ax, swap_axes=True, fixed_comp="R")

        # Płaszczyzna X=255 (R=255)
        X = np.full_like(Y, 255)
        self._plot_surface(X, Y, Z, self.ax, swap_axes=True, fixed_comp="R")

        self.canvas.draw()

    def _plot_surface(self, X, Y, Z, ax, swap_axes=False, fixed_comp=None):
        """Pomocnicza funkcja do rysowania koloryzowanej powierzchni."""

        # Przygotowanie macierzy kolorów na podstawie współrzędnych
        if swap_axes and fixed_comp == "G":  # Płaszczyzny stałego G
            R_map = X
            G_map = Y
            B_map = Z
        elif swap_axes and fixed_comp == "R":  # Płaszczyzny stałego R
            R_map = X
            G_map = Y
            B_map = Z
        else:  # Płaszczyzny stałego B
            R_map = X
            G_map = Y
            B_map = Z

        # Normalizacja do [0, 1] dla Matplotlib
        R_norm = R_map / 255.0
        G_norm = G_map / 255.0
        B_norm = B_map / 255.0

        colors = np.stack([R_norm, G_norm, B_norm], axis=-1)

        # Wyrysowanie
        if swap_axes and fixed_comp == "G":  # X i Z zamienione na R i B
            ax.plot_surface(
                R_map,
                G_map,
                B_map,
                facecolors=colors,
                shade=False,
                rstride=1,
                cstride=1,
                antialiased=False,
            )
        elif swap_axes and fixed_comp == "R":  # Y i Z zamienione na G i B
            ax.plot_surface(
                R_map,
                G_map,
                B_map,
                facecolors=colors,
                shade=False,
                rstride=1,
                cstride=1,
                antialiased=False,
            )
        else:  # Zmienione jak jest
            ax.plot_surface(
                X,
                Y,
                Z,
                facecolors=colors,
                shade=False,
                rstride=1,
                cstride=1,
                antialiased=False,
            )

    def update_rgb_cube(self):
        """Rysuje aktualny kolor jako punkt w kostce."""

        # Usunięcie poprzednich punktów/przekrojów
        for scatter in self.ax.collections:
            if isinstance(scatter, matplotlib.collections.PathCollection):
                scatter.remove()
        for poly in self.ax.collections:
            if hasattr(poly, "get_label") and poly.get_label() == "section":
                poly.remove()

        R, G, B = self.current_rgb_int

        # Rysowanie aktualnego koloru
        self.ax.scatter(
            R, G, B, color=f"#{R:02x}{G:02x}{B:02x}", s=100, label="Aktualny Kolor"
        )

        # Ponowne rysowanie przekroju, jeśli był aktywny
        if hasattr(self, "_section_plot"):
            self._draw_section(self.section_var.get())

        self.canvas.draw()

    def _draw_section(self, value):
        """Rysuje przekrój kostki (płaszczyznę stałego R, G lub B)."""

        # Usunięcie poprzednich przekrojów
        for poly in self.ax.collections:
            if hasattr(poly, "get_label") and poly.get_label() == "section":
                poly.remove()

        val = int(self.section_var.get())
        section = self.section_type.get()

        # Tworzenie siatki dla przekroju (większa rozdzielczość dla płynniejszego koloru)
        resolution = 50
        coord = np.linspace(0, 255, resolution)
        C1, C2 = np.meshgrid(coord, coord)

        if section == "R":
            X, Y, Z = np.full_like(C1, val), C1, C2
            R_map, G_map, B_map = X, Y, Z

        elif section == "G":
            X, Y, Z = C1, np.full_like(C1, val), C2
            R_map, G_map, B_map = X, Y, Z

        elif section == "B":
            X, Y, Z = C1, C2, np.full_like(C1, val)
            R_map, G_map, B_map = X, Y, Z

        # Koloryzacja przekroju
        R_norm = R_map / 255.0
        G_norm = G_map / 255.0
        B_norm = B_map / 255.0
        colors = np.stack([R_norm, G_norm, B_norm], axis=-1)

        # Rysowanie przekroju
        self._section_plot = self.ax.plot_surface(
            X,
            Y,
            Z,
            facecolors=colors,
            shade=False,
            rstride=2,
            cstride=2,
            antialiased=False,
            alpha=0.8,
            label="section",
            zorder=10,
        )
        self.canvas.draw()


if __name__ == "__main__":
    app = ColorApp()
    app.mainloop()
