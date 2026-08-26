from pathlib import Path
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    Alignment,
    Border,
    Side,
    PatternFill,
)
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils import get_column_letter


# ============================================================
# RUTAS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

LOGO_PATH = (
    BASE_DIR
    / "quotation_assets"
    / "logo.png"
)


# ============================================================
# DATOS FIJOS DE LA EMPRESA
#
# Cambia aquí los datos que quieras mostrar siempre
# en las cotizaciones.
# ============================================================

COMPANY_NAME = "NEC de Colombia S.A."

COMPANY_TAX_ID = "800.057.310"

COMMERCIAL_CONTACT_NAME = "Germán González"

COMMERCIAL_CONTACT_PHONE = "+57 320 2753904"

COMMERCIAL_CONTACT_EMAIL = "german.gonzalez@la.nec.com"


# ============================================================
# FORMA DE PAGO
# ============================================================

PAYMENT_TERMS = """
Pago de acuerdo con las condiciones comerciales acordadas
con el cliente.
""".strip()


# ============================================================
# TÉRMINOS Y CONDICIONES
# ============================================================

TERMS_CONDITIONS = """
• Los precios están expresados en la moneda indicada en la oferta.
• La oferta está sujeta a disponibilidad.
• El tiempo de entrega se cuenta a partir de la recepción de la orden de compra.
• Los impuestos aplicables se calcularán de acuerdo con la legislación vigente.
• La validez de la oferta corresponde a la fecha indicada en la cotización.
""".strip()


# ============================================================
# COLORES
# ============================================================

NEC_BLUE = "005BAC"

LIGHT_BLUE = "D9EAF7"

LIGHT_GRAY = "F2F2F2"

MEDIUM_GRAY = "B7B7B7"

DARK_GRAY = "404040"

WHITE = "FFFFFF"


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def numero(valor, default=0.0):

    try:

        if valor is None:
            return default

        return float(valor)

    except (TypeError, ValueError):

        return default


def texto(valor):

    if valor is None:
        return ""

    return str(valor)


def poner_borde_inferior(
    ws,
    fila,
    columna_inicio,
    columna_fin,
    color="D9D9D9",
):

    side = Side(
        style="thin",
        color=color,
    )

    for columna in range(
        columna_inicio,
        columna_fin + 1,
    ):

        celda = ws.cell(
            fila,
            columna,
        )

        celda.border = Border(
            bottom=side,
        )


def poner_total(
    ws,
    fila,
    etiqueta,
    valor,
    destacado=False,
):

    ws.merge_cells(
        start_row=fila,
        start_column=4,
        end_row=fila,
        end_column=5,
    )

    etiqueta_cell = ws.cell(
        fila,
        4,
        etiqueta,
    )

    valor_cell = ws.cell(
        fila,
        6,
        numero(valor),
    )

    etiqueta_cell.alignment = Alignment(
        horizontal="right",
        vertical="center",
    )

    valor_cell.alignment = Alignment(
        horizontal="right",
        vertical="center",
    )

    valor_cell.number_format = '#,##0.00'

    if destacado:

        etiqueta_cell.font = Font(
            bold=True,
            size=12,
            color=WHITE,
        )

        valor_cell.font = Font(
            bold=True,
            size=12,
            color=WHITE,
        )

        etiqueta_cell.fill = PatternFill(
            fill_type="solid",
            fgColor=NEC_BLUE,
        )

        valor_cell.fill = PatternFill(
            fill_type="solid",
            fgColor=NEC_BLUE,
        )

        # Como D:E están combinadas, rellenamos E
        # también para que el bloque se vea completo.
        ws.cell(
            fila,
            5,
        ).fill = PatternFill(
            fill_type="solid",
            fgColor=NEC_BLUE,
        )

        ws.row_dimensions[fila].height = 23

    else:

        etiqueta_cell.font = Font(
            bold=True,
            size=10,
        )

        valor_cell.font = Font(
            size=10,
        )


# ============================================================
# GENERADOR PRINCIPAL
# ============================================================

def generar_excel_cotizacion(
    cotizacion,
    settings=None,
    cliente=None,
):

    """
    Genera el archivo Excel comercial de una cotización.

    cotizacion:
        Diccionario con datos generales y lista "items".

    settings:
        Se mantiene por compatibilidad con main_with_quotations.py.
        Los datos fijos de empresa/comercial se toman de este
        mismo archivo.

    cliente:
        Diccionario con los datos del cliente.

    Retorna:
        BytesIO listo para StreamingResponse.
    """

    settings = settings or {}
    cliente = cliente or {}

    # ========================================================
    # WORKBOOK
    # ========================================================

    wb = Workbook()

    ws = wb.active

    ws.title = "Cotización"

    ws.sheet_view.showGridLines = False


    # ========================================================
    # CONFIGURACIÓN DE IMPRESIÓN
    # ========================================================

    ws.page_setup.orientation = "landscape"

    ws.page_setup.paperSize = (
        ws.PAPERSIZE_A4
    )

    ws.page_setup.fitToWidth = 1

    ws.page_setup.fitToHeight = 0

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_margins.left = 0.25

    ws.page_margins.right = 0.25

    ws.page_margins.top = 0.30

    ws.page_margins.bottom = 0.30

    ws.page_margins.header = 0.10

    ws.page_margins.footer = 0.10


    # ========================================================
    # ANCHO DE COLUMNAS
    #
    # A-B-C = cliente
    # D     = separación visual / cantidad
    # E-F   = empresa / precios
    # ========================================================

    ws.column_dimensions["A"].width = 23

    ws.column_dimensions["B"].width = 25

    ws.column_dimensions["C"].width = 30

    ws.column_dimensions["D"].width = 14

    ws.column_dimensions["E"].width = 23

    ws.column_dimensions["F"].width = 23


    # ========================================================
    # ALTURAS CABECERA
    # ========================================================

    ws.row_dimensions[1].height = 44

    ws.row_dimensions[2].height = 23

    ws.row_dimensions[3].height = 23

    ws.row_dimensions[4].height = 23

    ws.row_dimensions[5].height = 20

    ws.row_dimensions[6].height = 20


    # ========================================================
    # LOGO
    # ========================================================

    if LOGO_PATH.exists():

        try:

            logo = XLImage(
                str(LOGO_PATH)
            )

            max_width = 175

            max_height = 55

            factor = min(
                max_width / logo.width,
                max_height / logo.height,
                1,
            )

            logo.width = (
                logo.width * factor
            )

            logo.height = (
                logo.height * factor
            )

            ws.add_image(
                logo,
                "A1",
            )

            print(
                "[EXCEL] Logo cargado:",
                LOGO_PATH,
            )

        except Exception as exc:

            print(
                "[EXCEL] Error cargando logo:",
                exc,
            )

    else:

        print(
            "[EXCEL] Logo no encontrado:",
            LOGO_PATH,
        )


    # ========================================================
    # COTIZACIÓN - SUPERIOR DERECHA
    # ========================================================

    ws.merge_cells(
        "E1:F1"
    )

    ws["E1"] = "COTIZACIÓN"

    ws["E1"].font = Font(
        bold=True,
        size=18,
        color="000000",
    )

    ws["E1"].alignment = Alignment(
        horizontal="right",
        vertical="center",
    )


    ws.merge_cells(
        "E2:F2"
    )

    ws["E2"] = texto(
        cotizacion.get(
            "quotation_number"
        )
    )

    ws["E2"].font = Font(
        bold=True,
        size=12,
    )

    ws["E2"].alignment = Alignment(
        horizontal="right",
        vertical="center",
    )


    ws.merge_cells(
        "E3:F3"
    )

    ws["E3"] = (
        "Versión "
        +
        texto(
            cotizacion.get(
                "version"
            )
        )
    )

    ws["E3"].font = Font(
        size=11,
    )

    ws["E3"].alignment = Alignment(
        horizontal="right",
        vertical="center",
    )


    ws.merge_cells(
        "E4:F4"
    )

    ws["E4"] = texto(
        cotizacion.get(
            "fecha"
        )
    )

    ws["E4"].font = Font(
        size=11,
    )

    ws["E4"].alignment = Alignment(
        horizontal="right",
        vertical="center",
    )


    # ========================================================
    # DATOS DEL CLIENTE - IZQUIERDA
    # ========================================================

    fila_cliente = 8

    datos_cliente = [

        (
            "Cliente",
            cotizacion.get(
                "client_name"
            ),
        ),

        (
            "Razón social",
            cliente.get(
                "razon_social"
            ),
        ),

        (
            "Identificación fiscal",
            cliente.get(
                "identificacion_fiscal"
            ),
        ),

        (
            "Asunto",
            cotizacion.get(
                "asunto"
            ),
        ),

        (
            "Fecha",
            cotizacion.get(
                "fecha"
            ),
        ),

        (
            "Válida hasta",
            cotizacion.get(
                "valida_hasta"
            ),
        ),

        (
            "Lead Time",
            cotizacion.get(
                "lead_time"
            ),
        ),

        (
            "Moneda",
            cotizacion.get(
                "moneda"
            ),
        ),
    ]


    for etiqueta, valor in datos_cliente:

        etiqueta_cell = ws.cell(
            fila_cliente,
            1,
            etiqueta,
        )

        etiqueta_cell.font = Font(
            bold=True,
            size=11,
        )

        etiqueta_cell.alignment = Alignment(
            vertical="center",
        )


        ws.merge_cells(
            start_row=fila_cliente,
            start_column=2,
            end_row=fila_cliente,
            end_column=3,
        )

        valor_cell = ws.cell(
            fila_cliente,
            2,
            texto(valor),
        )

        valor_cell.font = Font(
            size=11,
        )

        valor_cell.alignment = Alignment(
            vertical="center",
            wrap_text=True,
        )

        ws.row_dimensions[
            fila_cliente
        ].height = 22

        fila_cliente += 1


    # ========================================================
    # DATOS NEC - DERECHA
    # ========================================================

    fila_empresa = 8


    ws.merge_cells(
        start_row=fila_empresa,
        start_column=5,
        end_row=fila_empresa,
        end_column=6,
    )

    empresa_cell = ws.cell(
        fila_empresa,
        5,
        COMPANY_NAME,
    )

    empresa_cell.font = Font(
        bold=True,
        size=14,
    )

    empresa_cell.alignment = Alignment(
        vertical="center",
    )

    fila_empresa += 1


    ws.merge_cells(
        start_row=fila_empresa,
        start_column=5,
        end_row=fila_empresa,
        end_column=6,
    )

    cell = ws.cell(
        fila_empresa,
        5,
        f"NIT: {COMPANY_TAX_ID}",
    )

    cell.font = Font(
        size=11,
    )

    fila_empresa += 1


    ws.merge_cells(
        start_row=fila_empresa,
        start_column=5,
        end_row=fila_empresa,
        end_column=6,
    )

    cell = ws.cell(
        fila_empresa,
        5,
        (
            "Contacto comercial: "
            f"{COMMERCIAL_CONTACT_NAME}"
        ),
    )

    cell.font = Font(
        size=11,
    )

    fila_empresa += 1


    ws.merge_cells(
        start_row=fila_empresa,
        start_column=5,
        end_row=fila_empresa,
        end_column=6,
    )

    cell = ws.cell(
        fila_empresa,
        5,
        (
            "Tel: "
            f"{COMMERCIAL_CONTACT_PHONE}"
        ),
    )

    cell.font = Font(
        size=11,
    )

    fila_empresa += 1


    ws.merge_cells(
        start_row=fila_empresa,
        start_column=5,
        end_row=fila_empresa,
        end_column=6,
    )

    cell = ws.cell(
        fila_empresa,
        5,
        COMMERCIAL_CONTACT_EMAIL,
    )

    cell.font = Font(
        size=11,
    )


    # ========================================================
    # ALINEACIÓN BLOQUE EMPRESA
    # ========================================================

    for fila_actual in range(
        8,
        fila_empresa + 1,
    ):

        ws.cell(
            fila_actual,
            5,
        ).alignment = Alignment(
            vertical="center",
            wrap_text=True,
        )


    # ========================================================
    # POSICIÓN DE LA TABLA
    # ========================================================

    fila = max(
        fila_cliente,
        fila_empresa + 1,
    ) + 2


    # ========================================================
    # ENCABEZADO DE PRODUCTOS
    # ========================================================

    encabezados = [
        "#",
        "SKU",
        "Descripción",
        "Cantidad",
        "Precio unitario",
        "Total",
    ]

    fila_encabezado = fila

    for columna, encabezado in enumerate(
        encabezados,
        start=1,
    ):

        cell = ws.cell(
            fila,
            columna,
            encabezado,
        )

        cell.font = Font(
            bold=True,
            size=10,
            color=WHITE,
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=NEC_BLUE,
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    ws.row_dimensions[
        fila
    ].height = 28

    fila += 1


    # ========================================================
    # ITEMS
    #
    # No mostramos:
    # - precio lista
    # - descuento interno
    # - costo
    # - GP de línea
    #
    # Esos datos quedan internos.
    # ========================================================

    items = (
        cotizacion.get(
            "items"
        )
        or []
    )

    for indice, item in enumerate(
        items,
        start=1,
    ):

        line_number = (
            item.get(
                "line_number"
            )
            or indice
        )

        sku = texto(
            item.get(
                "sku"
            )
        )

        descripcion = texto(
            item.get(
                "description"
            )
        )

        cantidad = numero(
            item.get(
                "quantity"
            )
        )

        precio_unitario = numero(
            item.get(
                "unit_sale_price"
            )
        )

        total_linea = numero(
            item.get(
                "sale_total"
            )
        )


        valores = [
            line_number,
            sku,
            descripcion,
            cantidad,
            precio_unitario,
            total_linea,
        ]


        for columna, valor in enumerate(
            valores,
            start=1,
        ):

            cell = ws.cell(
                fila,
                columna,
                valor,
            )

            cell.font = Font(
                size=10,
            )

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )


        # Número de línea
        ws.cell(
            fila,
            1,
        ).alignment = Alignment(
            horizontal="center",
            vertical="top",
        )


        # Cantidad
        ws.cell(
            fila,
            4,
        ).number_format = '#,##0.####'

        ws.cell(
            fila,
            4,
        ).alignment = Alignment(
            horizontal="right",
            vertical="top",
        )


        # Precio
        ws.cell(
            fila,
            5,
        ).number_format = '#,##0.00'

        ws.cell(
            fila,
            5,
        ).alignment = Alignment(
            horizontal="right",
            vertical="top",
        )


        # Total
        ws.cell(
            fila,
            6,
        ).number_format = '#,##0.00'

        ws.cell(
            fila,
            6,
        ).alignment = Alignment(
            horizontal="right",
            vertical="top",
        )


        poner_borde_inferior(
            ws,
            fila,
            1,
            6,
        )


        ws.row_dimensions[
            fila
        ].height = 30

        fila += 1


    # ========================================================
    # TOTALES
    # ========================================================

    fila += 1


    poner_total(
        ws,
        fila,
        "Subtotal",
        cotizacion.get(
            "subtotal_venta"
        ),
    )

    fila += 1


    product_tax_total = numero(
        cotizacion.get(
            "product_tax_total"
        )
    )

    if product_tax_total:

        poner_total(
            ws,
            fila,
            "Otros impuestos",
            product_tax_total,
        )

        fila += 1


    iva_nombre = (
        texto(
            cotizacion.get(
                "iva_nombre"
            )
        )
        or "IVA"
    )

    iva_porcentaje = numero(
        cotizacion.get(
            "iva_porcentaje"
        )
    )

    etiqueta_iva = iva_nombre

    if iva_porcentaje:

        etiqueta_iva = (
            f"{iva_nombre} "
            f"({iva_porcentaje:g}%)"
        )


    poner_total(
        ws,
        fila,
        etiqueta_iva,
        cotizacion.get(
            "iva_total"
        ),
    )

    fila += 1


    poner_total(
        ws,
        fila,
        "TOTAL",
        cotizacion.get(
            "grand_total"
        ),
        destacado=True,
    )

    fila += 1


    # ========================================================
    # FORMA DE PAGO
    # ========================================================

    if PAYMENT_TERMS:

        fila += 2

        ws.merge_cells(
            start_row=fila,
            start_column=1,
            end_row=fila,
            end_column=6,
        )

        cell = ws.cell(
            fila,
            1,
            "FORMA DE PAGO",
        )

        cell.font = Font(
            bold=True,
            size=11,
            color=NEC_BLUE,
        )

        fila += 1


        ws.merge_cells(
            start_row=fila,
            start_column=1,
            end_row=fila + 1,
            end_column=6,
        )

        cell = ws.cell(
            fila,
            1,
            PAYMENT_TERMS,
        )

        cell.font = Font(
            size=10,
        )

        cell.alignment = Alignment(
            vertical="top",
            wrap_text=True,
        )

        ws.row_dimensions[
            fila
        ].height = 28

        fila += 3


    # ========================================================
    # TÉRMINOS Y CONDICIONES
    # ========================================================

    if TERMS_CONDITIONS:

        fila += 1

        ws.merge_cells(
            start_row=fila,
            start_column=1,
            end_row=fila,
            end_column=6,
        )

        cell = ws.cell(
            fila,
            1,
            "TÉRMINOS Y CONDICIONES",
        )

        cell.font = Font(
            bold=True,
            size=11,
            color=NEC_BLUE,
        )

        fila += 1


        numero_lineas = max(
            5,
            TERMS_CONDITIONS.count(
                "\n"
            ) + 1,
        )


        ws.merge_cells(
            start_row=fila,
            start_column=1,
            end_row=fila + numero_lineas - 1,
            end_column=6,
        )

        cell = ws.cell(
            fila,
            1,
            TERMS_CONDITIONS,
        )

        cell.font = Font(
            size=9,
            color=DARK_GRAY,
        )

        cell.alignment = Alignment(
            vertical="top",
            wrap_text=True,
        )

        ws.row_dimensions[
            fila
        ].height = 70

        fila += numero_lineas


    # ========================================================
    # PIE DE PÁGINA
    # ========================================================

    ws.oddFooter.center.text = (
        f"{COMPANY_NAME} - "
        f"NIT {COMPANY_TAX_ID}"
    )

    ws.oddFooter.center.size = 8

    ws.oddFooter.center.color = "808080"


    ws.oddFooter.right.text = (
        "Página &P de &N"
    )

    ws.oddFooter.right.size = 8

    ws.oddFooter.right.color = "808080"


    # ========================================================
    # REPETIR ENCABEZADO DE PRODUCTOS AL IMPRIMIR
    # ========================================================

    ws.print_title_rows = (
        f"{fila_encabezado}:{fila_encabezado}"
    )


    # ========================================================
    # ÁREA DE IMPRESIÓN
    # ========================================================

    ws.print_area = (
        f"A1:F{ws.max_row}"
    )


    # ========================================================
    # ZOOM
    # ========================================================

    ws.sheet_view.zoomScale = 90


    # ========================================================
    # GUARDAR EN MEMORIA
    # ========================================================

    output = BytesIO()

    wb.save(
        output
    )

    output.seek(0)

    return output