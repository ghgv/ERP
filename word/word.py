from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, FileResponse
from docx import Document

from pathlib import Path
from datetime import datetime
import shutil


app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent

PLANTILLA = BASE_DIR / "documentos" / "plantilla_hardware.docx"
PLANTILLA = BASE_DIR / "documentos" / "plantilla_servicios.docx"
SALIDA_DIR = BASE_DIR / "generados"

SALIDA_DIR.mkdir(exist_ok=True)


# ============================================================
# REEMPLAZAR TAGS EN PÁRRAFOS
# ============================================================

def reemplazar_en_parrafo(paragraph, reemplazos):
    """
    Reemplaza tags incluso si Word los dividió en varios runs.
    """

    texto_completo = "".join(run.text for run in paragraph.runs)

    if not texto_completo:
        return

    texto_nuevo = texto_completo

    for tag, valor in reemplazos.items():
        texto_nuevo = texto_nuevo.replace(tag, str(valor))

    if texto_nuevo == texto_completo:
        return

    if paragraph.runs:
        paragraph.runs[0].text = texto_nuevo

        for run in paragraph.runs[1:]:
            run.text = ""


# ============================================================
# REEMPLAZAR TAGS EN TODO EL DOCUMENTO
# ============================================================

def reemplazar_tags(document, reemplazos):

    # Párrafos normales
    for paragraph in document.paragraphs:
        reemplazar_en_parrafo(paragraph, reemplazos)

    # Tablas
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    reemplazar_en_parrafo(paragraph, reemplazos)

    # Headers y Footers
    for section in document.sections:

        for paragraph in section.header.paragraphs:
            reemplazar_en_parrafo(paragraph, reemplazos)

        for paragraph in section.footer.paragraphs:
            reemplazar_en_parrafo(paragraph, reemplazos)


# ============================================================
# GENERAR DOCUMENTO
# ============================================================

def generar_documento(datos):

    fecha_archivo = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Limpiar un poco el nombre del cliente para usarlo
    # dentro del nombre del archivo
    cliente_archivo = datos["cliente"].strip().replace(" ", "_")

    archivo_salida = (
        SALIDA_DIR /
        f"Propuesta_{cliente_archivo}_{fecha_archivo}.docx"
    )

    # Verificar que exista la plantilla
    if not PLANTILLA.exists():
        raise FileNotFoundError(
            f"No se encontró la plantilla: {PLANTILLA}"
        )

    # Copiar plantilla
    shutil.copy(PLANTILLA, archivo_salida)

    # Abrir documento
    document = Document(archivo_salida)

    # --------------------------------------------------------
    # TAGS WORD -> DATOS DEL FORMULARIO
    # --------------------------------------------------------

    reemplazos = {

        "{{CLIENTE}}":
            datos["cliente"],

        "{{PROYECTO}}":
            datos["proyecto"],

        "{{GPMID}}":
            datos["gpmid"],

        "{{FECHA_EMISION}}":
            datos["fecha_emision"],

        "{{FECHA_VALIDEZ}}":
            datos["fecha_validez"],

        "{{RAZON_SOCIAL}}":
            datos["razon_social"],

        "{{NOMBRE_CONTACTO_CLIENTE}}":
            datos["nombre_contacto_cliente"],

        "{{TELEFONO_CONTACTO_CLIENTE}}":
            datos["telefono_contacto_cliente"],

        "{{EMAIL_CONTACTO_CLIENTE}}":
            datos["email_contacto_cliente"],

        "{{DIRECCION_CONTACTO_CLIENTE}}":
            datos["direccion_contacto_cliente"],

        "{{MONEDA}}":
            datos["moneda"],

        "{{PAYMENT_TERMS}}":
            datos["payment_terms"],

        "{{LEAD_TIME}}":
            datos["lead_time"],

        "{{INCOTERMS}}":
            datos["incoterms"],

        "{{RESPONSABLE}}":
            datos["responsable"],
    }

    reemplazar_tags(document, reemplazos)

    document.save(archivo_salida)

    return archivo_salida


# ============================================================
# FORMULARIO HTML
# ============================================================

@app.get("/", response_class=HTMLResponse)
def formulario():

    html = """
<!DOCTYPE html>

<html lang="es">

<head>

    <meta charset="UTF-8">

    <title>Generador de propuestas</title>

    <style>

        body {
            font-family: Arial, sans-serif;
            background: #f4f6f8;
            margin: 0;
            padding: 0;
        }

        .container {
            max-width: 900px;
            margin: 40px auto;
            background: white;
            padding: 35px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }

        h1 {
            margin-top: 0;
            color: #333;
        }

        h2 {
            margin-top: 35px;
            color: #555;
            border-bottom: 1px solid #ddd;
            padding-bottom: 8px;
        }

        .row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }

        .field {
            margin-top: 15px;
        }

        label {
            display: block;
            margin-bottom: 6px;
            font-weight: bold;
            color: #444;
        }

        input,
        select {
            width: 100%;
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 5px;
            box-sizing: border-box;
            font-size: 14px;
        }

        input:focus,
        select:focus {
            outline: none;
            border-color: #0066cc;
        }

        button {
            margin-top: 35px;
            padding: 14px 30px;
            background: #0066cc;
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 16px;
            cursor: pointer;
        }

        button:hover {
            background: #004f9e;
        }

    </style>

</head>

<body>

<div class="container">

    <h1>Generar propuesta Word</h1>

    <form method="post" action="/generar">


        <!-- ================================================= -->
        <!-- INFORMACIÓN DE LA PROPUESTA -->
        <!-- ================================================= -->

        <h2>Información de la propuesta</h2>

        <div class="row">

            <div class="field">

                <label>Cliente</label>

                <input
                    type="text"
                    name="cliente"
                    required
                >

            </div>


            <div class="field">

                <label>Proyecto</label>

                <input
                    type="text"
                    name="proyecto"
                    required
                >

            </div>

        </div>


        <div class="row">

            <div class="field">

                <label>GPM ID</label>

                <input
                    type="text"
                    name="gpmid"
                    required
                >

            </div>


            <div class="field">

                <label>Razón Social</label>

                <input
                    type="text"
                    name="razon_social"
                    required
                >

            </div>

        </div>


        <div class="row">

            <div class="field">

                <label>Fecha de emisión</label>

                <input
                    type="date"
                    name="fecha_emision"
                    required
                >

            </div>


            <div class="field">

                <label>Fecha de validez</label>

                <input
                    type="date"
                    name="fecha_validez"
                    required
                >

            </div>

        </div>


        <!-- ================================================= -->
        <!-- CONTACTO CLIENTE -->
        <!-- ================================================= -->

        <h2>Contacto del cliente</h2>


        <div class="row">

            <div class="field">

                <label>Nombre del contacto</label>

                <input
                    type="text"
                    name="nombre_contacto_cliente"
                    required
                >

            </div>


            <div class="field">

                <label>Teléfono</label>

                <input
                    type="text"
                    name="telefono_contacto_cliente"
                >

            </div>

        </div>


        <div class="row">

            <div class="field">

                <label>Email</label>

                <input
                    type="email"
                    name="email_contacto_cliente"
                >

            </div>


            <div class="field">

                <label>Dirección</label>

                <input
                    type="text"
                    name="direccion_contacto_cliente"
                >

            </div>

        </div>


        <!-- ================================================= -->
        <!-- CONDICIONES COMERCIALES -->
        <!-- ================================================= -->

        <h2>Condiciones comerciales</h2>


        <div class="row">

            <div class="field">

                <label>Moneda</label>

                <select name="moneda" required>

                    <option value="USD">
                        USD
                    </option>

                    <option value="COP">
                        COP
                    </option>

                    <option value="EUR">
                        EUR
                    </option>

                </select>

            </div>


            <div class="field">

                <label>Payment Terms</label>

                <input
                    type="text"
                    name="payment_terms"
                    placeholder="Ej: Net 30"
                >

            </div>

        </div>


        <div class="row">

            <div class="field">

                <label>Lead Time</label>

                <input
                    type="text"
                    name="lead_time"
                    placeholder="Ej: 8 semanas"
                >

            </div>


            <div class="field">

                <label>Incoterms</label>

                <select name="incoterms">

                    <option value="DDP">
                        DDP
                    </option>

                    <option value="DAP">
                        DAP
                    </option>

                    <option value="CIF">
                        CIF
                    </option>

                    <option value="FOB">
                        FOB
                    </option>

                    <option value="EXW">
                        EXW
                    </option>

                </select>

            </div>

        </div>


        <!-- ================================================= -->
        <!-- RESPONSABLE -->
        <!-- ================================================= -->

        <h2>Responsable</h2>

        <div class="field">

            <label>Responsable de la propuesta</label>

            <input
                type="text"
                name="responsable"
                required
            >

        </div>


        <button type="submit">
            Generar documento Word
        </button>


    </form>

</div>

</body>

</html>
"""

    return html


# ============================================================
# ENDPOINT GENERAR
# ============================================================

@app.post("/generar")
def generar(

    cliente: str = Form(...),
    proyecto: str = Form(...),
    gpmid: str = Form(...),

    fecha_emision: str = Form(...),
    fecha_validez: str = Form(...),

    razon_social: str = Form(...),

    nombre_contacto_cliente: str = Form(...),
    telefono_contacto_cliente: str = Form(""),
    email_contacto_cliente: str = Form(""),
    direccion_contacto_cliente: str = Form(""),

    moneda: str = Form(...),
    payment_terms: str = Form(""),
    lead_time: str = Form(""),
    incoterms: str = Form(""),

    responsable: str = Form(...),
):

    datos = {

        "cliente": cliente,
        "proyecto": proyecto,
        "gpmid": gpmid,

        "fecha_emision": fecha_emision,
        "fecha_validez": fecha_validez,

        "razon_social": razon_social,

        "nombre_contacto_cliente":
            nombre_contacto_cliente,

        "telefono_contacto_cliente":
            telefono_contacto_cliente,

        "email_contacto_cliente":
            email_contacto_cliente,

        "direccion_contacto_cliente":
            direccion_contacto_cliente,

        "moneda": moneda,

        "payment_terms":
            payment_terms,

        "lead_time":
            lead_time,

        "incoterms":
            incoterms,

        "responsable":
            responsable,
    }

    archivo = generar_documento(datos)

    return FileResponse(

        path=archivo,

        filename=archivo.name,

        media_type=(
            "application/"
            "vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )
    )