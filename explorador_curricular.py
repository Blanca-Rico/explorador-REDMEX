"""Consulta curricular para llamar desde streamlit_app.py tras autenticar."""
from io import BytesIO
from urllib.parse import quote
from zipfile import BadZipFile
from pathlib import Path

import pandas as pd
import requests
import streamlit as st


DETALLE = "Detalle_Curricular.xlsx"
CONOCIMIENTOS = "Base_Conocimientos_MC1_MC2.xlsx"
LINEA = "Línea de conocimiento"


@st.cache_data(ttl=300, show_spinner=False)
def descargar_excel(nombre):
    """Lee un archivo privado mediante los permisos de aplicación del IPN."""
    config = st.secrets["sharepoint"]
    tenant = quote(config["tenant_id"], safe="")
    respuesta = requests.post(
        f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
        data={
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        },
        timeout=20,
    )
    respuesta.raise_for_status()
    token = respuesta.json()["access_token"]
    drive = quote(config["drive_id"], safe="")
    carpeta = config["carpeta"].strip("/")
    ruta = quote(f"{carpeta}/{nombre}" if carpeta else nombre, safe="/")
    archivo = requests.get(
        f"https://graph.microsoft.com/v1.0/drives/{drive}/root:/{ruta}:/content",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    archivo.raise_for_status()
    return archivo.content


def leer_excel(nombre):
    if "sharepoint" in st.secrets:
        contenido = descargar_excel(nombre)
    else:
        archivo = st.file_uploader(f"Cargar {nombre}", type=["xlsx"], key=nombre)
        if archivo is None:
            return None
        contenido = archivo.getvalue()
    return pd.read_excel(BytesIO(contenido), sheet_name=None, engine="openpyxl")


def seleccionar(etiqueta, valores, todos, clave):
    opciones = [todos, *sorted(valores.dropna().unique())]
    return st.selectbox(etiqueta, opciones, key=clave)


def mostrar_detalle(hojas):
    mc = st.selectbox("Macrocompetencia", list(hojas), key="detalle_mc")
    datos = hojas[mc]
    rap = seleccionar("RAP", datos["RAP"].astype("Int64"), "Todos", "detalle_rap")
    for texto in datos.loc[datos["Sección"].eq("Definición"), "Texto"].dropna():
        st.subheader("Definición")
        st.text(texto)
    secciones = ["RAP", "Desempeños", "Saberes"]
    seccion = st.selectbox("Sección", secciones, key="detalle_seccion")
    filas = datos.loc[datos["Sección"].eq(seccion)]
    if rap != "Todos":
        filas = filas.loc[filas["RAP"].eq(rap)]
    columnas = ["RAP", "Texto"]
    if seccion == "Saberes":
        tipo = seleccionar("Tipo de saber", filas["Tipo de saber"], "Todos", "detalle_tipo")
        if tipo != "Todos":
            filas = filas.loc[filas["Tipo de saber"].eq(tipo)]
        columnas.insert(1, "Tipo de saber")
    for numero, grupo in filas.groupby("RAP", sort=True):
        st.markdown(f"**RAP {int(numero)}**")
        for fila in grupo[columnas].to_dict("records"):
            prefijo = f"{fila['Tipo de saber']}: " if seccion == "Saberes" and pd.notna(fila["Tipo de saber"]) else ""
            st.text(f"{prefijo}{fila['Texto']}")
    if filas.empty:
        st.info("No hay registros para los filtros seleccionados.")


def mostrar_conocimientos(hojas):
    datos = pd.concat(hojas.values(), ignore_index=True)
    mc = seleccionar("Macrocompetencia", datos["Macrocompetencia"], "Todas", "conocimientos_mc")
    if mc != "Todas":
        datos = datos.loc[datos["Macrocompetencia"].eq(mc)]
    rap = seleccionar("RAP", datos["RAP"], "Todos", "conocimientos_rap")
    if rap != "Todos":
        datos = datos.loc[datos["RAP"].eq(rap)]
    linea = seleccionar(LINEA, datos[LINEA], "Todas", "conocimientos_linea")
    if linea != "Todas":
        datos = datos.loc[datos[LINEA].eq(linea)]
    st.caption(f"{len(datos)} registros")
    st.dataframe(datos, hide_index=True, use_container_width=True)


def mostrar_explorador_curricular():
    detalle, conocimientos = st.tabs(["Detalle curricular", "Conocimientos"])
    for pestaña, nombre, mostrar in (
        (detalle, DETALLE, mostrar_detalle),
        (conocimientos, CONOCIMIENTOS, mostrar_conocimientos),
    ):
        with pestaña:
            try:
                hojas = leer_excel(nombre)
                if hojas is not None:
                    mostrar(hojas)
            except requests.HTTPError as error:
                st.error(f"No se pudo leer {nombre} desde SharePoint (HTTP {error.response.status_code}). Revisa los permisos y la ruta.")
            except requests.RequestException:
                st.error(f"No se pudo conectar con SharePoint para leer {nombre}.")
            except (KeyError, ValueError, BadZipFile):
                st.error(f"Revisa la configuración de SharePoint o la estructura de {nombre}.")
