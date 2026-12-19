### Gestión de Datos - Torneo Interno Praelium Australis 2026 (GDTPA)
### Licencia GNU GPL 3.0 - Versión prototipo 0.1.0 (SemVer)
### Contacto: alexis.guerrero@ug.uchile.cl | GitHub: mapacheag

import ctypes
import datetime
import html
import itertools
import math
import os
import pickle
import random as rd
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd

try:
    from PIL import Image, ImageTk
    PIL_DISPONIBLE = True
except ImportError:
    PIL_DISPONIBLE = False


### Ajuste de DPI en Windows y constantes visuales

if sys.platform.startswith("win"):
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
        except Exception:
            pass

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_LOGO_PNG = os.path.join(ROOT_DIR, "assets", "images", "logo_PA.png")
RUTA_ICONOS = [
    os.path.join(ROOT_DIR, "assets", "icons", "logo_pa.ico"),
    os.path.join(ROOT_DIR, "assets", "icons", "logo_PA.ico"),
]
RUTA_INTERNO_HTML = os.path.join(ROOT_DIR, "interno.html")

BG_MAIN = "#262626"
BG_CARD = "#1e1e1e"
BG_DARK = "#151515"
BORDER_COLOR = "#444444"
ACCENT = "#E86509"
ACCENT_HOVER = "#ff7e23"
TEXT_WHITE = "#ffffff"
TEXT_MUTED = "#bbbbbb"
GREEN_BG = "#1e3a24"
GREEN_FG = "#73e68c"
FONT_FAMILY = "Georgia"
BYE_LABEL = "BYE (Pasa Libre)"
TITULO_TORNEO = "Torneo Interno de Espada Larga - Año 2026"


### Utilidades generales

def sugerir_capacidades(n: int) -> list[int]:
    if n < 3:
        return [n] if n >= 2 else []
    mejor = None
    for a in range(n // 4, -1, -1):
        for b in range((n - 4 * a) // 5, -1, -1):
            resto = n - 4 * a - 5 * b
            if resto % 3 == 0:
                c = resto // 3
                clave = (a, b, c)
                if mejor is None or clave > mejor:
                    mejor = clave
    if mejor is None:
        return [n]
    a, b, c = mejor
    return [4] * a + [5] * b + [3] * c


def generar_orden_bracket(n: int) -> list[int]:
    if n == 1:
        return [1]
    mitad = generar_orden_bracket(n // 2)
    return [val for semilla in mitad for val in (semilla, n + 1 - semilla)]


def nombre_fase_eliminatoria(ronda: int) -> str:
    if ronda == 1:
        return "FINAL"
    if ronda == 2:
        return "SEMIFINALES"
    if ronda == 3:
        return "CUARTOS DE FINAL"
    if ronda == 4:
        return "OCTAVOS DE FINAL"
    return f"RONDA DE {2 ** ronda}"


def aplicar_icono(ventana: tk.Tk | tk.Toplevel) -> None:
    if sys.platform.startswith("win"):
        for ruta in RUTA_ICONOS:
            if os.path.exists(ruta):
                try:
                    ventana.iconbitmap(ruta)
                    return
                except Exception:
                    pass
    elif os.path.exists(RUTA_LOGO_PNG):
        try:
            icono = tk.PhotoImage(file=RUTA_LOGO_PNG)
            ventana.iconphoto(True, icono)
            ventana._icono_ref = icono
        except Exception:
            pass


def cargar_logo(max_alto: int):
    if not os.path.exists(RUTA_LOGO_PNG):
        return None
    try:
        if PIL_DISPONIBLE:
            img = Image.open(RUTA_LOGO_PNG)
            ratio = max_alto / img.height
            nuevo_ancho = max(1, int(img.width * ratio))
            resample = getattr(Image, "Resampling", Image).LANCZOS
            img = img.resize((nuevo_ancho, max_alto), resample)
            return ImageTk.PhotoImage(img)
        return tk.PhotoImage(file=RUTA_LOGO_PNG)
    except Exception:
        return None


def enlazar_scroll(canvas: tk.Canvas) -> None:
    def _on_mousewheel(event):
        if event.delta:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_linux_up(_event):
        canvas.yview_scroll(-1, "units")

    def _on_linux_down(_event):
        canvas.yview_scroll(1, "units")

    def _bind(_event):
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", _on_linux_up)
        canvas.bind_all("<Button-5>", _on_linux_down)

    def _unbind(_event):
        canvas.unbind_all("<MouseWheel>")
        canvas.unbind_all("<Button-4>")
        canvas.unbind_all("<Button-5>")

    canvas.bind("<Enter>", _bind)
    canvas.bind("<Leave>", _unbind)


def crear_boton_naranjo(parent, texto, comando, size=11, bold=True, **kwargs) -> tk.Button:
    peso = "bold" if bold else "normal"
    return tk.Button(
        parent,
        text=texto,
        command=comando,
        font=(FONT_FAMILY, size, peso),
        bg=ACCENT,
        fg=TEXT_WHITE,
        activebackground=ACCENT_HOVER,
        activeforeground=TEXT_WHITE,
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        **kwargs,
    )


def crear_boton_oscuro(parent, texto, comando, size=11, bold=False, **kwargs) -> tk.Button:
    peso = "bold" if bold else "normal"
    return tk.Button(
        parent,
        text=texto,
        command=comando,
        font=(FONT_FAMILY, size, peso),
        bg=BG_CARD,
        fg=TEXT_WHITE,
        activebackground="#363636",
        activeforeground=TEXT_WHITE,
        highlightbackground=BORDER_COLOR,
        highlightthickness=1,
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        **kwargs,
    )


### Clases de lógica del torneo

class Esgrimista:
    def __init__(self, nombre: str):
        self.nombre = nombre
        self.puntaje: list[list[int]] = []

    @property
    def duelos_peleados(self) -> int:
        return len(self.puntaje)

    @property
    def puntaje_total(self) -> int:
        return sum(duelo[0] for duelo in self.puntaje)

    @property
    def intercambios_favorables(self) -> int:
        return sum(duelo[1] for duelo in self.puntaje)

    @property
    def intercambios_desfavorables(self) -> int:
        return sum(duelo[2] for duelo in self.puntaje)

    @property
    def intercambios_diferencia(self) -> int:
        return self.intercambios_favorables - self.intercambios_desfavorables

    @property
    def dobles_total(self) -> int:
        return sum(duelo[3] for duelo in self.puntaje)

    def __repr__(self) -> str:
        return self.nombre


class Duelo:
    def __init__(self, esgrimista_a: Esgrimista, esgrimista_b: Esgrimista):
        self.esgrimista_a = esgrimista_a
        self.esgrimista_b = esgrimista_b
        self.puntos_a: int | None = None
        self.puntos_b: int | None = None
        self.dobles: int | None = None
        self.resuelto: bool = False

    def asignar_resultado(self, intercambios_a: int, intercambios_b: int, dobles: int) -> None:
        self.puntos_a = intercambios_a
        self.puntos_b = intercambios_b
        self.dobles = dobles
        self.resuelto = True

    def limpiar_resultado(self) -> None:
        self.puntos_a = None
        self.puntos_b = None
        self.dobles = None
        self.resuelto = False

    def __repr__(self) -> str:
        return f"{self.esgrimista_a.nombre} vs {self.esgrimista_b.nombre}"


class Grupo:
    def __init__(self, numero: int | str, capacidad: int):
        self.numero = numero
        self.capacidad = capacidad
        self.integrantes: list[Esgrimista] = []
        self.duelos: list[Duelo] = []

    def agregar_esgrimista(self, esgrimista: Esgrimista) -> None:
        if len(self.integrantes) >= self.capacidad:
            raise RuntimeError(f"El Grupo {self.numero} ya está lleno.")
        self.integrantes.append(esgrimista)

    def generar_duelos(self) -> None:
        n = len(self.integrantes)
        if n < 2:
            self.duelos = []
            return
        if n == 3:
            orden = [(0, 1), (1, 2), (0, 2)]
        elif n == 4:
            orden = [(0, 3), (1, 2), (0, 2), (1, 3), (2, 3), (0, 1)]
        elif n == 5:
            orden = [(0, 1), (2, 3), (4, 0), (1, 2), (4, 3), (0, 2), (1, 4), (3, 0), (2, 4), (3, 1)]
        else:
            orden = list(itertools.combinations(range(n), 2))
        self.duelos = [Duelo(self.integrantes[i], self.integrantes[j]) for i, j in orden]

    def posiciones(self) -> list[Esgrimista]:
        return sorted(
            self.integrantes,
            key=lambda e: (e.puntaje_total, e.intercambios_diferencia, -e.dobles_total),
            reverse=True,
        )

    def __repr__(self) -> str:
        return f"Grupo {self.numero} ({len(self.integrantes)}/{self.capacidad})"


class TorneoInterno:
    def __init__(self):
        self.nombres_inscritos: list[str] = []
        self.esgrimistas: list[Esgrimista] = []
        self.capacidades_grupos: list[int] = []
        self.grupos: list[Grupo] = []
        self.cupos_fijos: int = 2
        self.cupos_terceros: int = 0
        self.grupos_clasificacion: list[Grupo] = []
        self.orden_clasificados_usado: list[str] = []
        self.resultados_eliminatorias: dict[str, dict[str, int]] = {}

    def _asegurar_atributos_clasificacion(self) -> None:
        if not hasattr(self, "grupos_clasificacion"):
            self.grupos_clasificacion = []
        if not hasattr(self, "orden_clasificados_usado"):
            self.orden_clasificados_usado = []
        if not hasattr(self, "cupos_fijos"):
            self.cupos_fijos = 2
        if not hasattr(self, "cupos_terceros"):
            self.cupos_terceros = 0

    def cargar_inscritos_csv(self, ruta_csv: str) -> list[str]:
        df = pd.read_csv(ruta_csv)
        df.columns = df.columns.str.strip()
        if "Nombres" in df.columns:
            col = "Nombres"
        elif "Nombre" in df.columns:
            col = "Nombre"
        else:
            raise ValueError("El CSV debe tener una columna llamada 'Nombres' o 'Nombre'.")
        nombres = [str(n).strip() for n in df[col].dropna() if str(n).strip()]
        if len(nombres) < 2:
            raise ValueError("Se requieren al menos 2 inscritos válidos.")
        self.nombres_inscritos = nombres
        return nombres

    def generar_grupos_aleatorios(self, capacidades: list[int]) -> None:
        if sum(capacidades) != len(self.nombres_inscritos):
            raise ValueError(
                f"La suma de cupos ({sum(capacidades)}) no coincide con los inscritos ({len(self.nombres_inscritos)})."
            )
        self.capacidades_grupos = capacidades
        self.esgrimistas = [Esgrimista(nombre) for nombre in self.nombres_inscritos]
        self.grupos_clasificacion = []
        self.orden_clasificados_usado = []
        self.resultados_eliminatorias = {}
        mezcla = self.esgrimistas.copy()
        rd.shuffle(mezcla)

        self.grupos = []
        cursor = 0
        for num, cap in enumerate(capacidades, start=1):
            grupo = Grupo(num, cap)
            for esg in mezcla[cursor : cursor + cap]:
                grupo.agregar_esgrimista(esg)
            grupo.generar_duelos()
            self.grupos.append(grupo)
            cursor += cap

    def _recalcular_puntajes_grupos(self, grupos: list[Grupo]) -> None:
        vistos = set()
        for grupo in grupos:
            for esg in grupo.integrantes:
                if id(esg) not in vistos:
                    vistos.add(id(esg))
                    esg.puntaje = []
        for grupo in grupos:
            for duelo in grupo.duelos:
                if not duelo.resuelto:
                    continue
                pa = duelo.puntos_a
                pb = duelo.puntos_b
                dob = duelo.dobles or 0
                if pa > pb:
                    pts_a, pts_b = 3, 0
                elif pb > pa:
                    pts_a, pts_b = 0, 3
                else:
                    pts_a, pts_b = 1, 1
                penalizacion = 0
                duelo.esgrimista_a.puntaje.append([pts_a - penalizacion, pa, pb, dob])
                duelo.esgrimista_b.puntaje.append([pts_b - penalizacion, pb, pa, dob])

    def recalcular_puntajes(self) -> None:
        self._asegurar_atributos_clasificacion()
        for esg in self.esgrimistas:
            esg.puntaje = []
        self._recalcular_puntajes_grupos(self.grupos)
        self._recalcular_puntajes_grupos(self.grupos_clasificacion)

    def obtener_clasificados(self) -> list[Esgrimista]:
        self._asegurar_atributos_clasificacion()
        clasificados: list[Esgrimista] = []
        candidatos_terceros: list[Esgrimista] = []

        for grupo in self.grupos:
            pos = grupo.posiciones()
            for esg in pos[: self.cupos_fijos]:
                clasificados.append(esg)
            if self.cupos_terceros > 0 and len(pos) > self.cupos_fijos:
                candidatos_terceros.append(pos[self.cupos_fijos])

        if self.cupos_terceros > 0:
            candidatos_terceros.sort(
                key=lambda e: (e.puntaje_total, e.intercambios_diferencia, -e.dobles_total),
                reverse=True,
            )
            clasificados.extend(candidatos_terceros[: self.cupos_terceros])

        clasificados.sort(
            key=lambda e: (e.puntaje_total, e.intercambios_diferencia, -e.dobles_total),
            reverse=True,
        )
        return clasificados

    def usa_clasificacion_semifinales(self) -> bool:
        self._asegurar_atributos_clasificacion()
        return len(self.obtener_clasificados()) == 6 and self.cupos_terceros == 0

    def grupo_esta_completo(self, grupo: Grupo) -> bool:
        return bool(grupo.duelos) and all(d.resuelto for d in grupo.duelos)

    def hay_resultados_grupos(self) -> bool:
        return any(d.resuelto for g in self.grupos for d in g.duelos)

    def hay_resultados_clasificacion(self) -> bool:
        self._asegurar_atributos_clasificacion()
        return any(d.resuelto for g in self.grupos_clasificacion for d in g.duelos)

    def sortear_grupos_clasificacion(self) -> None:
        self._asegurar_atributos_clasificacion()
        self.recalcular_puntajes()
        clasificados = self.obtener_clasificados()
        if len(clasificados) != 6:
            raise ValueError("Se requieren exactamente 6 clasificados para armar los Grupos I y II.")

        integrantes_i: list[Esgrimista] = []
        integrantes_ii: list[Esgrimista] = []
        for idx in range(0, 6, 2):
            primero = Esgrimista(clasificados[idx].nombre)
            segundo = Esgrimista(clasificados[idx + 1].nombre)
            if rd.choice([True, False]):
                integrantes_i.append(primero)
                integrantes_ii.append(segundo)
            else:
                integrantes_ii.append(primero)
                integrantes_i.append(segundo)

        grupo_i = Grupo("I", 3)
        for esg in integrantes_i:
            grupo_i.agregar_esgrimista(esg)
        grupo_i.generar_duelos()

        grupo_ii = Grupo("II", 3)
        for esg in integrantes_ii:
            grupo_ii.agregar_esgrimista(esg)
        grupo_ii.generar_duelos()

        self.grupos_clasificacion = [grupo_i, grupo_ii]
        self.orden_clasificados_usado = [e.nombre for e in clasificados]
        self.resultados_eliminatorias = {}

    def _obtener_semifinalistas_por_grupos(self) -> tuple[str, bool, str, bool, str, bool, str, bool]:
        if len(self.grupos_clasificacion) != 2:
            return ("1° Grupo I", False, "2° Grupo II", False, "1° Grupo II", False, "2° Grupo I", False)

        grupo_i, grupo_ii = self.grupos_clasificacion
        if self.grupo_esta_completo(grupo_i):
            pos_i = grupo_i.posiciones()
            g1_p1, g1_p1_r = pos_i[0].nombre, True
            g1_p2, g1_p2_r = pos_i[1].nombre, True
        else:
            g1_p1, g1_p1_r = "1° Grupo I", False
            g1_p2, g1_p2_r = "2° Grupo I", False

        if self.grupo_esta_completo(grupo_ii):
            pos_ii = grupo_ii.posiciones()
            g2_p1, g2_p1_r = pos_ii[0].nombre, True
            g2_p2, g2_p2_r = pos_ii[1].nombre, True
        else:
            g2_p1, g2_p1_r = "1° Grupo II", False
            g2_p2, g2_p2_r = "2° Grupo II", False

        return g1_p1, g1_p1_r, g2_p2, g2_p2_r, g2_p1, g2_p1_r, g1_p2, g1_p2_r

    def _construir_origen_esgrimistas(self) -> dict[str, str]:
        origen = {}
        for g in self.grupos:
            for idx, e in enumerate(g.posiciones(), start=1):
                origen[e.nombre] = f"{idx}° Grupo {g.numero}"
        return origen

    def _resolver_llave(
        self,
        clave: str,
        esg_a: str,
        esg_b: str,
        a_real: bool,
        b_real: bool,
    ) -> tuple[str | None, str | None, bool, bool, int | None, int | None, int | None]:
        if a_real and esg_b == BYE_LABEL:
            return esg_a, BYE_LABEL, True, False, None, None, None
        if b_real and esg_a == BYE_LABEL:
            return esg_b, BYE_LABEL, True, False, None, None, None
        res = self.resultados_eliminatorias.get(clave)
        if res and a_real and b_real:
            pa, pb, dob = res["pts_a"], res["pts_b"], res.get("dobles", 0)
            if pa > pb:
                return esg_a, esg_b, True, True, pa, pb, dob
            if pb > pa:
                return esg_b, esg_a, True, True, pa, pb, dob
            return None, None, False, False, pa, pb, dob
        return None, None, False, False, None, None, None

    def construir_cuadro_eliminatorio(self) -> dict | None:
        self._asegurar_atributos_clasificacion()
        clasificados = self.obtener_clasificados()
        n_clasificados = len(clasificados)
        if n_clasificados < 2:
            return None

        if self.usa_clasificacion_semifinales():
            s1_a, s1_ar, s1_b, s1_br, s2_a, s2_ar, s2_b, s2_br = self._obtener_semifinalistas_por_grupos()
            n_rondas = 2
            n_slots = 4
            fases: dict[int, list[dict]] = {}

            parejas_semis = [
                (1, s1_a, s1_b, s1_ar, s1_br),
                (2, s2_a, s2_b, s2_ar, s2_br),
            ]
            semis = []
            for num_llave, a, b, a_real, b_real in parejas_semis:
                clave = f"2_{num_llave}"
                gan, perd, gan_r, perd_r, pa, pb, dob = self._resolver_llave(clave, a, b, a_real, b_real)
                semis.append({
                    "clave": clave,
                    "llave": num_llave,
                    "ronda": 2,
                    "a": a,
                    "b": b,
                    "a_real": a_real,
                    "b_real": b_real,
                    "es_bye": False,
                    "pts_a": pa,
                    "pts_b": pb,
                    "dobles": dob,
                    "ganador": gan,
                    "perdedor": perd,
                    "ganador_real": gan_r,
                    "perdedor_real": perd_r,
                })
            fases[2] = semis

            m1, m2 = semis[0], semis[1]
            fin_a, fin_ar = (m1["ganador"], m1["ganador_real"]) if m1["ganador"] else (f"Ganador Llave {m1['llave']}", False)
            fin_b, fin_br = (m2["ganador"], m2["ganador_real"]) if m2["ganador"] else (f"Ganador Llave {m2['llave']}", False)
            clave_f = "1_1"
            gan_f, perd_f, gan_fr, perd_fr, pa_f, pb_f, dob_f = self._resolver_llave(clave_f, fin_a, fin_b, fin_ar, fin_br)
            fases[1] = [{
                "clave": clave_f,
                "llave": 1,
                "ronda": 1,
                "a": fin_a,
                "b": fin_b,
                "a_real": fin_ar,
                "b_real": fin_br,
                "es_bye": False,
                "pts_a": pa_f,
                "pts_b": pb_f,
                "dobles": dob_f,
                "ganador": gan_f,
                "perdedor": perd_f,
                "ganador_real": gan_fr,
                "perdedor_real": perd_fr,
            }]

            p1, p1_r = (m1["perdedor"], m1["perdedor_real"]) if m1["perdedor"] else ("Perdedor Semifinal 1", False)
            p2, p2_r = (m2["perdedor"], m2["perdedor_real"]) if m2["perdedor"] else ("Perdedor Semifinal 2", False)
            clave_b = "BRONCE_1"
            gan_b, perd_b, gan_br, perd_br, pa_b, pb_b, dob_b = self._resolver_llave(clave_b, p1, p2, p1_r, p2_r)
            llave_bronce = {
                "clave": clave_b,
                "llave": 1,
                "ronda": "BRONCE",
                "a": p1,
                "b": p2,
                "a_real": p1_r,
                "b_real": p2_r,
                "es_bye": False,
                "pts_a": pa_b,
                "pts_b": pb_b,
                "dobles": dob_b,
                "ganador": gan_b,
                "perdedor": perd_b,
                "ganador_real": gan_br,
                "perdedor_real": perd_br,
            }

            return {
                "n_rondas": n_rondas,
                "n_slots": n_slots,
                "clasificados": clasificados,
                "origen": self._construir_origen_esgrimistas(),
                "fases": fases,
                "bronce": llave_bronce,
                "usa_clasificacion": True,
                "grupos_clasificacion": self.grupos_clasificacion,
            }

        n_rondas = math.ceil(math.log2(n_clasificados))
        n_slots = 2 ** n_rondas

        nombres_semilla = [e.nombre for e in clasificados]
        while len(nombres_semilla) < n_slots:
            nombres_semilla.append(BYE_LABEL)

        orden = generar_orden_bracket(n_slots)
        emparejamientos = [nombres_semilla[i - 1] for i in orden]

        fases = {}
        fase_inicial = []
        for idx in range(0, n_slots, 2):
            num_llave = idx // 2 + 1
            a, b = emparejamientos[idx], emparejamientos[idx + 1]
            a_real = a != BYE_LABEL
            b_real = b != BYE_LABEL
            es_bye = (a == BYE_LABEL) or (b == BYE_LABEL)
            clave = f"{n_rondas}_{num_llave}"
            gan, perd, gan_r, perd_r, pa, pb, dob = self._resolver_llave(clave, a, b, a_real, b_real)
            fase_inicial.append({
                "clave": clave,
                "llave": num_llave,
                "ronda": n_rondas,
                "a": a,
                "b": b,
                "a_real": a_real,
                "b_real": b_real,
                "es_bye": es_bye,
                "pts_a": pa,
                "pts_b": pb,
                "dobles": dob,
                "ganador": gan,
                "perdedor": perd,
                "ganador_real": gan_r,
                "perdedor_real": perd_r,
            })
        fases[n_rondas] = fase_inicial

        llave_bronce = None
        for ronda in range(n_rondas - 1, 0, -1):
            previos = fases[ronda + 1]
            actuales = []
            for idx in range(0, len(previos), 2):
                num_llave = idx // 2 + 1
                m1, m2 = previos[idx], previos[idx + 1]

                if m1["ganador"]:
                    a, a_real = m1["ganador"], m1["ganador_real"]
                else:
                    a, a_real = f"Ganador Llave {m1['llave']}", False

                if m2["ganador"]:
                    b, b_real = m2["ganador"], m2["ganador_real"]
                else:
                    b, b_real = f"Ganador Llave {m2['llave']}", False

                clave = f"{ronda}_{num_llave}"
                es_bye = (a == BYE_LABEL) or (b == BYE_LABEL)
                gan, perd, gan_r, perd_r, pa, pb, dob = self._resolver_llave(clave, a, b, a_real, b_real)
                actuales.append({
                    "clave": clave,
                    "llave": num_llave,
                    "ronda": ronda,
                    "a": a,
                    "b": b,
                    "a_real": a_real,
                    "b_real": b_real,
                    "es_bye": es_bye,
                    "pts_a": pa,
                    "pts_b": pb,
                    "dobles": dob,
                    "ganador": gan,
                    "perdedor": perd,
                    "ganador_real": gan_r,
                    "perdedor_real": perd_r,
                })

                if ronda == 1:
                    p1 = m1["perdedor"] if m1["perdedor"] else "Perdedor Semifinal 1"
                    p1_real = m1["perdedor_real"] if m1["perdedor"] else False
                    p2 = m2["perdedor"] if m2["perdedor"] else "Perdedor Semifinal 2"
                    p2_real = m2["perdedor_real"] if m2["perdedor"] else False
                    clave_b = "BRONCE_1"
                    es_bye_b = (p1 == BYE_LABEL) or (p2 == BYE_LABEL)
                    gan_b, perd_b, gan_br, perd_br, pa_b, pb_b, dob_b = self._resolver_llave(
                        clave_b, p1, p2, p1_real, p2_real
                    )
                    llave_bronce = {
                        "clave": clave_b,
                        "llave": 1,
                        "ronda": "BRONCE",
                        "a": p1,
                        "b": p2,
                        "a_real": p1_real,
                        "b_real": p2_real,
                        "es_bye": es_bye_b,
                        "pts_a": pa_b,
                        "pts_b": pb_b,
                        "dobles": dob_b,
                        "ganador": gan_b,
                        "perdedor": perd_b,
                        "ganador_real": gan_br,
                        "perdedor_real": perd_br,
                    }
            fases[ronda] = actuales

        return {
            "n_rondas": n_rondas,
            "n_slots": n_slots,
            "clasificados": clasificados,
            "origen": self._construir_origen_esgrimistas(),
            "fases": fases,
            "bronce": llave_bronce,
            "usa_clasificacion": False,
            "grupos_clasificacion": [],
        }

    def exportar_interno_html(self, ruta_salida: str = RUTA_INTERNO_HTML) -> None:
        self.recalcular_puntajes()
        clasificados_set = set(self.obtener_clasificados())

        html_grupos = ""
        html_duelos = ""
        if self.grupos:
            for grupo in self.grupos:
                filas_pos = ""
                for pos, esg in enumerate(grupo.posiciones(), start=1):
                    es_clas = esg in clasificados_set
                    clase_fila = ' class="clasificado"' if es_clas else ""
                    estado = "Clasificado" if es_clas else ""
                    filas_pos += (
                        f"<tr{clase_fila}>"
                        f"<td>{pos}</td>"
                        f"<td class=\"col-nombre\">{html.escape(esg.nombre)}</td>"
                        f"<td>{esg.puntaje_total}</td>"
                        f"<td>{esg.intercambios_diferencia:+d}</td>"
                        f"<td>{esg.dobles_total}</td>"
                        f"<td>{estado}</td>"
                        f"</tr>\n"
                    )

                html_grupos += f"""
                <div class="contenedor-bloque">
                    <h3 class="titulo-seccion">Grupo {grupo.numero}</h3>
                    <div class="tabla-responsive">
                        <table class="tabla-liga">
                            <thead>
                                <tr>
                                    <th class="col-corta">Pos</th>
                                    <th>Esgrimista</th>
                                    <th class="col-corta">Pts</th>
                                    <th class="col-corta">Dif</th>
                                    <th class="col-corta">Dobles</th>
                                    <th class="col-estado">Estado</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filas_pos}
                            </tbody>
                        </table>
                    </div>
                </div>"""

                filas_d = ""
                for d in grupo.duelos:
                    pa = "-" if d.puntos_a is None else str(d.puntos_a)
                    dob = "-" if d.dobles is None else str(d.dobles)
                    pb = "-" if d.puntos_b is None else str(d.puntos_b)
                    filas_d += (
                        f'<tr class="fila-duelo">'
                        f"<td>{html.escape(d.esgrimista_a.nombre)}</td>"
                        f'<td class="casilla-resultado">{pa}</td>'
                        f'<td class="casilla-resultado">{dob}</td>'
                        f'<td class="casilla-resultado">{pb}</td>'
                        f"<td>{html.escape(d.esgrimista_b.nombre)}</td>"
                        f"</tr>\n"
                    )

                html_duelos += f"""
                <div class="contenedor-bloque contenedor-grupo-duelos">
                    <h3 class="titulo-seccion">Duelos - Grupo {grupo.numero}</h3>
                    <div class="tabla-responsive">
                        <table class="tabla-liga">
                            <thead>
                                <tr>
                                    <th>Esgrimista 1</th>
                                    <th class="col-corta">Pts</th>
                                    <th class="col-corta">Dobles</th>
                                    <th class="col-corta">Pts</th>
                                    <th>Esgrimista 2</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filas_d}
                            </tbody>
                        </table>
                    </div>
                </div>"""
        else:
            html_grupos = '<p class="mensaje-vacio">Aún no se han configurado los grupos.</p>'

        cuadro = self.construir_cuadro_eliminatorio()
        html_eliminatoria = ""
        if cuadro:
            filas_siembra = ""
            for seed, esg in enumerate(cuadro["clasificados"], start=1):
                origen = cuadro["origen"].get(esg.nombre, "")
                filas_siembra += (
                    f'<tr class="clasificado">'
                    f"<td>#{seed}</td>"
                    f'<td class="col-nombre">{html.escape(esg.nombre)}</td>'
                    f"<td>{html.escape(origen)}</td>"
                    f"<td>{esg.puntaje_total}</td>"
                    f"<td>{esg.intercambios_diferencia:+d}</td>"
                    f"<td>{esg.dobles_total}</td>"
                    f"</tr>\n"
                )

            html_clasificacion = ""
            if cuadro.get("usa_clasificacion"):
                contenido_clasif = ""
                if cuadro["grupos_clasificacion"]:
                    for g_clas in cuadro["grupos_clasificacion"]:
                        filas_gc = ""
                        for pos, esg in enumerate(g_clas.posiciones(), start=1):
                            es_clas = pos <= 2
                            clase_fila = ' class="clasificado"' if es_clas else ""
                            estado = "Clasificado" if es_clas else ""
                            filas_gc += (
                                f"<tr{clase_fila}>"
                                f"<td>{pos}</td>"
                                f'<td class="col-nombre">{html.escape(esg.nombre)}</td>'
                                f"<td>{esg.puntaje_total}</td>"
                                f"<td>{esg.intercambios_diferencia:+d}</td>"
                                f"<td>{esg.dobles_total}</td>"
                                f"<td>{estado}</td>"
                                f"</tr>\n"
                            )

                        filas_dc = ""
                        for d in g_clas.duelos:
                            pa = "-" if d.puntos_a is None else str(d.puntos_a)
                            dob = "-" if d.dobles is None else str(d.dobles)
                            pb = "-" if d.puntos_b is None else str(d.puntos_b)
                            filas_dc += (
                                f'<tr class="fila-duelo">'
                                f"<td>{html.escape(d.esgrimista_a.nombre)}</td>"
                                f'<td class="casilla-resultado">{pa}</td>'
                                f'<td class="casilla-resultado">{dob}</td>'
                                f'<td class="casilla-resultado">{pb}</td>'
                                f"<td>{html.escape(d.esgrimista_b.nombre)}</td>"
                                f"</tr>\n"
                            )

                        contenido_clasif += f"""
                <div class="contenedor-bloque">
                    <h3 class="titulo-seccion">Grupo {g_clas.numero}</h3>
                    <div class="tabla-responsive">
                        <table class="tabla-liga">
                            <thead>
                                <tr>
                                    <th class="col-corta">Pos</th>
                                    <th>Esgrimista</th>
                                    <th class="col-corta">Pts</th>
                                    <th class="col-corta">Dif</th>
                                    <th class="col-corta">Dobles</th>
                                    <th class="col-estado">Estado</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filas_gc}
                            </tbody>
                        </table>
                    </div>
                </div>
                <div class="contenedor-bloque">
                    <h3 class="titulo-seccion">Duelos - Grupo {g_clas.numero}</h3>
                    <div class="tabla-responsive">
                        <table class="tabla-liga">
                            <thead>
                                <tr>
                                    <th>Esgrimista 1</th>
                                    <th class="col-corta">Pts</th>
                                    <th class="col-corta">Dobles</th>
                                    <th class="col-corta">Pts</th>
                                    <th>Esgrimista 2</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filas_dc}
                            </tbody>
                        </table>
                    </div>
                </div>"""
                else:
                    contenido_clasif = '<p class="mensaje-vacio">Aún no se han sorteado los grupos de Clasificación a Semifinales.</p>'

                html_clasificacion = f"""
            <h3 class="titulo-subetapa">Clasificación a Semifinales</h3>
            {contenido_clasif}"""

            cols_bracket = ""
            for ronda in range(cuadro["n_rondas"], 0, -1):
                titulo_ronda = nombre_fase_eliminatoria(ronda)
                tarjetas = ""
                for m in cuadro["fases"][ronda]:
                    cls_a = "esgrimista ganador" if m["ganador"] == m["a"] and m["a_real"] else "esgrimista"
                    cls_b = "esgrimista ganador" if m["ganador"] == m["b"] and m["b_real"] else "esgrimista"
                    score_a = "" if m["pts_a"] is None else f'<span class="score">{m["pts_a"]}</span>'
                    score_b = "" if m["pts_b"] is None else f'<span class="score">{m["pts_b"]}</span>'
                    tarjetas += f"""
                    <div class="duelo-card">
                        <div class="{cls_a}"><span class="nombre-br">{html.escape(m["a"])}</span>{score_a}</div>
                        <div class="{cls_b}"><span class="nombre-br">{html.escape(m["b"])}</span>{score_b}</div>
                    </div>"""
                cols_bracket += f"""
                <div class="ronda">
                    <div class="header-ronda">{titulo_ronda}</div>
                    {tarjetas}
                </div>"""

            html_bronce = ""
            b = cuadro["bronce"]
            if b:
                cls_ba = "esgrimista ganador" if b["ganador"] == b["a"] and b["a_real"] else "esgrimista"
                cls_bb = "esgrimista ganador" if b["ganador"] == b["b"] and b["b_real"] else "esgrimista"
                sc_ba = "" if b["pts_a"] is None else f'<span class="score">{b["pts_a"]}</span>'
                sc_bb = "" if b["pts_b"] is None else f'<span class="score">{b["pts_b"]}</span>'
                html_bronce = f"""
                <div class="bronce-box">
                    <div class="header-ronda">TERCER LUGAR</div>
                    <div class="duelo-card">
                        <div class="{cls_ba}"><span class="nombre-br">{html.escape(b["a"])}</span>{sc_ba}</div>
                        <div class="{cls_bb}"><span class="nombre-br">{html.escape(b["b"])}</span>{sc_bb}</div>
                    </div>
                </div>"""

            html_eliminatoria = f"""
            <h2 class="titulo-etapa">Fase Eliminatoria</h2>
            <div class="contenedor-bloque">
                <h3 class="titulo-seccion">Tabla de Clasificados</h3>
                <div class="tabla-responsive">
                    <table class="tabla-liga">
                        <thead>
                            <tr>
                                <th class="col-corta">Pos</th>
                                <th>Esgrimista</th>
                                <th>Origen</th>
                                <th class="col-corta">Pts</th>
                                <th class="col-corta">Dif</th>
                                <th class="col-corta">Dobles</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filas_siembra}
                        </tbody>
                    </table>
                </div>
            </div>
            {html_clasificacion}
            <div class="bracket-scroll">
                <div class="bracket-container">
                    {cols_bracket}
                </div>
            </div>
            {html_bronce}"""

        if self.cupos_terceros > 0:
            texto_clasificacion = (
                f"Los {self.cupos_fijos} primeros de cada grupo y los {self.cupos_terceros} mejores terceros "
                "(resaltados en verde) avanzan a la fase eliminatoria."
            )
        elif self.usa_clasificacion_semifinales():
            texto_clasificacion = (
                f"Los {self.cupos_fijos} primeros de cada grupo (resaltados en verde) avanzan a Clasificación a Semifinales, "
                "donde se distribuyen aleatoriamente por pares en Grupo I y Grupo II; los 2 mejores de cada uno pasan a Semifinales."
            )
        else:
            texto_clasificacion = (
                f"Los {self.cupos_fijos} primeros de cada grupo (resaltados en verde) avanzan a la fase eliminatoria."
            )

        actualizado = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        html_completo = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="30">
    <title>Torneo Interno - Liga Praelium Australis 2026</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Cardo:wght@400;700&display=swap" rel="stylesheet">
    <style>
        body {{
            background-color: #262626;
            color: #ffffff;
            font-family: 'Cardo', serif;
            margin: 0;
            padding: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .header-container {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 20px;
            margin-bottom: 20px;
            text-decoration: none;
            color: white;
        }}
        .logo-club {{ height: 90px; width: auto; }}
        .header-text h1 {{ margin: 0; font-size: 1.8rem; font-weight: 400; }}
        .header-text h2 {{ margin: 0; font-size: 1.4rem; font-weight: 400; color: #E86509; }}
        .boton-volver {{
            background-color: #E86509;
            color: #000;
            text-decoration: none;
            font-weight: bold;
            padding: 10px 20px;
            border-radius: 5px;
            margin-bottom: 10px;
            transition: 0.2s;
        }}
        .boton-volver:hover {{ background-color: #ff7e23; }}
        .actualizado {{
            font-size: 0.9rem;
            color: #bbbbbb;
            margin-bottom: 25px;
        }}
        .titulo-etapa {{
            width: 95%;
            max-width: 950px;
            color: #E86509;
            font-size: 1.7rem;
            margin: 30px 0 10px 0;
            text-align: center;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .titulo-subetapa {{
            width: 95%;
            max-width: 900px;
            color: #E86509;
            font-size: 1.45rem;
            margin: 22px 0 8px 0;
            text-align: center;
            text-transform: uppercase;
            letter-spacing: 0.8px;
        }}
        .contenedor-bloque {{
            width: 100%;
            max-width: 900px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .titulo-seccion {{
            width: 95%;
            max-width: 900px;
            color: #ffffff;
            font-size: 1.4rem;
            margin: 20px 0 10px 0;
            text-align: left;
            border-bottom: 2px solid #E86509;
            padding-bottom: 4px;
        }}
        .tabla-responsive {{
            width: 95%;
            max-width: 900px;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            box-shadow: 0 4px 10px rgba(0,0,0,0.5);
            border: 1px solid #444;
            margin-bottom: 22px;
        }}
        .tabla-liga {{
            border-collapse: collapse;
            width: 100%;
            min-width: 560px;
            background-color: #1e1e1e;
        }}
        .tabla-liga th {{
            background-color: #E86509;
            color: #000000;
            font-weight: 700;
            padding: 11px;
            text-align: center;
            font-size: 1rem;
        }}
        .tabla-liga td {{
            padding: 9px 12px;
            text-align: center;
            border-bottom: 1px solid #333;
        }}
        .tabla-liga tr:nth-child(even) {{ background-color: #262626; }}
        .tabla-liga tr.clasificado td {{
            background-color: #1e3a24;
            color: #73e68c;
            font-weight: bold;
        }}
        .col-nombre {{ text-align: left !important; }}
        .col-corta {{ width: 70px; }}
        .col-estado {{ width: 120px; }}
        .casilla-resultado {{ font-weight: bold; color: #E86509; background-color: #151515; }}
        .buscador-container {{
            width: 95%;
            max-width: 900px;
            margin: 10px 0 15px 0;
            display: flex;
            justify-content: center;
        }}
        #buscador {{
            width: 100%;
            max-width: 400px;
            padding: 10px 18px;
            font-size: 1rem;
            border-radius: 8px;
            border: 1px solid #E86509;
            background-color: #1e1e1e;
            color: white;
            font-family: 'Cardo', serif;
        }}
        #buscador:focus {{ outline: none; box-shadow: 0 0 8px rgba(232, 101, 9, 0.7); }}
        .bracket-scroll {{
            width: 95%;
            max-width: 1100px;
            overflow-x: auto;
            padding: 10px 0 20px 0;
        }}
        .bracket-container {{
            display: flex;
            flex-direction: row;
            justify-content: center;
            align-items: stretch;
            gap: 28px;
            min-width: fit-content;
            margin: 0 auto;
        }}
        .ronda {{
            display: flex;
            flex-direction: column;
            justify-content: space-around;
        }}
        .header-ronda {{
            color: #E86509;
            font-size: 1.05rem;
            font-weight: bold;
            text-align: center;
            margin-bottom: 14px;
            letter-spacing: 0.5px;
        }}
        .duelo-card {{
            display: flex;
            flex-direction: column;
            margin: 10px 0;
            border: 1px solid #444;
            border-radius: 4px;
            overflow: hidden;
            box-shadow: 0 3px 8px rgba(0,0,0,0.45);
        }}
        .esgrimista {{
            background-color: #1e1e1e;
            color: #ffffff;
            padding: 9px 12px;
            width: 230px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #333;
            font-size: 0.96rem;
        }}
        .esgrimista:last-child {{ border-bottom: none; }}
        .esgrimista.ganador {{
            background-color: #1e3a24;
            color: #73e68c;
            font-weight: bold;
        }}
        .nombre-br {{
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            padding-right: 10px;
        }}
        .score {{
            color: #E86509;
            font-weight: bold;
            min-width: 22px;
            text-align: right;
        }}
        .bronce-box {{
            margin: 15px 0 30px 0;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .mensaje-vacio {{ color: #bbbbbb; font-size: 1.05rem; }}
        .glosario {{
            width: 95%;
            max-width: 900px;
            margin: 25px 0 40px 0;
            color: #ffffff;
            font-size: 0.92rem;
            line-height: 1.6;
            text-align: left;
        }}
        .glosario h3 {{ margin: 0 0 8px 0; font-size: 1.1rem; }}
        .glosario p {{ margin: 4px 0; }}
        .destacado-naranjo {{ color: #E86509; font-weight: bold; }}
    </style>
</head>
<body>
    <a href="index.html" class="header-container">
        <img src="assets/images/logo_PA.png" alt="Logo PA" class="logo-club">
        <div class="header-text">
            <h1>Torneo Interno</h1>
            <h2>Espada Larga 2026</h2>
        </div>
    </a>
    <a href="index.html" class="boton-volver">← Volver al Inicio</a>
    <div class="actualizado">Última actualización: {actualizado}</div>

    <h2 class="titulo-etapa">Fase de Grupos - Posiciones</h2>
    {html_grupos}

    {html_eliminatoria}

    {"<h2 class='titulo-etapa'>Resultados por Grupo</h2><div class='buscador-container'><input type='text' id='buscador' onkeyup='filtrarDuelos()' placeholder='Buscar esgrimista...'></div>" if html_duelos else ""}
    {html_duelos}

    <div class="glosario">
        <h3>Glosario</h3>
        <p><strong>Pts:</strong> Puntaje acumulado en fase de grupos (Victoria: 3, Empate: 1, Derrota: 0; se descuenta 1 punto cada 3 dobles) <span class="destacado-naranjo">[más es mejor]</span></p>
        <p><strong>Dif:</strong> Diferencia acumulada entre intercambios a favor e intercambios en contra <span class="destacado-naranjo">[más es mejor]</span></p>
        <p><strong>Dobles:</strong> Cantidad total de dobles acumulados en fase de grupos <span class="destacado-naranjo">[menos es mejor]</span></p>
        <p><strong>Clasificación:</strong> {texto_clasificacion}</p>
    </div>

    <script>
        function filtrarDuelos() {{
            let input = document.getElementById('buscador');
            if (!input) return;
            let filter = input.value.toLowerCase();
            let contenedores = document.getElementsByClassName('contenedor-grupo-duelos');
            for (let i = 0; i < contenedores.length; i++) {{
                let filas = contenedores[i].getElementsByClassName('fila-duelo');
                let visible = false;
                for (let j = 0; j < filas.length; j++) {{
                    let texto = filas[j].textContent || filas[j].innerText;
                    if (texto.toLowerCase().indexOf(filter) > -1) {{
                        filas[j].style.display = "";
                        visible = true;
                    }} else {{
                        filas[j].style.display = "none";
                    }}
                }}
                contenedores[i].style.display = visible ? "" : "none";
            }}
        }}
    </script>
</body>
</html>"""

        with open(ruta_salida, "w", encoding="utf-8") as archivo:
            archivo.write(html_completo)


### Interfaz gráfica en Tkinter

class PantallaCarga:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry("980x620")
        self.root.minsize(840, 540)
        self.root.title("GDTPA - Torneo Interno Praelium Australis 2026")
        self.root.configure(bg=BG_MAIN)
        aplicar_icono(self.root)
        self._construir_estilos_ttk()
        self._construir_interfaz()

    def _construir_estilos_ttk(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "PA.Treeview",
            background=BG_CARD,
            foreground=TEXT_WHITE,
            fieldbackground=BG_CARD,
            rowheight=26,
            bordercolor=BORDER_COLOR,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "PA.Treeview.Heading",
            background=ACCENT,
            foreground="#000000",
            font=(FONT_FAMILY, 10, "bold"),
            relief="flat",
        )
        style.map("PA.Treeview.Heading", background=[("active", ACCENT_HOVER)])
        style.map("PA.Treeview", background=[("selected", "#3a3a3a")], foreground=[("selected", TEXT_WHITE)])

    def _construir_interfaz(self) -> None:
        marco = tk.Frame(self.root, bg=BG_MAIN)
        marco.pack(expand=True)

        self.logo_img = cargar_logo(170)
        if self.logo_img:
            tk.Label(marco, image=self.logo_img, bg=BG_MAIN).pack(pady=(0, 20))

        tk.Label(
            marco,
            text=TITULO_TORNEO,
            font=(FONT_FAMILY, 22, "bold"),
            bg=BG_MAIN,
            fg=TEXT_WHITE,
            justify=tk.CENTER,
        ).pack(pady=(0, 35))

        crear_boton_naranjo(
            marco,
            "Iniciar",
            self.iniciar_app,
            size=14,
            padx=45,
            pady=12,
        ).pack()

    def iniciar_app(self) -> None:
        for widget in self.root.winfo_children():
            widget.destroy()
        InterfazTorneoInterno(self.root)


class InterfazTorneoInterno:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GDTPA - Torneo Interno Praelium Australis 2026")
        self.root.configure(bg=BG_MAIN)
        self.torneo = TorneoInterno()
        self.logo_header = cargar_logo(64)
        self.git_en_curso = False
        self._construir_ventana_principal()

    def _construir_ventana_principal(self) -> None:
        header = tk.Frame(self.root, bg=BG_MAIN, pady=12)
        header.pack(fill=tk.X)

        inner_header = tk.Frame(header, bg=BG_MAIN)
        inner_header.pack()
        if self.logo_header:
            tk.Label(inner_header, image=self.logo_header, bg=BG_MAIN).pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(
            inner_header,
            text=TITULO_TORNEO,
            font=(FONT_FAMILY, 19, "bold"),
            bg=BG_MAIN,
            fg=TEXT_WHITE,
        ).pack(side=tk.LEFT)

        tk.Frame(self.root, bg=ACCENT, height=2).pack(fill=tk.X, padx=30)

        cuerpo = tk.Frame(self.root, bg=BG_MAIN, padx=30, pady=16)
        cuerpo.pack(fill=tk.BOTH, expand=True)

        marco_izq = tk.Frame(cuerpo, bg=BG_MAIN, padx=10)
        marco_izq.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(
            marco_izq,
            text="Configuración del Torneo",
            font=(FONT_FAMILY, 14, "bold"),
            bg=BG_MAIN,
            fg=ACCENT,
        ).pack(anchor=tk.W, pady=(0, 10))

        crear_boton_oscuro(
            marco_izq,
            "Cargar CSV de inscritos",
            self.cargar_csv,
            size=11,
            bold=True,
            pady=8,
        ).pack(fill=tk.X, pady=(0, 10))

        marco_resumen = tk.LabelFrame(
            marco_izq,
            text=" Inscritos y Grupos ",
            bg=BG_MAIN,
            fg=TEXT_WHITE,
            font=(FONT_FAMILY, 10, "bold"),
            bd=1,
            highlightbackground=BORDER_COLOR,
        )
        marco_resumen.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.texto_resumen = tk.Text(
            marco_resumen,
            height=6,
            width=34,
            bg=BG_CARD,
            fg=TEXT_WHITE,
            insertbackground=TEXT_WHITE,
            font=(FONT_FAMILY, 10),
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=10,
            pady=10,
        )
        self.texto_resumen.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.btn_config_grupos = crear_boton_naranjo(
            marco_izq,
            "Configurar y sortear grupos",
            self.abrir_ventana_grupos,
            size=11,
            pady=9,
            state=tk.DISABLED,
        )
        self.btn_config_grupos.pack(fill=tk.X, pady=(0, 8))

        self.btn_guardar_cfg = crear_boton_oscuro(
            marco_izq,
            "Exportar configuración / progreso",
            self.exportar_configuracion,
            size=10,
            bold=True,
            pady=7,
            state=tk.DISABLED,
        )
        self.btn_guardar_cfg.pack(fill=tk.X, pady=(0, 8))

        crear_boton_oscuro(
            marco_izq,
            "Importar configuración / progreso",
            self.importar_configuracion,
            size=10,
            bold=True,
            pady=7,
        ).pack(fill=tk.X)

        tk.Frame(cuerpo, bg=BORDER_COLOR, width=1).pack(side=tk.LEFT, fill=tk.Y, padx=18)

        marco_der = tk.Frame(cuerpo, bg=BG_MAIN, padx=10)
        marco_der.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(
            marco_der,
            text="Gestión en Vivo",
            font=(FONT_FAMILY, 14, "bold"),
            bg=BG_MAIN,
            fg=ACCENT,
        ).pack(anchor=tk.W, pady=(0, 16))

        self.btn_agregar_resultado = crear_boton_naranjo(
            marco_der,
            "Agregar Resultado",
            self.abrir_menu_resultados,
            size=14,
            pady=18,
            state=tk.DISABLED,
        )
        self.btn_agregar_resultado.pack(fill=tk.X, pady=(8, 16))

        self.btn_git = crear_boton_oscuro(
            marco_der,
            "Git",
            self.sincronizar_git,
            size=13,
            bold=True,
            pady=12,
        )
        self.btn_git.pack(fill=tk.X, pady=(0, 14))

        marco_estado = tk.Frame(marco_der, bg=BG_CARD, padx=14, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
        marco_estado.pack(fill=tk.X, pady=(8, 0))

        tk.Label(
            marco_estado,
            text="Estado de interno.html / Git:",
            font=(FONT_FAMILY, 10, "bold"),
            bg=BG_CARD,
            fg=TEXT_MUTED,
        ).pack(anchor=tk.W)

        self.lbl_git_status = tk.Label(
            marco_estado,
            text="Sin cambios pendientes de envío",
            font=(FONT_FAMILY, 11, "bold"),
            bg=BG_CARD,
            fg=TEXT_WHITE,
            wraplength=360,
            justify=tk.LEFT,
        )
        self.lbl_git_status.pack(anchor=tk.W, pady=(4, 0))

        self._refrescar_resumen()

    def _refrescar_resumen(self) -> None:
        self.texto_resumen.config(state=tk.NORMAL)
        self.texto_resumen.delete("1.0", tk.END)
        if not self.torneo.nombres_inscritos:
            self.texto_resumen.insert(tk.END, "Cargue un archivo .csv con los participantes del torneo")
        elif not self.torneo.grupos:
            texto = f"Total inscritos: {len(self.torneo.nombres_inscritos)}\n\n"
            for i, nombre in enumerate(self.torneo.nombres_inscritos, start=1):
                texto += f"{i}. {nombre}\n"
            self.texto_resumen.insert(tk.END, texto)
        else:
            texto = f"Total inscritos: {len(self.torneo.nombres_inscritos)} | Grupos: {len(self.torneo.grupos)}\n"
            if self.torneo.cupos_terceros > 0:
                texto += f"Clasifican: {self.torneo.cupos_fijos} por grupo + {self.torneo.cupos_terceros} mejores terceros\n\n"
            else:
                texto += f"Clasifican: {self.torneo.cupos_fijos} por grupo\n\n"
            for g in self.torneo.grupos:
                texto += f"GRUPO {g.numero} ({len(g.integrantes)} integrantes)\n"
                for e in g.integrantes:
                    texto += f"  - {e.nombre}\n"
                texto += "\n"
            self.texto_resumen.insert(tk.END, texto)
        self.texto_resumen.config(state=tk.DISABLED)

        hay_inscritos = bool(self.torneo.nombres_inscritos)
        hay_grupos = bool(self.torneo.grupos)
        self.btn_config_grupos.config(state=tk.NORMAL if hay_inscritos else tk.DISABLED)
        self.btn_guardar_cfg.config(state=tk.NORMAL if hay_grupos else tk.DISABLED)
        self.btn_agregar_resultado.config(state=tk.NORMAL if hay_grupos else tk.DISABLED)

    def cargar_csv(self) -> None:
        ruta = filedialog.askopenfilename(
            title="Seleccionar CSV de inscritos",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return
        try:
            self.torneo = TorneoInterno()
            self.torneo.cargar_inscritos_csv(ruta)
            self._refrescar_resumen()
        except Exception as e:
            messagebox.showerror("Error al cargar CSV", str(e), parent=self.root)

    def abrir_ventana_grupos(self) -> None:
        vent = tk.Toplevel(self.root)
        vent.title("Configurar Grupos")
        vent.geometry("460x270")
        vent.configure(bg=BG_MAIN, padx=22, pady=20)
        vent.transient(self.root)
        vent.grab_set()
        aplicar_icono(vent)

        total = len(self.torneo.nombres_inscritos)
        tk.Label(
            vent,
            text=f"Inscritos totales: {total}",
            font=(FONT_FAMILY, 12, "bold"),
            bg=BG_MAIN,
            fg=TEXT_WHITE,
        ).pack(pady=(0, 8))

        tk.Label(
            vent,
            text="Tamaño de cada grupo separado por comas (ej: 3,3,3):",
            font=(FONT_FAMILY, 10),
            bg=BG_MAIN,
            fg=TEXT_MUTED,
        ).pack(pady=(0, 8))

        entry = tk.Entry(
            vent,
            width=22,
            font=(FONT_FAMILY, 13),
            justify=tk.CENTER,
            bg=BG_CARD,
            fg=TEXT_WHITE,
            insertbackground=TEXT_WHITE,
            relief=tk.FLAT,
            highlightbackground=ACCENT,
            highlightthickness=1,
        )
        entry.pack(pady=(0, 12), ipady=5)

        if self.torneo.capacidades_grupos:
            sugerencia = ",".join(map(str, self.torneo.capacidades_grupos))
        else:
            sugerencia = ",".join(map(str, sugerir_capacidades(total)))
        entry.insert(0, sugerencia)

        def confirmar():
            try:
                capacidades = [int(x.strip()) for x in entry.get().split(",") if x.strip()]
                if not capacidades:
                    raise ValueError("Debes ingresar al menos un grupo.")
                if sum(capacidades) != total:
                    messagebox.showerror(
                        "Error",
                        f"La suma ({sum(capacidades)}) no coincide con los inscritos ({total}).",
                        parent=vent,
                    )
                    return
                if any(cap < 2 for cap in capacidades):
                    messagebox.showerror("Error", "Cada grupo debe tener al menos 2 integrantes.", parent=vent)
                    return
                if any(cap not in (3, 4, 5) for cap in capacidades):
                    messagebox.showwarning(
                        "Advertencia",
                        "Se recomiendan grupos de 3, 4 o 5 personas para un descanso óptimo.",
                        parent=vent,
                    )
                if self.torneo.hay_resultados_grupos():
                    continuar = messagebox.askyesno(
                        "Confirmar nuevo sorteo",
                        "Ya existen resultados registrados. Re-sortear los grupos borrará los puntajes actuales.\n¿Continuar?",
                        parent=vent,
                    )
                    if not continuar:
                        return
                self.torneo.generar_grupos_aleatorios(capacidades)
                self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
                self._refrescar_resumen()
                self.lbl_git_status.config(text="interno.html actualizado (listo para Git)", fg=GREEN_FG)
                messagebox.showinfo("Épico", "BIEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEN", parent=vent)
                vent.destroy()
            except ValueError:
                messagebox.showerror("Error de formato", "Usa únicamente números separados por comas (ej: 3,3,3).", parent=vent)

        crear_boton_naranjo(vent, "Sortear y generar grupos", confirmar, size=11, padx=18, pady=9).pack(pady=(6, 0))

    def exportar_configuracion(self) -> None:
        ruta = filedialog.asksaveasfilename(
            title="Guardar torneo interno",
            initialfile="torneo_interno_2026.gdtpa",
            defaultextension=".gdtpa",
            filetypes=[("Archivos GDTPA", "*.gdtpa"), ("Archivos DTPA", "*.dtpa"), ("Todos", "*.*")],
        )
        if not ruta:
            return
        try:
            with open(ruta, "wb") as archivo:
                pickle.dump(self.torneo, archivo)
            messagebox.showinfo("Guardado", "Configuración y progreso exportados correctamente.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Error al exportar", str(e), parent=self.root)

    def importar_configuracion(self) -> None:
        ruta = filedialog.askopenfilename(
            title="Cargar torneo interno",
            filetypes=[("Archivos GDTPA/DTPA", "*.gdtpa *.dtpa *.pkl"), ("Todos", "*.*")],
        )
        if not ruta:
            return
        try:
            with open(ruta, "rb") as archivo:
                cargado = pickle.load(archivo)
            if not isinstance(cargado, TorneoInterno):
                raise ValueError("El archivo seleccionado no corresponde a una sesión válida de GDTPA.")
            cargado._asegurar_atributos_clasificacion()
            self.torneo = cargado
            self.torneo.recalcular_puntajes()
            self._refrescar_resumen()
            if self.torneo.grupos:
                self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
                self.lbl_git_status.config(text="Sesión cargada e interno.html actualizado", fg=GREEN_FG)
            messagebox.showinfo("Cargado", "Configuración del torneo importada con éxito.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Error al importar", str(e), parent=self.root)

    def abrir_menu_resultados(self) -> None:
        vent = tk.Toplevel(self.root)
        vent.title("Agregar Resultado - Torneo Interno 2026")
        vent.geometry("900x560")
        vent.minsize(760, 460)
        vent.configure(bg=BG_MAIN)
        vent.transient(self.root)
        aplicar_icono(vent)

        contenedor = tk.Frame(vent, bg=BG_MAIN)
        contenedor.pack(expand=True)

        tk.Label(
            contenedor,
            text="Gestión de Resultados",
            font=(FONT_FAMILY, 22, "bold"),
            bg=BG_MAIN,
            fg=TEXT_WHITE,
        ).pack(pady=(0, 8))

        tk.Label(
            contenedor,
            text="Mauri el gas (cambiar luego -> indicacion de uos)",
            font=(FONT_FAMILY, 11),
            bg=BG_MAIN,
            fg=TEXT_MUTED,
        ).pack(pady=(0, 32))

        botones = tk.Frame(contenedor, bg=BG_MAIN)
        botones.pack()

        crear_boton_naranjo(
            botones,
            "Fase de Grupos",
            lambda: self.abrir_fase_grupos(vent),
            size=13,
            width=18,
            pady=18,
        ).pack(side=tk.LEFT, padx=14)

        crear_boton_naranjo(
            botones,
            "Eliminatoria",
            lambda: self.abrir_eliminatoria(vent),
            size=13,
            width=18,
            pady=18,
        ).pack(side=tk.LEFT, padx=14)

        crear_boton_oscuro(
            botones,
            "Tabla de Posiciones",
            lambda: self.abrir_tabla_posiciones(vent),
            size=13,
            bold=True,
            width=18,
            pady=18,
        ).pack(side=tk.LEFT, padx=14)

    def abrir_fase_grupos(self, padre: tk.Toplevel) -> None:
        vent = tk.Toplevel(padre)
        vent.title("Fase de Grupos - Registro de Resultados")
        vent.geometry("940x610")
        vent.minsize(800, 480)
        vent.configure(bg=BG_MAIN)
        vent.transient(padre)
        aplicar_icono(vent)

        tk.Label(
            vent,
            text="Fase de Grupos",
            font=(FONT_FAMILY, 17, "bold"),
            bg=BG_MAIN,
            fg=ACCENT,
        ).pack(pady=(14, 4))

        tk.Label(
            vent,
            text="Formato por duelo: Pts Esgrimista 1  |  Dobles  |  Pts Esgrimista 2  (dejar vacío si no se ha peleado)",
            font=(FONT_FAMILY, 9),
            bg=BG_MAIN,
            fg=TEXT_MUTED,
        ).pack(pady=(0, 8))

        barra_inf = tk.Frame(vent, bg=BG_DARK, padx=24, pady=12)
        barra_inf.pack(side=tk.BOTTOM, fill=tk.X)

        cuerpo = tk.Frame(vent, bg=BG_MAIN)
        cuerpo.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 4))

        canvas = tk.Canvas(cuerpo, bg=BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(cuerpo, orient=tk.VERTICAL, command=canvas.yview)
        marco_scroll = tk.Frame(canvas, bg=BG_MAIN)

        marco_scroll.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=marco_scroll, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        enlazar_scroll(canvas)

        campos: list[tuple[Duelo, tk.Entry, tk.Entry, tk.Entry]] = []

        for grupo in self.torneo.grupos:
            tarjeta = tk.Frame(marco_scroll, bg=BG_CARD, padx=16, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
            tarjeta.pack(fill=tk.X, pady=10, padx=6)

            tk.Label(
                tarjeta,
                text=f"GRUPO {grupo.numero}",
                font=(FONT_FAMILY, 13, "bold"),
                bg=BG_CARD,
                fg=ACCENT,
                anchor=tk.W,
            ).pack(fill=tk.X, pady=(0, 6))
            tk.Frame(tarjeta, bg=ACCENT, height=1).pack(fill=tk.X, pady=(0, 8))

            enc = tk.Frame(tarjeta, bg=BG_CARD)
            enc.pack(fill=tk.X, pady=(0, 4))
            enc.grid_columnconfigure(0, weight=1)
            enc.grid_columnconfigure(4, weight=1)
            tk.Label(enc, text="Esgrimista 1", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, anchor=tk.E).grid(row=0, column=0, sticky="ew", padx=6)
            tk.Label(enc, text="Pts", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=1)
            tk.Label(enc, text="Dobles", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=2)
            tk.Label(enc, text="Pts", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=3)
            tk.Label(enc, text="Esgrimista 2", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, anchor=tk.W).grid(row=0, column=4, sticky="ew", padx=6)

            for duelo in grupo.duelos:
                fila = tk.Frame(tarjeta, bg=BG_CARD)
                fila.pack(fill=tk.X, pady=4)
                fila.grid_columnconfigure(0, weight=1)
                fila.grid_columnconfigure(4, weight=1)

                tk.Label(fila, text=duelo.esgrimista_a.nombre, font=(FONT_FAMILY, 10), bg=BG_CARD, fg=TEXT_WHITE, anchor=tk.E).grid(row=0, column=0, sticky="ew", padx=8)

                ent_a = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_a.grid(row=0, column=1, padx=3, ipady=3)

                ent_d = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10), bg=BG_DARK, fg=TEXT_WHITE, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_d.grid(row=0, column=2, padx=3, ipady=3)

                ent_b = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_b.grid(row=0, column=3, padx=3, ipady=3)

                tk.Label(fila, text=duelo.esgrimista_b.nombre, font=(FONT_FAMILY, 10), bg=BG_CARD, fg=TEXT_WHITE, anchor=tk.W).grid(row=0, column=4, sticky="ew", padx=8)

                if duelo.resuelto:
                    ent_a.insert(0, str(duelo.puntos_a))
                    ent_d.insert(0, str(duelo.dobles))
                    ent_b.insert(0, str(duelo.puntos_b))

                campos.append((duelo, ent_a, ent_d, ent_b))

        def guardar():
            pendientes = []
            try:
                for duelo, ent_a, ent_d, ent_b in campos:
                    sa = ent_a.get().strip()
                    sd = ent_d.get().strip()
                    sb = ent_b.get().strip()
                    if not sa and not sd and not sb:
                        pendientes.append((duelo, None, ent_d))
                        continue
                    if bool(sa) != bool(sb):
                        raise ValueError(f"Puntaje incompleto en el duelo {duelo}.")
                    pa = int(sa)
                    pb = int(sb)
                    dob = int(sd) if sd else 0
                    if pa < 0 or pb < 0 or dob < 0:
                        raise ValueError(f"Los valores deben ser mayores o iguales a 0 en {duelo}.")
                    pendientes.append((duelo, (pa, pb, dob), ent_d))
            except ValueError as e:
                messagebox.showerror("Error de validación", str(e), parent=vent)
                return

            for duelo, datos, ent_d in pendientes:
                if datos is None:
                    duelo.limpiar_resultado()
                else:
                    duelo.asignar_resultado(*datos)
                    if not ent_d.get().strip():
                        ent_d.insert(0, "0")

            self.torneo.recalcular_puntajes()
            if (
                self.torneo.usa_clasificacion_semifinales()
                and self.torneo.grupos_clasificacion
                and [e.nombre for e in self.torneo.obtener_clasificados()] != self.torneo.orden_clasificados_usado
            ):
                messagebox.showwarning(
                    "Clasificados modificados",
                    "La tabla de clasificados cambió respecto al sorteo actual de Grupos I y II.\nRevisa o re-sortea la sección Clasificación a Semifinales en Eliminatoria.",
                    parent=vent,
                )
            self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
            self.lbl_git_status.config(text="Resultados guardados en interno.html (listo para Git)", fg=GREEN_FG)
            messagebox.showinfo("Guardado", "Resultados guardados y html actualizado. Excelente", parent=vent)

        crear_boton_oscuro(barra_inf, "Cerrar", vent.destroy, size=11, bold=True, padx=20, pady=7).pack(side=tk.LEFT)
        crear_boton_naranjo(barra_inf, "Guardar", guardar, size=11, padx=28, pady=7).pack(side=tk.RIGHT)

    def abrir_eliminatoria(self, padre: tk.Toplevel) -> None:
        cuadro = self.torneo.construir_cuadro_eliminatorio()
        if not cuadro:
            messagebox.showwarning("Atención", "No hay suficientes clasificados (mínimo 2).", parent=padre)
            return

        vent = tk.Toplevel(padre)
        vent.title("Eliminatoria - Registro de Resultados")
        vent.geometry("980x610")
        vent.minsize(840, 480)
        vent.configure(bg=BG_MAIN)
        vent.transient(padre)
        aplicar_icono(vent)

        tk.Label(
            vent,
            text="Fase Eliminatoria",
            font=(FONT_FAMILY, 17, "bold"),
            bg=BG_MAIN,
            fg=ACCENT,
        ).pack(pady=(14, 4))

        subtitulo = (
            "Clasificación a Semifinales (Grupos I y II) y eliminación directa desde Semifinales (no se permiten empates en llaves directas)"
            if cuadro.get("usa_clasificacion")
            else "Emparejamiento por extremos según tabla de clasificados (no se permiten empates en eliminación directa)"
        )
        tk.Label(
            vent,
            text=subtitulo,
            font=(FONT_FAMILY, 9),
            bg=BG_MAIN,
            fg=TEXT_MUTED,
        ).pack(pady=(0, 8))

        barra_inf = tk.Frame(vent, bg=BG_DARK, padx=24, pady=12)
        barra_inf.pack(side=tk.BOTTOM, fill=tk.X)

        cuerpo = tk.Frame(vent, bg=BG_MAIN)
        cuerpo.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 4))

        canvas = tk.Canvas(cuerpo, bg=BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(cuerpo, orient=tk.VERTICAL, command=canvas.yview)
        marco_scroll = tk.Frame(canvas, bg=BG_MAIN)

        marco_scroll.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=marco_scroll, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        enlazar_scroll(canvas)

        campos_clasificacion: list[tuple[Duelo, tk.Entry, tk.Entry, tk.Entry]] = []
        campos: list[tuple[str, str, str, tk.Entry, tk.Entry, tk.Entry]] = []

        def sortear_clasificacion():
            if self.torneo.hay_resultados_clasificacion() or self.torneo.resultados_eliminatorias:
                continuar = messagebox.askyesno(
                    "Confirmar nuevo sorteo",
                    "Ya existen resultados registrados en Clasificación a Semifinales o llaves finales.\nRe-sortear los Grupos I y II borrará dichos resultados.\n¿Continuar?",
                    parent=vent,
                )
                if not continuar:
                    return
            try:
                self.torneo.sortear_grupos_clasificacion()
                self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
                renderizar_contenido()
                self.lbl_git_status.config(text="Grupos I y II sorteados en interno.html (listo para Git)", fg=GREEN_FG)
                messagebox.showinfo("Sorteo realizado", "Grupos I y II generados correctamente.", parent=vent)
            except Exception as e:
                messagebox.showerror("Error al sortear", str(e), parent=vent)

        def renderizar_contenido():
            for w in marco_scroll.winfo_children():
                w.destroy()
            campos_clasificacion.clear()
            campos.clear()

            cuadro_actual = self.torneo.construir_cuadro_eliminatorio()
            if not cuadro_actual:
                return

            marco_siembra = tk.Frame(marco_scroll, bg=BG_CARD, padx=14, pady=10, highlightbackground=BORDER_COLOR, highlightthickness=1)
            marco_siembra.pack(fill=tk.X, padx=6, pady=(8, 12))
            tk.Label(marco_siembra, text="Tabla de Clasificados", font=(FONT_FAMILY, 12, "bold"), bg=BG_CARD, fg=ACCENT, anchor=tk.W).pack(fill=tk.X, pady=(0, 6))

            cols = ("Seed", "Nombre", "Origen", "Pts", "Dif", "Dobles")
            alto_tv = min(10, len(cuadro_actual["clasificados"]))
            tv = ttk.Treeview(marco_siembra, columns=cols, show="headings", height=alto_tv, style="PA.Treeview")
            anchos = {"Seed": 65, "Nombre": 240, "Origen": 120, "Pts": 65, "Dif": 65, "Dobles": 70}
            for col in cols:
                tv.heading(col, text=col)
                tv.column(col, width=anchos[col], anchor=tk.W if col == "Nombre" else tk.CENTER)
            tv.tag_configure("clasificado", background=GREEN_BG, foreground=GREEN_FG)
            for seed, esg in enumerate(cuadro_actual["clasificados"], start=1):
                origen = cuadro_actual["origen"].get(esg.nombre, "")
                tv.insert("", tk.END, values=(f"#{seed}", esg.nombre, origen, esg.puntaje_total, f"{esg.intercambios_diferencia:+d}", esg.dobles_total), tags=("clasificado",))
            tv.pack(fill=tk.X)

            if cuadro_actual.get("usa_clasificacion"):
                tarjeta_cs = tk.Frame(marco_scroll, bg=BG_CARD, padx=16, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
                tarjeta_cs.pack(fill=tk.X, padx=6, pady=8)

                enc_cs = tk.Frame(tarjeta_cs, bg=BG_CARD)
                enc_cs.pack(fill=tk.X, pady=(0, 6))
                tk.Label(enc_cs, text="CLASIFICACIÓN A SEMIFINALES", font=(FONT_FAMILY, 13, "bold"), bg=BG_CARD, fg=ACCENT, anchor=tk.W).pack(side=tk.LEFT)
                texto_btn_sorteo = "Re-sortear Grupos I y II" if cuadro_actual["grupos_clasificacion"] else "Sortear Grupos I y II"
                crear_boton_naranjo(enc_cs, texto_btn_sorteo, sortear_clasificacion, size=10, padx=14, pady=5).pack(side=tk.RIGHT)

                tk.Frame(tarjeta_cs, bg=ACCENT, height=1).pack(fill=tk.X, pady=(0, 6))
                tk.Label(
                    tarjeta_cs,
                    text="Distribución aleatoria por pares (#1 y #2, #3 y #4, #5 y #6) entre Grupo I y Grupo II. Clasifican los 2 mejores de cada grupo.",
                    font=(FONT_FAMILY, 9),
                    bg=BG_CARD,
                    fg=TEXT_MUTED,
                    anchor=tk.W,
                ).pack(fill=tk.X, pady=(0, 8))

                if not cuadro_actual["grupos_clasificacion"]:
                    tk.Label(
                        tarjeta_cs,
                        text="Aún no se han sorteado los Grupos I y II.",
                        font=(FONT_FAMILY, 10),
                        bg=BG_CARD,
                        fg=TEXT_WHITE,
                        pady=10,
                    ).pack()
                else:
                    for grupo in cuadro_actual["grupos_clasificacion"]:
                        bloque_g = tk.Frame(tarjeta_cs, bg=BG_CARD, pady=6)
                        bloque_g.pack(fill=tk.X, pady=(4, 10))

                        tk.Label(
                            bloque_g,
                            text=f"GRUPO {grupo.numero}",
                            font=(FONT_FAMILY, 11, "bold"),
                            bg=BG_CARD,
                            fg=ACCENT,
                            anchor=tk.W,
                        ).pack(fill=tk.X, pady=(0, 4))

                        cols_g = ("Pos", "Nombre", "Pts", "Dif", "Dobles", "Estado")
                        tv_g = ttk.Treeview(bloque_g, columns=cols_g, show="headings", height=len(grupo.integrantes), style="PA.Treeview")
                        anchos_g = {"Pos": 60, "Nombre": 250, "Pts": 65, "Dif": 65, "Dobles": 70, "Estado": 115}
                        for col in cols_g:
                            tv_g.heading(col, text=col)
                            tv_g.column(col, width=anchos_g[col], anchor=tk.W if col == "Nombre" else tk.CENTER)
                        tv_g.tag_configure("clasificado", background=GREEN_BG, foreground=GREEN_FG)
                        for idx, esg in enumerate(grupo.posiciones(), start=1):
                            es_clas = idx <= 2
                            estado = "Clasificado" if es_clas else ""
                            tag = ("clasificado",) if es_clas else ()
                            tv_g.insert("", tk.END, values=(idx, esg.nombre, esg.puntaje_total, f"{esg.intercambios_diferencia:+d}", esg.dobles_total, estado), tags=tag)
                        tv_g.pack(fill=tk.X, pady=(0, 8))

                        enc_d = tk.Frame(bloque_g, bg=BG_CARD)
                        enc_d.pack(fill=tk.X, pady=(0, 4))
                        enc_d.grid_columnconfigure(0, weight=1)
                        enc_d.grid_columnconfigure(4, weight=1)
                        tk.Label(enc_d, text="Esgrimista 1", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, anchor=tk.E).grid(row=0, column=0, sticky="ew", padx=6)
                        tk.Label(enc_d, text="Pts", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=1)
                        tk.Label(enc_d, text="Dobles", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=2)
                        tk.Label(enc_d, text="Pts", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=6).grid(row=0, column=3)
                        tk.Label(enc_d, text="Esgrimista 2", font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, anchor=tk.W).grid(row=0, column=4, sticky="ew", padx=6)

                        for duelo in grupo.duelos:
                            fila_d = tk.Frame(bloque_g, bg=BG_CARD)
                            fila_d.pack(fill=tk.X, pady=4)
                            fila_d.grid_columnconfigure(0, weight=1)
                            fila_d.grid_columnconfigure(4, weight=1)

                            tk.Label(fila_d, text=duelo.esgrimista_a.nombre, font=(FONT_FAMILY, 10), bg=BG_CARD, fg=TEXT_WHITE, anchor=tk.E).grid(row=0, column=0, sticky="ew", padx=8)

                            ent_a = tk.Entry(fila_d, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                            ent_a.grid(row=0, column=1, padx=3, ipady=3)

                            ent_d = tk.Entry(fila_d, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10), bg=BG_DARK, fg=TEXT_WHITE, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                            ent_d.grid(row=0, column=2, padx=3, ipady=3)

                            ent_b = tk.Entry(fila_d, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                            ent_b.grid(row=0, column=3, padx=3, ipady=3)

                            tk.Label(fila_d, text=duelo.esgrimista_b.nombre, font=(FONT_FAMILY, 10), bg=BG_CARD, fg=TEXT_WHITE, anchor=tk.W).grid(row=0, column=4, sticky="ew", padx=8)

                            if duelo.resuelto:
                                ent_a.insert(0, str(duelo.puntos_a))
                                ent_d.insert(0, str(duelo.dobles))
                                ent_b.insert(0, str(duelo.puntos_b))

                            campos_clasificacion.append((duelo, ent_a, ent_d, ent_b))

            def agregar_fila_llave(contenedor, etiqueta: str, m: dict):
                fila = tk.Frame(contenedor, bg=BG_CARD)
                fila.pack(fill=tk.X, pady=4)
                fila.grid_columnconfigure(1, weight=1)
                fila.grid_columnconfigure(5, weight=1)

                tk.Label(fila, text=etiqueta, font=(FONT_FAMILY, 9, "bold"), bg=BG_CARD, fg=TEXT_MUTED, width=10, anchor=tk.W).grid(row=0, column=0, padx=(4, 6))
                color_a = GREEN_FG if (m["ganador"] == m["a"] and m["a_real"]) else TEXT_WHITE
                color_b = GREEN_FG if (m["ganador"] == m["b"] and m["b_real"]) else TEXT_WHITE
                tk.Label(fila, text=m["a"], font=(FONT_FAMILY, 10), bg=BG_CARD, fg=color_a, anchor=tk.E).grid(row=0, column=1, sticky="ew", padx=6)

                habilitado = m["a_real"] and m["b_real"] and not m["es_bye"]
                estado = tk.NORMAL if habilitado else tk.DISABLED

                ent_a = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, disabledbackground="#2b2b2b", disabledforeground=TEXT_MUTED, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_a.grid(row=0, column=2, padx=3, ipady=3)
                ent_d = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10), bg=BG_DARK, fg=TEXT_WHITE, disabledbackground="#2b2b2b", disabledforeground=TEXT_MUTED, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_d.grid(row=0, column=3, padx=3, ipady=3)
                ent_b = tk.Entry(fila, width=6, justify=tk.CENTER, font=(FONT_FAMILY, 10, "bold"), bg=BG_DARK, fg=ACCENT, disabledbackground="#2b2b2b", disabledforeground=TEXT_MUTED, insertbackground=TEXT_WHITE, relief=tk.FLAT, highlightbackground=BORDER_COLOR, highlightthickness=1)
                ent_b.grid(row=0, column=4, padx=3, ipady=3)

                if m["pts_a"] is not None:
                    ent_a.insert(0, str(m["pts_a"]))
                    ent_d.insert(0, str(m["dobles"] or 0))
                    ent_b.insert(0, str(m["pts_b"]))

                ent_a.config(state=estado)
                ent_d.config(state=estado)
                ent_b.config(state=estado)

                tk.Label(fila, text=m["b"], font=(FONT_FAMILY, 10), bg=BG_CARD, fg=color_b, anchor=tk.W).grid(row=0, column=5, sticky="ew", padx=6)

                if habilitado:
                    campos.append((m["clave"], m["a"], m["b"], ent_a, ent_d, ent_b))

            for ronda in range(cuadro_actual["n_rondas"], 0, -1):
                nombre_ronda = nombre_fase_eliminatoria(ronda)
                tarjeta = tk.Frame(marco_scroll, bg=BG_CARD, padx=16, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
                tarjeta.pack(fill=tk.X, padx=6, pady=8)
                tk.Label(tarjeta, text=nombre_ronda, font=(FONT_FAMILY, 13, "bold"), bg=BG_CARD, fg=ACCENT, anchor=tk.W).pack(fill=tk.X, pady=(0, 6))
                tk.Frame(tarjeta, bg=ACCENT, height=1).pack(fill=tk.X, pady=(0, 8))

                for m in cuadro_actual["fases"][ronda]:
                    tag_id = "[ORO]" if ronda == 1 else f"[Llave {m['llave']}]"
                    agregar_fila_llave(tarjeta, tag_id, m)

                if ronda == 2 and cuadro_actual["bronce"]:
                    tarjeta_b = tk.Frame(marco_scroll, bg=BG_CARD, padx=16, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
                    tarjeta_b.pack(fill=tk.X, padx=6, pady=8)
                    tk.Label(tarjeta_b, text="TERCER LUGAR", font=(FONT_FAMILY, 13, "bold"), bg=BG_CARD, fg=ACCENT, anchor=tk.W).pack(fill=tk.X, pady=(0, 6))
                    tk.Frame(tarjeta_b, bg=ACCENT, height=1).pack(fill=tk.X, pady=(0, 8))
                    agregar_fila_llave(tarjeta_b, "[BRONCE]", cuadro_actual["bronce"])

        def guardar():
            pendientes_clasif = []
            pendientes = []
            try:
                for duelo, ent_a, ent_d, ent_b in campos_clasificacion:
                    sa = ent_a.get().strip()
                    sd = ent_d.get().strip()
                    sb = ent_b.get().strip()
                    if not sa and not sd and not sb:
                        pendientes_clasif.append((duelo, None, ent_d))
                        continue
                    if bool(sa) != bool(sb):
                        raise ValueError(f"Puntaje incompleto en el duelo {duelo} (Clasificación a Semifinales).")
                    pa = int(sa)
                    pb = int(sb)
                    dob = int(sd) if sd else 0
                    if pa < 0 or pb < 0 or dob < 0:
                        raise ValueError(f"Los valores deben ser mayores o iguales a 0 en {duelo} (Clasificación a Semifinales).")
                    pendientes_clasif.append((duelo, (pa, pb, dob), ent_d))

                for clave, na, nb, ent_a, ent_d, ent_b in campos:
                    sa = ent_a.get().strip()
                    sd = ent_d.get().strip()
                    sb = ent_b.get().strip()
                    if not sa and not sd and not sb:
                        pendientes.append((clave, None))
                        continue
                    if bool(sa) != bool(sb):
                        raise ValueError(f"Puntaje incompleto en {na} vs {nb}.")
                    pa = int(sa)
                    pb = int(sb)
                    dob = int(sd) if sd else 0
                    if pa < 0 or pb < 0 or dob < 0:
                        raise ValueError(f"Los valores no pueden ser negativos en {na} vs {nb}.")
                    if pa == pb:
                        raise ValueError(f"No se permiten empates en eliminatoria ({na} vs {nb}).")
                    pendientes.append((clave, {"pts_a": pa, "pts_b": pb, "dobles": dob}))
            except ValueError as e:
                messagebox.showerror("Error de validación", str(e), parent=vent)
                return

            prev_semis = None
            if self.torneo.usa_clasificacion_semifinales():
                prev_semis = self.torneo._obtener_semifinalistas_por_grupos()

            for duelo, datos, ent_d in pendientes_clasif:
                if datos is None:
                    duelo.limpiar_resultado()
                else:
                    duelo.asignar_resultado(*datos)
                    if not ent_d.get().strip():
                        ent_d.insert(0, "0")

            for clave, datos in pendientes:
                if datos is None:
                    self.torneo.resultados_eliminatorias.pop(clave, None)
                else:
                    self.torneo.resultados_eliminatorias[clave] = datos

            self.torneo.recalcular_puntajes()

            if self.torneo.usa_clasificacion_semifinales() and prev_semis is not None:
                nuevos_semis = self.torneo._obtener_semifinalistas_por_grupos()
                if nuevos_semis != prev_semis and self.torneo.resultados_eliminatorias:
                    s1_anterior = (prev_semis[0], prev_semis[2])
                    s2_anterior = (prev_semis[4], prev_semis[6])
                    s1_nuevo = (nuevos_semis[0], nuevos_semis[2])
                    s2_nuevo = (nuevos_semis[4], nuevos_semis[6])
                    if s1_anterior != s1_nuevo or s2_anterior != s2_nuevo:
                        self.torneo.resultados_eliminatorias = {}
                        messagebox.showwarning(
                            "Cruces actualizados",
                            "Los cruces de Semifinales cambiaron tras actualizar Clasificación a Semifinales. Se reiniciaron los resultados de Semifinales, Final y Tercer Lugar.",
                            parent=vent,
                        )

            self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
            renderizar_contenido()
            self.lbl_git_status.config(text="Eliminatoria guardada en interno.html (listo para Git)", fg=GREEN_FG)
            messagebox.showinfo("Guardado", "Resultados eliminatorios actualizados en interno.html.", parent=vent)

        renderizar_contenido()
        crear_boton_oscuro(barra_inf, "Cerrar", vent.destroy, size=11, bold=True, padx=20, pady=7).pack(side=tk.LEFT)
        crear_boton_naranjo(barra_inf, "Guardar", guardar, size=11, padx=28, pady=7).pack(side=tk.RIGHT)

    def abrir_tabla_posiciones(self, padre: tk.Toplevel) -> None:
        vent = tk.Toplevel(padre)
        vent.title("Tabla de Posiciones - Torneo Interno 2026")
        vent.geometry("820x590")
        vent.minsize(700, 460)
        vent.configure(bg=BG_MAIN)
        vent.transient(padre)
        aplicar_icono(vent)

        tk.Label(
            vent,
            text="Tabla de Posiciones por Grupo",
            font=(FONT_FAMILY, 16, "bold"),
            bg=BG_MAIN,
            fg=ACCENT,
        ).pack(pady=(14, 8))

        barra_inf = tk.Frame(vent, bg=BG_DARK, padx=20, pady=10)
        barra_inf.pack(side=tk.BOTTOM, fill=tk.X)

        marco_tv = tk.Frame(vent, bg=BG_MAIN, padx=18, pady=6)
        marco_tv.pack(fill=tk.BOTH, expand=True)

        cols = ("Pos", "Nombre", "Pts", "Dif", "Dobles", "Estado")
        arbol = ttk.Treeview(marco_tv, columns=cols, show="headings", style="PA.Treeview")
        anchos = {"Pos": 75, "Nombre": 270, "Pts": 80, "Dif": 80, "Dobles": 85, "Estado": 130}
        for col in cols:
            arbol.heading(col, text=col)
            arbol.column(col, width=anchos[col], anchor=tk.W if col == "Nombre" else tk.CENTER)

        arbol.tag_configure("grupo", background=ACCENT, foreground="#000000", font=(FONT_FAMILY, 10, "bold"))
        arbol.tag_configure("clasificado", background=GREEN_BG, foreground=GREEN_FG, font=(FONT_FAMILY, 10, "bold"))
        arbol.tag_configure("separador", background=BG_MAIN, foreground=BG_MAIN)

        scrollbar = ttk.Scrollbar(marco_tv, orient=tk.VERTICAL, command=arbol.yview)
        arbol.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        arbol.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        def poblar():
            for item in arbol.get_children():
                arbol.delete(item)
            self.torneo.recalcular_puntajes()
            clasificados_set = set(self.torneo.obtener_clasificados())
            for grupo in self.torneo.grupos:
                arbol.insert("", tk.END, values=(f"GRUPO {grupo.numero}", "", "", "", "", ""), tags=("grupo",))
                for idx, esg in enumerate(grupo.posiciones(), start=1):
                    es_clas = esg in clasificados_set
                    estado = "Clasificado" if es_clas else ""
                    tag = ("clasificado",) if es_clas else ()
                    arbol.insert(
                        "",
                        tk.END,
                        values=(idx, esg.nombre, esg.puntaje_total, f"{esg.intercambios_diferencia:+d}", esg.dobles_total, estado),
                        tags=tag,
                    )
                arbol.insert("", tk.END, values=("", "", "", "", "", ""), tags=("separador",))

        poblar()
        crear_boton_oscuro(barra_inf, "Cerrar", vent.destroy, size=10, bold=True, padx=18, pady=6).pack(side=tk.LEFT)
        crear_boton_naranjo(barra_inf, "Actualizar tabla", poblar, size=10, padx=18, pady=6).pack(side=tk.RIGHT)

    def sincronizar_git(self) -> None:
        if self.git_en_curso:
            return
        self.git_en_curso = True
        self.btn_git.config(state=tk.DISABLED)
        self.lbl_git_status.config(text="Sincronizando con Git...", fg=ACCENT)

        try:
            self.torneo.exportar_interno_html(RUTA_INTERNO_HTML)
        except Exception as e:
            self.git_en_curso = False
            self.btn_git.config(state=tk.NORMAL)
            self.lbl_git_status.config(text="Error generando interno.html", fg="#ef4444")
            messagebox.showerror("Error HTML", str(e), parent=self.root)
            return

        def tarea():
            flags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
            try:
                subprocess.run(
                    ["git", "rev-parse", "--is-inside-work-tree"],
                    cwd=ROOT_DIR,
                    check=True,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
                subprocess.run(
                    ["git", "add", "interno.html"],
                    cwd=ROOT_DIR,
                    check=True,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
                estado = subprocess.run(
                    ["git", "status", "--porcelain", "interno.html"],
                    cwd=ROOT_DIR,
                    check=True,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
                if estado.stdout.strip():
                    marca = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    subprocess.run(
                        ["git", "commit", "-m", f"Actualización Torneo Interno ({marca})"],
                        cwd=ROOT_DIR,
                        check=True,
                        capture_output=True,
                        text=True,
                        creationflags=flags,
                    )
                rama_proc = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=ROOT_DIR,
                    check=True,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
                rama = rama_proc.stdout.strip() or "main"
                subprocess.run(
                    ["git", "push", "-u", "origin", rama],
                    cwd=ROOT_DIR,
                    check=True,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
                hora = datetime.datetime.now().strftime("%H:%M:%S")
                self.root.after(0, lambda: self._finalizar_git(True, f"Actualizado en Git ({hora})"))
            except subprocess.CalledProcessError as err:
                detalle = (err.stderr or err.stdout or str(err)).strip()
                self.root.after(0, lambda: self._finalizar_git(False, f"Error de Git: {detalle}"))
            except Exception as err:
                self.root.after(0, lambda: self._finalizar_git(False, f"Error: {err}"))

        threading.Thread(target=tarea, daemon=True).start()

    def _finalizar_git(self, exito: bool, mensaje: str) -> None:
        self.git_en_curso = False
        self.btn_git.config(state=tk.NORMAL)
        if exito:
            self.lbl_git_status.config(text=mensaje, fg=GREEN_FG)
        else:
            self.lbl_git_status.config(text="Error al sincronizar con Git", fg="#ef4444")
            messagebox.showerror("Error Git", mensaje, parent=self.root)


if __name__ == "__main__":
    raiz = tk.Tk()
    PantallaCarga(raiz)
    raiz.mainloop()