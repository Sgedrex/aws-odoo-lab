"""Extrae los contactos de Odoo (res.partner) a un CSV en la capa cruda (data/raw).

Primera versión del extractor: un solo modelo, una sola petición.
Más adelante se añadirán paginación por lotes, carga incremental y los 13 modelos.
"""
# --- Paso 1: importar librerías -------------------------------------------
import csv
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

# --- Paso 2: cargar el .env y tomar la clave del EXTRACTOR -----------------
load_dotenv()
URL = os.environ["ODOO_URL"]
DB = os.environ["ODOO_DB"]
API_KEY = os.environ["ODOO_API_KEY_EXTRACTOR"]  # solo lectura; nunca la del admin

HEADERS = {"Authorization": f"bearer {API_KEY}", "X-Odoo-Database": DB}

MODELO = "res.partner"
CAMPOS = [
    "id",                     # clave natural del contacto
    "name",
    "is_company",             # empresa o persona
    "type",                   # contacto / dirección de entrega / de facturación
    "parent_id",              # empresa a la que pertenece una persona o dirección
    "commercial_partner_id",  # entidad comercial final (para agrupar)
    "vat",                    # RUC
    "email",
    "phone",
    "phone_sanitized",        # teléfono normalizado (+507...)
    "city",
    "country_id",
    "industry_id",            # rubro (vacío en el lab, útil en un Odoo real)
    "tz",
    "customer_rank",          # > 0: es cliente
    "supplier_rank",          # > 0: es proveedor
    "active",                 # False: archivado (borrado suave)
    "write_date",             # última modificación; será la marca de agua
]

# Carpeta destino relativa al PROYECTO, no al usuario de Windows:
# Scripts/extraer_contactos.py -> sube un nivel -> data/raw/odoo/res_partner
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_DESTINO = RAIZ_PROYECTO / "data" / "raw" / "odoo" / "res_partner"


def llamar(modelo, metodo, **parametros):
    """Llama a la API de Odoo. Si algo falla, detiene el script con un mensaje claro (paso 5)."""
    try:
        r = requests.post(f"{URL}/json/2/{modelo}/{metodo}", headers=HEADERS, json=parametros, timeout=60)
    except requests.exceptions.ConnectionError:
        sys.exit(f"ERROR: no se pudo conectar a {URL}. ¿Está Odoo levantado en Docker?")
    if r.status_code != 200:
        try:
            detalle = r.json().get("message", r.text)
        except ValueError:
            detalle = r.text
        sys.exit(f"ERROR {r.status_code} al llamar {modelo}.{metodo}: {str(detalle)[:300]}")
    return r.json()


def main():
    # --- Paso 3: anotar la hora de extracción, en UTC, ANTES de leer ---------
    extraido_en = datetime.now(timezone.utc)
    marca_texto = extraido_en.strftime("%Y-%m-%d %H:%M:%S")       # para la columna
    marca_archivo = extraido_en.strftime("%Y%m%dT%H%M%SZ")         # para el nombre del archivo

    # --- Paso 4a: preguntar a Odoo qué tipo tiene cada campo ------------------
    # Así sabemos cuáles son booleanos y cuáles Many2one sin escribirlo a mano,
    # y detectamos si pedimos un campo que no existe en esta versión de Odoo.
    tipos = llamar(MODELO, "fields_get", attributes=["type"])
    faltan = [c for c in CAMPOS if c not in tipos]
    if faltan:
        sys.exit(f"ERROR: estos campos no existen en {MODELO}: {faltan}")

    # --- Paso 4b: pedir los contactos, INCLUIDOS los archivados ---------------
    # active_test=False desactiva el filtro que oculta los registros con active=False.
    registros = llamar(
        MODELO,
        "search_read",
        domain=[],
        fields=CAMPOS,
        order="id asc",                    # orden estable: misma consulta, mismo orden
        context={"active_test": False},
    )

    # --- Paso 6: aplanar Many2one, convertir los False vacíos en nulos --------
    filas = []
    for registro in registros:
        fila = {}
        for campo in CAMPOS:
            valor = registro[campo]
            tipo = tipos[campo]["type"]
            if tipo == "many2one":
                # [173, "Panamá"] -> country_id = 173, country_id_name = "Panamá"
                # False (vacío)  -> ambas columnas vacías
                fila[campo] = valor[0] if valor else None
                fila[f"{campo}_name"] = valor[1] if valor else None
            elif tipo == "boolean":
                fila[campo] = valor                # False aquí es un dato real
            elif valor is False:
                fila[campo] = None                 # texto/fecha vacía: Odoo manda False
            else:
                fila[campo] = valor                # números (0 es un cero real) y textos
        fila["_extraido_en"] = marca_texto         # metadato de linaje: no viene de Odoo
        filas.append(fila)

    # --- Paso 7: crear la carpeta destino si no existe ------------------------
    CARPETA_DESTINO.mkdir(parents=True, exist_ok=True)

    # --- Paso 8: escribir el CSV (UTF-8 con BOM para que Excel lea las tildes) -
    archivo = CARPETA_DESTINO / f"contactos_{marca_archivo}.csv"
    if filas:
        columnas = list(filas[0].keys())
    else:
        columnas = CAMPOS + ["_extraido_en"]
    with open(archivo, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)

    # --- Paso 9: informar -----------------------------------------------------
    archivados = sum(1 for fila in filas if fila["active"] is False)
    print(f"Contactos extraídos: {len(filas)} ({archivados} archivados)")
    print(f"Extraído en (UTC):   {marca_texto}")
    print(f"Archivo:             {archivo}")


if __name__ == "__main__":
    main()
