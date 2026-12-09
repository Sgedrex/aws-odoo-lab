# aws-odoo-lab

Laboratorio de arquitectura de datos: se extrae la información de un ERP (Odoo Community 19) hacia un Data Lake en AWS (S3, Glue, Athena) y se analiza en Power BI.

Es un proyecto de portafolio para la ruta hacia **Data Architect / AWS Solutions Architect**. Todos los datos son ficticios.

## Arquitectura

```
Odoo Community 19 + PostgreSQL 16 (Docker, en local)
        │  API JSON-2
        ▼
Extractor en Python (programado en local)
        │
        ▼
Amazon S3: raw/ → processed/ → curated/
        │
        ├── AWS Glue (catálogo y transformación a Parquet)
        ├── Amazon Athena (SQL)
        ├── EventBridge + Lambda (automatización)
        └── CloudWatch (registros y alarmas)
        │
        ▼
Power BI Desktop (modo Import, por ODBC)
```

El ERP se queda fuera de AWS a propósito: reproduce el caso común en una empresa, donde el sistema operacional vive en un lugar y la plataforma analítica en otro. Por eso el extractor corre junto a Odoo y empuja los datos hacia AWS. La infraestructura de AWS se definirá con Terraform.

## Estado

| Semana | Tema | Estado |
| --- | --- | --- |
| 1 | Fundamentos de AWS y protección de la cuenta | Completada |
| 2 | Odoo Community como fuente de datos | Completada |
| 3 | Extracción por la API JSON-2 | En curso |
| 4 | Amazon S3, Data Lake y Terraform | Pendiente |
| 5 | AWS Glue y transformación | Pendiente |
| 6 | Amazon Athena y SQL analítico | Pendiente |
| 7 | Power BI y modelo dimensional | Pendiente |
| 8 | Seguridad y monitoreo | Pendiente |
| 9 | Automatización y resiliencia | Pendiente |
| 10 | Diseño de arquitectura y presentación final | Pendiente |

## Estructura del repositorio

```
aws-odoo-lab/
├── docker-compose.yml        Odoo 19 + PostgreSQL 16
├── .env.example              Variables necesarias (copiar como .env)
├── requirements.txt          Librerías de Python
├── scripts/
│   ├── generar_datos.py          Datos maestros ficticios en CSV
│   ├── probar_api.py             Prueba de conexión a la API JSON-2
│   └── generar_transacciones.py  Seis meses de compras, ventas, entregas y facturas
├── data/seed/                CSV generados para importar en Odoo
├── sql/                      Consultas de exploración de la base de Odoo
└── docs/                     Entregables semanales
```

## Cómo levantar el laboratorio

Requisitos: Docker Desktop, Python 3.12 y Git.

1. **Configuración.** Copia `.env.example` como `.env` y cambia la contraseña de PostgreSQL.
   ```powershell
   Copy-Item .env.example .env
   ```
2. **Odoo.** Levanta los contenedores y abre http://localhost:8069:
   ```powershell
   docker compose up -d
   ```
   Crea la base `lab_odoo` (español de Latinoamérica, Panamá, **sin datos de demostración**) e instala Contactos, Ventas, Compras, Inventario y Facturación. En Inventario, activa *Ubicaciones de almacenamiento* y crea los almacenes `CEN`, `DAV` y `COL`.
3. **Librerías de Python:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Datos maestros.** Genera los CSV e impórtalos en Odoo en este orden: contactos, categorías y productos.
   ```powershell
   python scripts/generar_datos.py
   ```
5. **API.** Crea una API key en Odoo (Mi perfil → Seguridad de la cuenta), guárdala en `.env` y prueba la conexión:
   ```powershell
   python scripts/probar_api.py
   ```
6. **Transacciones.** Genera los seis meses de datos y luego procesa las entregas parciales:
   ```powershell
   python scripts/generar_transacciones.py
   python scripts/generar_transacciones.py parciales
   ```
   El generador es idempotente: si se interrumpe, se vuelve a ejecutar y continúa donde quedó.

## Datos del laboratorio

- **Datos maestros:** 10 proveedores, 20 clientes, 50 productos en 5 categorías y 3 almacenes.
- **Transacciones:** junio a noviembre de 2026, con 114 ventas en tendencia creciente y 30 compras.
- **Escenario:** una distribuidora con quiebres de stock frecuentes; muchas ventas se entregan parcialmente y dejan *backorders*.

Defectos conocidos, conservados a propósito como casos de calidad de datos:

- Algunos correos de contactos llevan tildes, que se limpiarán en la capa `processed/`.
- Los costos de los productos son aleatorios y no dependen de la categoría.
- Una compra manual (P00002) llegó al Almacén Central en lugar del de David.

## Seguridad

- `.env` nunca se sube a Git; `.env.example` documenta las variables sin valores reales.
- Los puertos de Odoo y PostgreSQL solo aceptan conexiones desde el propio equipo (`127.0.0.1`).
- La API key de administrador solo la usa el generador; el extractor usará un usuario de solo lectura.
