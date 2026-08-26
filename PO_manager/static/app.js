// ============================================================
// PURCHASE ORDER MANAGER + COTIZADOR
// app.js
// ============================================================

let purchaseOrders = [];
let clientes = [];
let cotizaciones = [];
let cotizacionTaxes = null;

let poAEliminar = null;


// ============================================================
// ELEMENTOS PRINCIPALES
// ============================================================

const vistaPO =
    document.getElementById("vistaPO");

const vistaClientes =
    document.getElementById("vistaClientes");

const vistaCotizaciones =
    document.getElementById("vistaCotizaciones");

const navPO =
    document.getElementById("navPO");

const navClientes =
    document.getElementById("navClientes");

const navCotizaciones =
    document.getElementById("navCotizaciones");

const tablaPO =
    document.getElementById("tablaPO");

const tablaClientes =
    document.getElementById("tablaClientes");

const tablaCotizaciones =
    document.getElementById("tablaCotizaciones");

const modal =
    document.getElementById("modal");

const modalCliente =
    document.getElementById("modalCliente");

const modalEliminar =
    document.getElementById("modalEliminar");

const modalCotizacion =
    document.getElementById("modalCotizacion");

const modalImpuestosCotizador =
    document.getElementById("modalImpuestosCotizador");

const formPO =
    document.getElementById("formPO");

const formCliente =
    document.getElementById("formCliente");

const formCotizacion =
    document.getElementById("formCotizacion");

const formImpuestosCotizador =
    document.getElementById("formImpuestosCotizador");


// ============================================================
// UTILIDADES
// ============================================================

function escapeHtml(text) {

    const div =
        document.createElement("div");

    div.textContent =
        text ?? "";

    return div.innerHTML;
}


function numero(valor) {

    const n =
        Number(valor);

    return Number.isFinite(n)
        ? n
        : 0;
}


function formatearNumero(valor) {

    return numero(valor)
        .toLocaleString(
            "en-US",
            {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }
        );
}


function formatearDinero(
    valor,
    moneda = ""
) {

    return `${moneda} ${formatearNumero(valor)}`;
}


function hoyISO() {

    const ahora =
        new Date();

    const local =
        new Date(
            ahora.getTime()
            -
            ahora.getTimezoneOffset()
            *
            60000
        );

    return local
        .toISOString()
        .slice(0, 10);
}


// ============================================================
// NOTIFICACIONES
// ============================================================

function notificar(
    mensaje,
    tipo = "success"
) {

    const notification =
        document.getElementById(
            "notification"
        );

    if (!notification) {
        return;
    }

    notification.textContent =
        mensaje;

    notification.className =
        `notification show ${tipo}`;

    setTimeout(
        () => {

            notification.className =
                "notification";

        },
        3000
    );
}


// ============================================================
// NAVEGACIÓN
// ============================================================

function activarVista(vista, nav) {

    [
        vistaPO,
        vistaCotizaciones,
        vistaClientes
    ].forEach(
        item => {

            if (item) {
                item.classList.remove("active");
            }
        }
    );

    [
        navPO,
        navCotizaciones,
        navClientes
    ].forEach(
        item => {

            if (item) {
                item.classList.remove("active");
            }
        }
    );

    vista.classList.add("active");
    nav.classList.add("active");
}


function mostrarVistaPO() {

    activarVista(
        vistaPO,
        navPO
    );
}


function mostrarVistaCotizaciones() {

    activarVista(
        vistaCotizaciones,
        navCotizaciones
    );
}


function mostrarVistaClientes() {

    activarVista(
        vistaClientes,
        navClientes
    );
}


navPO.addEventListener(
    "click",
    mostrarVistaPO
);


navCotizaciones.addEventListener(
    "click",
    mostrarVistaCotizaciones
);


navClientes.addEventListener(
    "click",
    mostrarVistaClientes
);


// ============================================================
// CARGAR TODO
// ============================================================

async function cargarTodo() {

    await cargarClientes();

    await cargarPOs();

    await cargarCotizaciones();
}


// ============================================================
// CLIENTES
// ============================================================

async function cargarClientes() {

    try {

        const response =
            await fetch(
                "/api/clients"
            );

        if (!response.ok) {

            throw new Error(
                "No fue posible cargar clientes"
            );
        }

        clientes =
            await response.json();

        llenarSelectorClientes();

        llenarSelectoresCotizacion();

        renderClientes();
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


// ============================================================
// SELECT CLIENTES PARA PO
// ============================================================

function llenarSelectorClientes() {

    const select =
        document.getElementById(
            "cliente_id"
        );

    if (!select) {
        return;
    }

    const valorActual =
        select.value;

    select.innerHTML = `
        <option value="">
            Seleccione cliente...
        </option>
    `;

    for (const cliente of clientes) {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            cliente.id;

        option.textContent =
            cliente.pais
                ? `${cliente.nombre} - ${cliente.pais}`
                : cliente.nombre;

        select.appendChild(
            option
        );
    }

    if (
        [...select.options]
            .some(
                option =>
                    option.value === valorActual
            )
    ) {

        select.value =
            valorActual;
    }

    llenarFiltroClientes();
}


// ============================================================
// FILTRO CLIENTES PO
// ============================================================

function llenarFiltroClientes() {

    const select =
        document.getElementById(
            "filtroCliente"
        );

    if (!select) {
        return;
    }

    const actual =
        select.value;

    select.innerHTML = `
        <option value="">
            Todos
        </option>
    `;

    for (const cliente of clientes) {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            cliente.nombre;

        option.textContent =
            cliente.nombre;

        select.appendChild(
            option
        );
    }

    select.value =
        actual;
}


// ============================================================
// SELECTS DEL COTIZADOR
// ============================================================

function llenarSelectoresCotizacion() {

    const selectCliente =
        document.getElementById(
            "cotClienteId"
        );

    const filtro =
        document.getElementById(
            "filtroCotCliente"
        );


    if (selectCliente) {

        const actual =
            selectCliente.value;

        selectCliente.innerHTML = `
            <option value="">
                Seleccione cliente...
            </option>
        `;

        clientes.forEach(
            cliente => {

                const option =
                    document.createElement(
                        "option"
                    );

                option.value =
                    cliente.id;

                option.textContent =
                    cliente.nombre;

                selectCliente.appendChild(
                    option
                );
            }
        );

        selectCliente.value =
            actual;
    }


    if (filtro) {

        const actual =
            filtro.value;

        filtro.innerHTML = `
            <option value="">
                Todos
            </option>
        `;

        clientes.forEach(
            cliente => {

                const option =
                    document.createElement(
                        "option"
                    );

                option.value =
                    cliente.nombre;

                option.textContent =
                    cliente.nombre;

                filtro.appendChild(
                    option
                );
            }
        );

        filtro.value =
            actual;
    }
}


// ============================================================
// CLIENTE SELECCIONADO EN PO
// ============================================================

function obtenerClienteSeleccionado() {

    const clienteId =
        Number(
            document.getElementById(
                "cliente_id"
            ).value
        );

    return clientes.find(
        cliente =>
            cliente.id === clienteId
    );
}


// ============================================================
// INFORMACIÓN FINANCIERA CLIENTE
// ============================================================

function actualizarInfoCliente() {

    const cliente =
        obtenerClienteSeleccionado();

    if (!cliente) {

        document.getElementById(
            "clienteMoneda"
        ).textContent =
            "—";

        document.getElementById(
            "clienteImpuesto"
        ).textContent =
            "—";

        document.getElementById(
            "clienteImpuestoPorcentaje"
        ).textContent =
            "0.00%";

        actualizarCalculosFormulario();

        return;
    }

    document.getElementById(
        "clienteMoneda"
    ).textContent =
        cliente.moneda || "—";

    document.getElementById(
        "clienteImpuesto"
    ).textContent =
        cliente.impuesto_nombre || "IVA";

    document.getElementById(
        "clienteImpuestoPorcentaje"
    ).textContent =
        `${numero(
            cliente.impuesto_porcentaje
        ).toFixed(2)}%`;

    actualizarCalculosFormulario();
}


// ============================================================
// RENDER CLIENTES
// ============================================================

function renderClientes() {

    const buscar =
        document.getElementById(
            "buscarCliente"
        )
        ?.value
        .trim()
        .toLowerCase()
        || "";

    const filtrados =
        clientes.filter(
            cliente => {

                const contenido = [

                    cliente.nombre,
                    cliente.razon_social,
                    cliente.identificacion_fiscal,
                    cliente.pais,
                    cliente.impuesto_nombre,
                    cliente.moneda

                ]
                .filter(Boolean)
                .join(" ")
                .toLowerCase();

                return (
                    !buscar ||
                    contenido.includes(buscar)
                );
            }
        );

    tablaClientes.innerHTML =
        "";

    for (
        const cliente
        of filtrados
    ) {

        const tr =
            document.createElement(
                "tr"
            );

        tr.innerHTML = `

            <td>
                <strong>
                    ${escapeHtml(cliente.nombre)}
                </strong>
            </td>

            <td>
                ${escapeHtml(
                    cliente.razon_social || "—"
                )}
            </td>

            <td>
                ${escapeHtml(
                    cliente.identificacion_fiscal || "—"
                )}
            </td>

            <td>
                ${escapeHtml(
                    cliente.pais || "—"
                )}
            </td>

            <td>
                ${escapeHtml(
                    cliente.impuesto_nombre || "IVA"
                )}
            </td>

            <td class="number-column">
                ${formatearNumero(
                    cliente.impuesto_porcentaje
                )}%
            </td>

            <td>
                ${escapeHtml(
                    cliente.moneda || "USD"
                )}
            </td>

            <td class="actions-column">

                <button
                    type="button"
                    class="btn btn-small btn-secondary"
                    onclick="editarCliente(${cliente.id})"
                >
                    Editar
                </button>

                <button
                    type="button"
                    class="btn btn-small btn-secondary"
                    onclick="configurarImpuestosCotizador(${cliente.id})"
                >
                    Impuestos cotizador
                </button>

            </td>
        `;

        tablaClientes.appendChild(
            tr
        );
    }
}


// ============================================================
// COTIZACIONES - CARGAR
// ============================================================

async function cargarCotizaciones() {

    try {

        const response =
            await fetch(
                "/api/quotations"
            );

        if (!response.ok) {

            throw new Error(
                "No fue posible cargar cotizaciones"
            );
        }

        cotizaciones =
            await response.json();

        renderCotizaciones();
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


// ============================================================
// FILTRAR COTIZACIONES
// ============================================================

function obtenerCotizacionesFiltradas() {

    const buscar =
        document.getElementById(
            "buscarCotizacion"
        )
        ?.value
        .trim()
        .toLowerCase()
        || "";

    const cliente =
        document.getElementById(
            "filtroCotCliente"
        )
        ?.value
        || "";

    const estatus =
        document.getElementById(
            "filtroCotEstatus"
        )
        ?.value
        || "";

    return cotizaciones.filter(
        cot => {

            const texto = [

                cot.quotation_number,
                cot.client_name,
                cot.asunto,
                cot.estatus,
                cot.fecha,
                cot.version

            ]
            .filter(Boolean)
            .join(" ")
            .toLowerCase();

            if (
                buscar &&
                !texto.includes(buscar)
            ) {

                return false;
            }

            if (
                cliente &&
                cot.client_name !== cliente
            ) {

                return false;
            }

            if (
                estatus &&
                cot.estatus !== estatus
            ) {

                return false;
            }

            return true;
        }
    );
}

// ------------------------------------------------------------
// Para estadísticas usamos solamente la versión más reciente
// de cada número de cotización.
// ------------------------------------------------------------



// ============================================================
// RENDER COTIZACIONES
// ============================================================

function renderCotizaciones() {

    llenarSelectoresCotizacion();

    // Todas las cotizaciones que pasan los filtros
    const datos = obtenerCotizacionesFiltradas();

    tablaCotizaciones.innerHTML = "";


    // ========================================================
    // ÚLTIMA VERSIÓN DE CADA COTIZACIÓN
    // Solo estas cuentan para las estadísticas superiores.
    // ========================================================

    const ultimasVersiones = Object.values(
        datos.reduce(
            (acc, cot) => {

                const clave = cot.quotation_number;

                if (
                    !acc[clave] ||
                    Number(cot.version) >
                    Number(acc[clave].version)
                ) {
                    acc[clave] = cot;
                }

                return acc;
            },
            {}
        )
    );


    // ========================================================
    // TOTALES - SOLO ÚLTIMAS VERSIONES
    // ========================================================

    let venta = 0;
    let costo = 0;
    let gp = 0;


    ultimasVersiones.forEach(
        cot => {

            venta += numero(
                cot.subtotal_venta
            );

            costo += numero(
                cot.total_costo
            );

            gp += numero(
                cot.gross_profit
            );
        }
    );


    // ========================================================
    // TABLA
    // Aquí mostramos TODAS las versiones
    // ========================================================

    datos.forEach(
        cot => {

            const impuestos =
                numero(
                    cot.product_tax_total
                )
                +
                numero(
                    cot.iva_total
                );


            const tr =
                document.createElement("tr");


            tr.innerHTML = `

                <td>
                    <strong>
                        ${escapeHtml(
                            cot.quotation_number
                        )}
                    </strong>
                </td>

                <td>
                    v${escapeHtml(
                        cot.version
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        cot.client_name || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        cot.fecha || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        cot.asunto || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        cot.moneda || ""
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        cot.subtotal_venta
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        cot.total_costo
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        cot.gross_profit
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        cot.gross_profit_percentage
                    )}%
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        impuestos
                    )}
                </td>

                <td class="number-column">
                    <strong>
                        ${formatearNumero(
                            cot.grand_total
                        )}
                    </strong>
                </td>

                <td>
                    ${escapeHtml(
                        cot.estatus || "Borrador"
                    )}
                </td>

                <td class="actions-column">

                    <button
                        type="button"
                        class="btn btn-small btn-secondary"
                        onclick="abrirCotizacion(${cot.id})"
                    >
                        Abrir
                    </button>

                    <button
                        type="button"
                        class="btn btn-small btn-primary"
                        onclick="nuevaVersionCotizacion(${cot.id})"
                    >
                        Nueva versión
                    </button>

                    <button
                        type="button"
                        class="btn btn-small btn-secondary"
                        onclick="exportarCotizacion(${cot.id})"
                    >
                        Excel
                    </button>

                </td>
            `;


            tablaCotizaciones.appendChild(tr);
        }
    );


    // ========================================================
    // GP CONSOLIDADO
    // ========================================================

    const gpPct =
        venta > 0
            ? (gp / venta) * 100
            : 0;


    // ========================================================
    // DASHBOARD
    // ========================================================

    document.getElementById(
        "totalCotizaciones"
    ).textContent =
        ultimasVersiones.length;


    document.getElementById(
        "ventaCotizaciones"
    ).textContent =
        formatearNumero(
            venta
        );


    document.getElementById(
        "costoCotizaciones"
    ).textContent =
        formatearNumero(
            costo
        );


    document.getElementById(
        "gpCotizaciones"
    ).textContent =
        formatearNumero(
            gp
        );


    document.getElementById(
        "gpPctCotizaciones"
    ).textContent =
        `${formatearNumero(gpPct)}%`;


    // ========================================================
    // CONTADOR DEL HISTÓRICO
    // ========================================================

    document.getElementById(
        "contadorCotizaciones"
    ).textContent =
        `${datos.length} ${
            datos.length === 1
                ? "registro"
                : "registros"
        }`;


    // ========================================================
    // MENSAJE SIN COTIZACIONES
    // ========================================================

    document.getElementById(
        "sinCotizaciones"
    ).style.display =
        datos.length
            ? "none"
            : "block";
}

// ============================================================
// EXPORTAR COTIZACIÓN A EXCEL
// ============================================================

function exportarCotizacion(id) {

    if (!id) {
        return;
    }

    window.location.href =
        `/api/quotations/${id}/export`;
}

// ============================================================
// IMPUESTOS DEL CLIENTE PARA COTIZACIÓN
// ============================================================

async function cargarTaxesCotizacion(
    clienteId
) {

    cotizacionTaxes =
        null;

    if (!clienteId) {

        actualizarInfoTaxesCotizacion();

        return;
    }

    const response =
        await fetch(
            `/api/clients/${clienteId}/quotation-taxes`
        );

    if (!response.ok) {

        const error =
            await response.json()
                .catch(
                    () => ({})
                );

        throw new Error(
            error.detail ||
            "No fue posible cargar los impuestos del cliente"
        );
    }

    cotizacionTaxes =
        await response.json();

    actualizarInfoTaxesCotizacion();
}


// ============================================================
// MOSTRAR IMPUESTOS EN COTIZADOR
// ============================================================

function actualizarInfoTaxesCotizacion() {

    const taxes =
        cotizacionTaxes;


    document.getElementById(
        "cotMoneda"
    ).textContent =
        taxes?.currency || "—";


    document.getElementById(
        "cotIvaNombre"
    ).textContent =
        taxes?.iva?.tax_name
        || "IVA";


    document.getElementById(
        "cotResumenIvaNombre"
    ).textContent =
        taxes?.iva?.tax_name
        || "IVA";


    document.getElementById(
        "cotIvaPct"
    ).textContent =
        `${formatearNumero(
            taxes?.iva?.tax_percentage
        )}%`;


    document.getElementById(
        "cotTaxHardware"
    ).textContent =
        `${formatearNumero(
            taxes
                ?.product_taxes
                ?.hardware
                ?.tax_percentage
        )}%`;


    document.getElementById(
        "cotTaxSoftware"
    ).textContent =
        `${formatearNumero(
            taxes
                ?.product_taxes
                ?.software
                ?.tax_percentage
        )}%`;


    document.getElementById(
        "cotTaxServicios"
    ).textContent =
        `${formatearNumero(
            taxes
                ?.product_taxes
                ?.servicios
                ?.tax_percentage
        )}%`;


    recalcularCotizacion();
}


// ============================================================
// OBTENER IMPUESTO POR TIPO
// ============================================================

function impuestoTipoCotizacion(
    tipo
) {

    return numero(
        cotizacionTaxes
            ?.product_taxes
            ?.[tipo]
            ?.tax_percentage
    );
}


// ============================================================
// CREAR LÍNEA DINÁMICA
// ============================================================

function crearFilaCotizacion(
    item = {}
) {

    const tbody =
        document.getElementById(
            "cotLineas"
        );

    const tr =
        document.createElement(
            "tr"
        );

    tr.className =
        "quote-line";


    tr.innerHTML = `

        <td class="quote-line-number">
        </td>

        <td>

            <input
                class="quote-input q-sku"
                type="text"
                value="${escapeHtml(
                    item.sku || ""
                )}"
                placeholder="SKU"
            >

        </td>

        <td>

            <input
                class="quote-input q-description"
                type="text"
                value="${escapeHtml(
                    item.description || ""
                )}"
                placeholder="Descripción"
            >

        </td>

        <td>

            <select
                class="quote-input q-type"
            >

                <option value="hardware">
                    Hardware
                </option>

                <option value="software">
                    Software
                </option>

                <option value="servicios">
                    Servicios
                </option>

            </select>

        </td>

        <td>

            <input
                class="quote-input q-list"
                type="number"
                min="0"
                step="0.01"
                value="${numero(
                    item.list_price
                )}"
            >

        </td>

        <td>

            <input
                class="quote-input q-discount"
                type="number"
                min="0"
                max="100"
                step="0.01"
                value="${numero(
                    item.discount_percentage
                )}"
            >

        </td>

        <td>

            <input
                class="quote-input q-qty"
                type="number"
                min="0"
                step="1"
                value="${
                    numero(
                        item.quantity
                    ) || 1
                }"
            >

        </td>

        <td>

            <input
                class="quote-input q-gp"
                type="number"
                min="0"
                max="99.99"
                step="0.01"
                value="${numero(
                    item.gp_percentage
                )}"
            >

        </td>

        <td
            class="number-column q-cost"
        >
            0.00
        </td>

        <td
            class="number-column q-sale"
        >
            0.00
        </td>

        <td
            class="number-column q-product-tax"
        >
            0.00
        </td>

        <td
            class="number-column q-iva"
        >
            0.00
        </td>

        <td
            class="number-column q-total"
        >
            0.00
        </td>

        <td>

            <button
                type="button"
                class="quote-remove"
                title="Quitar línea"
            >
                ×
            </button>

        </td>
    `;


    tr.querySelector(
        ".q-type"
    ).value =
        item.product_type
        || "hardware";


    tr.querySelectorAll(
        "input, select"
    ).forEach(
        control => {

            control.addEventListener(
                "input",
                recalcularCotizacion
            );

            control.addEventListener(
                "change",
                recalcularCotizacion
            );
        }
    );


    tr.querySelector(
        ".quote-remove"
    ).addEventListener(
        "click",
        () => {

            tr.remove();

            if (
                !tbody.querySelector(
                    ".quote-line"
                )
            ) {

                crearFilaCotizacion();
            }

            recalcularCotizacion();
        }
    );


    tbody.appendChild(
        tr
    );


    recalcularCotizacion();
}


// ============================================================
// CALCULAR UNA LÍNEA
// ============================================================

function calcularFilaCotizacion(
    tr
) {

    const lista =
        numero(
            tr.querySelector(
                ".q-list"
            ).value
        );


    const descuento =
        numero(
            tr.querySelector(
                ".q-discount"
            ).value
        );


    const cantidad =
        numero(
            tr.querySelector(
                ".q-qty"
            ).value
        );


    const gpPct =
        numero(
            tr.querySelector(
                ".q-gp"
            ).value
        );


    const tipo =
        tr.querySelector(
            ".q-type"
        ).value;


    // --------------------------------------------------------
    // COSTO
    // --------------------------------------------------------

    const unitCost =
        lista
        *
        (
            1
            -
            descuento / 100
        );


    const totalCost =
        unitCost
        *
        cantidad;


    // --------------------------------------------------------
    // VENTA A PARTIR DEL GP
    //
    // GP = (Venta - Costo) / Venta
    //
    // Venta = Costo / (1 - GP)
    // --------------------------------------------------------

    const saleTotal =
        gpPct >= 100
            ? 0
            : totalCost
                /
                (
                    1
                    -
                    gpPct / 100
                );


    // --------------------------------------------------------
    // IMPUESTO SEGÚN TIPO
    // --------------------------------------------------------

    const productTaxPct =
        impuestoTipoCotizacion(
            tipo
        );


    const productTax =
        saleTotal
        *
        productTaxPct
        /
        100;


    // --------------------------------------------------------
    // IVA
    // --------------------------------------------------------

    const ivaPct =
        numero(
            cotizacionTaxes
                ?.iva
                ?.tax_percentage
        );


    const iva =
        saleTotal
        *
        ivaPct
        /
        100;


    // --------------------------------------------------------
    // TOTAL LÍNEA
    // --------------------------------------------------------

    const total =
        saleTotal
        +
        productTax
        +
        iva;


    return {

        totalCost,

        saleTotal,

        productTax,

        iva,

        total
    };
}


// ============================================================
// RECALCULAR TODA LA COTIZACIÓN
// ============================================================

function recalcularCotizacion() {

    const filas =
        Array.from(
            document.querySelectorAll(
                "#cotLineas .quote-line"
            )
        );


    let venta = 0;

    let costo = 0;

    let productTax = 0;

    let iva = 0;

    let total = 0;


    filas.forEach(
        (tr, index) => {

            tr.querySelector(
                ".quote-line-number"
            ).textContent =
                index + 1;


            const calc =
                calcularFilaCotizacion(
                    tr
                );


            tr.querySelector(
                ".q-cost"
            ).textContent =
                formatearNumero(
                    calc.totalCost
                );


            tr.querySelector(
                ".q-sale"
            ).textContent =
                formatearNumero(
                    calc.saleTotal
                );


            tr.querySelector(
                ".q-product-tax"
            ).textContent =
                formatearNumero(
                    calc.productTax
                );


            tr.querySelector(
                ".q-iva"
            ).textContent =
                formatearNumero(
                    calc.iva
                );


            tr.querySelector(
                ".q-total"
            ).textContent =
                formatearNumero(
                    calc.total
                );


            venta +=
                calc.saleTotal;

            costo +=
                calc.totalCost;

            productTax +=
                calc.productTax;

            iva +=
                calc.iva;

            total +=
                calc.total;
        }
    );


    const gp =
        venta
        -
        costo;


    // NO promediamos los GP individuales.
    // Calculamos GP real consolidado.

    const gpPct =
        venta > 0
            ? gp / venta * 100
            : 0;


    const moneda =
        cotizacionTaxes
            ?.currency
        || "";


    document.getElementById(
        "cotResumenVenta"
    ).textContent =
        formatearDinero(
            venta,
            moneda
        );


    document.getElementById(
        "cotResumenCosto"
    ).textContent =
        formatearDinero(
            costo,
            moneda
        );


    document.getElementById(
        "cotResumenGP"
    ).textContent =
        formatearDinero(
            gp,
            moneda
        );


    document.getElementById(
        "cotResumenGPPct"
    ).textContent =
        `${formatearNumero(
            gpPct
        )}%`;


    document.getElementById(
        "cotResumenProductTax"
    ).textContent =
        formatearDinero(
            productTax,
            moneda
        );


    document.getElementById(
        "cotResumenIva"
    ).textContent =
        formatearDinero(
            iva,
            moneda
        );


    document.getElementById(
        "cotResumenTotal"
    ).textContent =
        formatearDinero(
            total,
            moneda
        );
}


// ============================================================
// NUEVA COTIZACIÓN
// ============================================================

async function nuevaCotizacion() {

    formCotizacion.reset();


    document.getElementById(
        "cotizacionModo"
    ).value =
        "new";


    document.getElementById(
        "cotizacionOrigenId"
    ).value =
        "";


    document.getElementById(
        "cotVersion"
    ).value =
        "1";


    document.getElementById(
        "cotNumero"
    ).readOnly =
        false;


    document.getElementById(
        "cotClienteId"
    ).disabled =
        false;


    document.getElementById(
        "cotFecha"
    ).value =
        hoyISO();


    document.getElementById(
        "cotEstatus"
    ).value =
        "Borrador";


    document.getElementById(
        "modalCotizacionTitulo"
    ).textContent =
        "Nueva cotización";


    document.getElementById(
        "btnGuardarCotizacion"
    ).style.display =
        "";


    document.getElementById(
        "btnAgregarLineaCot"
    ).style.display =
        "";


    document.getElementById(
        "cotLineas"
    ).innerHTML =
        "";


    cotizacionTaxes =
        null;


    actualizarInfoTaxesCotizacion();


    crearFilaCotizacion();


    modalCotizacion.classList.add(
        "show"
    );
}


// ============================================================
// ABRIR COTIZACIÓN / NUEVA VERSIÓN
// ============================================================

async function cargarCotizacionEnFormulario(
    id,
    modo
) {

    try {

        const response =
            await fetch(
                `/api/quotations/${id}`
            );


        if (!response.ok) {

            throw new Error(
                "No fue posible abrir la cotización"
            );
        }


        const cot =
            await response.json();


        document.getElementById(
            "cotizacionOrigenId"
        ).value =
            cot.id;


        document.getElementById(
            "cotizacionModo"
        ).value =
            modo;


        document.getElementById(
            "cotClienteId"
        ).value =
            cot.client_id;


        document.getElementById(
            "cotNumero"
        ).value =
            cot.quotation_number;


        document.getElementById(
            "cotVersion"
        ).value =
            modo === "version"
                ? numero(
                    cot.version
                ) + 1
                : cot.version;


        document.getElementById(
            "cotFecha"
        ).value =
            modo === "version"
                ? hoyISO()
                : cot.fecha;


        document.getElementById(
            "cotValidaHasta"
        ).value =
            cot.valida_hasta || "";

        document.getElementById(
            "cotLeadTime"
        ).value =
            cot.lead_time || "";

        document.getElementById(
            "cotAsunto"
        ).value =
            cot.asunto || "";


        document.getElementById(
            "cotEstatus"
        ).value =
            modo === "version"
                ? "Borrador"
                : (
                    cot.estatus
                    || "Borrador"
                );


        document.getElementById(
            "cotNumero"
        ).readOnly =
            true;


        document.getElementById(
            "cotClienteId"
        ).disabled =
            modo === "view";


        document.getElementById(
            "modalCotizacionTitulo"
        ).textContent =
            modo === "version"
                ? `Nueva versión — ${cot.quotation_number}`
                : `${cot.quotation_number} / v${cot.version}`;


        document.getElementById(
            "btnGuardarCotizacion"
        ).style.display =
            modo === "view"
                ? "none"
                : "";


        document.getElementById(
            "btnAgregarLineaCot"
        ).style.display =
            modo === "view"
                ? "none"
                : "";

        document.getElementById(
            "btnActualizarEstatusCotizacion"
        ).style.display =
            modo === "view"
                ? ""
                : "none";

        await cargarTaxesCotizacion(
            cot.client_id
        );


        const tbody =
            document.getElementById(
                "cotLineas"
            );


        tbody.innerHTML =
            "";


        cot.items.forEach(
            item =>
                crearFilaCotizacion(
                    item
                )
        );


        if (!cot.items.length) {

            crearFilaCotizacion();
        }


        const controles =
            formCotizacion.querySelectorAll(
                "#cotLineas input, " +
                "#cotLineas select, " +
                "#cotAsunto, " +
                "#cotFecha, " +
                "#cotValidaHasta"
            );

        controles.forEach(
            control => {
                control.disabled =
                    modo === "view";
            }
        );


        // ============================================================
        // LEAD TIME Y ESTATUS SIEMPRE EDITABLES
        // ============================================================

        document.getElementById(
            "cotLeadTime"
        ).disabled = false;

        document.getElementById(
            "cotEstatus"
        ).disabled = false;


        // El estatus SÍ puede modificarse al abrir una cotización existente

        document.getElementById(
            "cotEstatus"
        ).disabled = false;


        document.querySelectorAll(
            "#cotLineas .quote-remove"
        ).forEach(
            button => {

                button.style.display =
                    modo === "view"
                        ? "none"
                        : "";
            }
        );


        recalcularCotizacion();


        modalCotizacion.classList.add(
            "show"
        );
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


function abrirCotizacion(id) {

    cargarCotizacionEnFormulario(
        id,
        "view"
    );
}


function nuevaVersionCotizacion(id) {

    cargarCotizacionEnFormulario(
        id,
        "version"
    );
}


function cerrarModalCotizacion() {

    modalCotizacion.classList.remove(
        "show"
    );
}


// ============================================================
// PAYLOAD COTIZACIÓN
// ============================================================

function construirPayloadCotizacion() {

    
    const items =
        Array.from(
            document.querySelectorAll(
                "#cotLineas .quote-line"
            )
        )
        .map(
            tr => ({

                sku:
                    tr.querySelector(
                        ".q-sku"
                    )
                    .value
                    .trim(),

                description:
                    tr.querySelector(
                        ".q-description"
                    )
                    .value
                    .trim(),

                product_type:
                    tr.querySelector(
                        ".q-type"
                    ).value,

                list_price:
                    numero(
                        tr.querySelector(
                            ".q-list"
                        ).value
                    ),

                discount_percentage:
                    numero(
                        tr.querySelector(
                            ".q-discount"
                        ).value
                    ),

                quantity:
                    numero(
                        tr.querySelector(
                            ".q-qty"
                        ).value
                    ),

                gp_percentage:
                    numero(
                        tr.querySelector(
                            ".q-gp"
                        ).value
                    )
            })
        );


    return {

        quotation_number:
            document.getElementById(
                "cotNumero"
            )
            .value
            .trim(),

        client_id:
            Number(
                document.getElementById(
                    "cotClienteId"
                ).value
            ),

        asunto:
            document.getElementById(
                "cotAsunto"
            )
            .value
            .trim(),

        fecha:
            document.getElementById(
                "cotFecha"
            ).value,

        valida_hasta:
            document.getElementById(
                "cotValidaHasta"
            ).value,

        lead_time:
            document.getElementById(
                "cotLeadTime"
            )
            .value
            .trim(),

        estatus:
            document.getElementById(
                "cotEstatus"
            ).value,

        items
    };
}


// ============================================================
// GUARDAR COTIZACIÓN
// ============================================================

formCotizacion.addEventListener(
    "submit",
    async event => {

        event.preventDefault();


        const payload =
            construirPayloadCotizacion();


        if (!payload.client_id) {

            notificar(
                "Seleccione un cliente",
                "error"
            );

            return;
        }


        if (
            !payload.quotation_number
        ) {

            notificar(
                "Ingrese el número de cotización",
                "error"
            );

            return;
        }


        if (
            !payload.items.length ||
            payload.items.some(
                item =>
                    !item.sku
            )
        ) {

            notificar(
                "Todas las líneas deben tener SKU",
                "error"
            );

            return;
        }


        if (
            payload.items.some(
                item =>
                    item.gp_percentage >= 100
                    ||
                    item.gp_percentage < 0
            )
        ) {

            notificar(
                "GP debe ser >= 0% y menor de 100%",
                "error"
            );

            return;
        }


        if (
            payload.items.some(
                item =>
                    item.quantity <= 0
            )
        ) {

            notificar(
                "La cantidad debe ser mayor que cero",
                "error"
            );

            return;
        }


        const modo =
            document.getElementById(
                "cotizacionModo"
            ).value;


        const origenId =
            document.getElementById(
                "cotizacionOrigenId"
            ).value;


        let url =
            "/api/quotations";


        if (
            modo === "version"
        ) {

            url =
                `/api/quotations/${origenId}/new-version`;
        }


        const boton =
            document.getElementById(
                "btnGuardarCotizacion"
            );


        boton.disabled =
            true;


        boton.textContent =
            "Guardando...";


        try {

            const response =
                await fetch(
                    url,
                    {
                        method:
                            "POST",

                        headers: {

                            "Content-Type":
                                "application/json"
                        },

                        body:
                            JSON.stringify(
                                payload
                            )
                    }
                );


            if (!response.ok) {

                const error =
                    await response.json()
                        .catch(
                            () => ({})
                        );


                throw new Error(
                    error.detail ||
                    "No fue posible guardar la cotización"
                );
            }


            const guardada =
                await response.json();


            cerrarModalCotizacion();


            await cargarCotizaciones();


            notificar(
                `Cotización ${guardada.quotation_number} v${guardada.version} guardada`
            );
        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
        finally {

            boton.disabled =
                false;

            boton.textContent =
                "Guardar cotización";
        }
    }
);


// ============================================================
// CONFIGURAR IMPUESTOS POR TIPO DE PRODUCTO
// ============================================================

async function configurarImpuestosCotizador(
    clienteId
) {

    try {

        const response =
            await fetch(
                `/api/clients/${clienteId}/quotation-taxes`
            );


        if (!response.ok) {

            throw new Error(
                "No fue posible cargar impuestos del cliente"
            );
        }


        const data =
            await response.json();


        document.getElementById(
            "impuestosCotClienteId"
        ).value =
            clienteId;


        document.getElementById(
            "impuestosCotClienteNombre"
        ).textContent =
            `${data.client_name} — IVA general ${formatearNumero(
                data.iva.tax_percentage
            )}%`;


        const hw =
            data.product_taxes.hardware;


        const sw =
            data.product_taxes.software;


        const srv =
            data.product_taxes.servicios;


        document.getElementById(
            "taxHardwareNombre"
        ).value =
            hw.tax_name || "";


        document.getElementById(
            "taxHardwarePct"
        ).value =
            numero(
                hw.tax_percentage
            );


        document.getElementById(
            "taxSoftwareNombre"
        ).value =
            sw.tax_name || "";


        document.getElementById(
            "taxSoftwarePct"
        ).value =
            numero(
                sw.tax_percentage
            );


        document.getElementById(
            "taxServiciosNombre"
        ).value =
            srv.tax_name || "";


        document.getElementById(
            "taxServiciosPct"
        ).value =
            numero(
                srv.tax_percentage
            );


        modalImpuestosCotizador.classList.add(
            "show"
        );
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


function cerrarModalImpuestosCotizador() {

    modalImpuestosCotizador.classList.remove(
        "show"
    );
}


// ============================================================
// GUARDAR IMPUESTOS COTIZADOR
// ============================================================

formImpuestosCotizador.addEventListener(
    "submit",
    async event => {

        event.preventDefault();


        const clienteId =
            document.getElementById(
                "impuestosCotClienteId"
            ).value;


        const reglas = [

            {
                type:
                    "hardware",

                name:
                    document.getElementById(
                        "taxHardwareNombre"
                    )
                    .value
                    .trim(),

                pct:
                    numero(
                        document.getElementById(
                            "taxHardwarePct"
                        ).value
                    )
            },

            {
                type:
                    "software",

                name:
                    document.getElementById(
                        "taxSoftwareNombre"
                    )
                    .value
                    .trim(),

                pct:
                    numero(
                        document.getElementById(
                            "taxSoftwarePct"
                        ).value
                    )
            },

            {
                type:
                    "servicios",

                name:
                    document.getElementById(
                        "taxServiciosNombre"
                    )
                    .value
                    .trim(),

                pct:
                    numero(
                        document.getElementById(
                            "taxServiciosPct"
                        ).value
                    )
            }
        ];


        const boton =
            document.getElementById(
                "btnGuardarImpuestosCotizador"
            );


        boton.disabled =
            true;


        try {

            for (
                const regla
                of reglas
            ) {

                const response =
                    await fetch(
                        `/api/clients/${clienteId}/quotation-taxes/${regla.type}`,
                        {
                            method:
                                "PUT",

                            headers: {

                                "Content-Type":
                                    "application/json"
                            },

                            body:
                                JSON.stringify({

                                    product_type:
                                        regla.type,

                                    tax_name:
                                        regla.name,

                                    tax_percentage:
                                        regla.pct
                                })
                        }
                    );


                if (!response.ok) {

                    const error =
                        await response.json()
                            .catch(
                                () => ({})
                            );


                    throw new Error(
                        error.detail ||
                        `No fue posible guardar ${regla.type}`
                    );
                }
            }


            cerrarModalImpuestosCotizador();


            notificar(
                "Impuestos del cotizador guardados"
            );
        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
        finally {

            boton.disabled =
                false;
        }
    }
);


// ============================================================
// PURCHASE ORDERS - CARGAR
// ============================================================

async function cargarPOs() {

    try {

        const response =
            await fetch(
                "/api/pos"
            );


        if (!response.ok) {

            throw new Error(
                "No fue posible cargar Purchase Orders"
            );
        }


        purchaseOrders =
            await response.json();


        renderPO();
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


// ============================================================
// FILTRAR PO
// ============================================================

function obtenerPOFiltradas() {

    const buscar =
        document.getElementById(
            "buscar"
        )
        ?.value
        .trim()
        .toLowerCase()
        || "";


    const fechaDesde =
        document.getElementById(
            "filtroFechaDesde"
        )
        ?.value
        || "";


    const fechaHasta =
        document.getElementById(
            "filtroFechaHasta"
        )
        ?.value
        || "";


    const cliente =
        document.getElementById(
            "filtroCliente"
        )
        ?.value
        || "";


    const fabricante =
        document.getElementById(
            "filtroFabricante"
        )
        ?.value
        || "";


    const pm =
        document.getElementById(
            "filtroPM"
        )
        ?.value
        || "";


    const estatus =
        document.getElementById(
            "filtroEstatus"
        )
        ?.value
        || "";


    return purchaseOrders.filter(
        po => {

            const texto = [

                po.cliente,
                po.numero_po_cliente,
                po.gpmid,
                po.asunto,
                po.fabricante,
                po.pm,
                po.estatus

            ]
            .filter(Boolean)
            .join(" ")
            .toLowerCase();


            if (
                buscar &&
                !texto.includes(buscar)
            ) {

                return false;
            }


            if (
                fechaDesde &&
                po.fecha < fechaDesde
            ) {

                return false;
            }


            if (
                fechaHasta &&
                po.fecha > fechaHasta
            ) {

                return false;
            }


            if (
                cliente &&
                po.cliente !== cliente
            ) {

                return false;
            }


            if (
                fabricante &&
                po.fabricante !== fabricante
            ) {

                return false;
            }


            if (
                pm &&
                po.pm !== pm
            ) {

                return false;
            }


            if (
                estatus &&
                po.estatus !== estatus
            ) {

                return false;
            }


            return true;
        }
    );
}


// ============================================================
// RENDER PO
// ============================================================

function renderPO() {

    const datos =
        obtenerPOFiltradas();


    tablaPO.innerHTML =
        "";


    let totalPO =
        0;


    let totalCosto =
        0;


    let totalGP =
        0;


    datos.forEach(
        po => {

            totalPO +=
                numero(
                    po.valor_po
                );


            totalCosto +=
                numero(
                    po.costo_estimado
                );


            totalGP +=
                numero(
                    po.gross_profit
                );


            const tr =
                document.createElement(
                    "tr"
                );


            const archivo =
                po.archivo_url
                    ? `
                        <a
                            href="${escapeHtml(
                                po.archivo_url
                            )}"
                            target="_blank"
                            class="file-link"
                        >
                            ${escapeHtml(
                                po.archivo_nombre
                                || "Archivo"
                            )}
                        </a>
                    `
                    : "—";


            tr.innerHTML = `

                <td>
                    ${escapeHtml(
                        po.cliente || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.numero_po_cliente || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.gpmid || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.asunto || "—"
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        po.valor_po
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.moneda || ""
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.fecha || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.fabricante || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.pm || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        po.estatus || "—"
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        po.gp_porcentaje
                    )}%
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        po.costo_estimado
                    )}
                </td>

                <td class="number-column">
                    ${formatearNumero(
                        po.gross_profit
                    )}
                </td>

                <td>
                    ${archivo}
                </td>

                <td class="actions-column">

                    <button
                        type="button"
                        class="btn btn-small btn-secondary"
                        onclick="editarPO(${po.id})"
                    >
                        Editar
                    </button>

                    <button
                        type="button"
                        class="btn btn-small btn-danger"
                        onclick="eliminarPO(${po.id})"
                    >
                        Eliminar
                    </button>

                </td>
            `;


            tablaPO.appendChild(
                tr
            );
        }
    );


    const gpPct =
        totalPO > 0
            ? totalGP / totalPO * 100
            : 0;


    const setTexto =
        (
            id,
            valor
        ) => {

            const elemento =
                document.getElementById(
                    id
                );

            if (elemento) {

                elemento.textContent =
                    valor;
            }
        };


    setTexto(
        "totalPOs",
        datos.length
    );


    setTexto(
        "valorTotalPO",
        formatearNumero(
            totalPO
        )
    );


    setTexto(
        "costoTotalPO",
        formatearNumero(
            totalCosto
        )
    );


    setTexto(
        "gpTotalPO",
        formatearNumero(
            totalGP
        )
    );


    setTexto(
        "gpPorcentajeTotal",
        `${formatearNumero(gpPct)}%`
    );


    const contador =
        document.getElementById(
            "contadorPO"
        );


    if (contador) {

        contador.textContent =
            `${datos.length} ${
                datos.length === 1
                    ? "registro"
                    : "registros"
            }`;
    }


    const sinPO =
        document.getElementById(
            "sinPO"
        );


    if (sinPO) {

        sinPO.style.display =
            datos.length
                ? "none"
                : "block";
    }
}


// ============================================================
// CALCULOS DEL FORMULARIO PO
// ============================================================

function actualizarCalculosFormulario() {

    const valor =
        numero(
            document.getElementById(
                "valor_po"
            )?.value
        );


    const gpPct =
        numero(
            document.getElementById(
                "gp_porcentaje"
            )?.value
        );


    const gp =
        valor
        *
        gpPct
        /
        100;


    const costo =
        valor
        -
        gp;


    const cliente =
        obtenerClienteSeleccionado();


    const impuestoPct =
        numero(
            cliente
                ?.impuesto_porcentaje
        );


    const impuesto =
        valor
        *
        impuestoPct
        /
        100;


    const total =
        valor
        +
        impuesto;


    const moneda =
        cliente
            ?.moneda
        || "";


    const valores = {

        resumenValor:
            formatearDinero(
                valor,
                moneda
            ),

        resumenCosto:
            formatearDinero(
                costo,
                moneda
            ),

        resumenGP:
            formatearDinero(
                gp,
                moneda
            ),

        resumenImpuesto:
            formatearDinero(
                impuesto,
                moneda
            ),

        resumenTotal:
            formatearDinero(
                total,
                moneda
            )
    };


    Object.entries(
        valores
    ).forEach(
        ([id, valorTexto]) => {

            const elemento =
                document.getElementById(
                    id
                );

            if (elemento) {

                elemento.textContent =
                    valorTexto;
            }
        }
    );
}


// ============================================================
// NUEVA PO
// ============================================================

function nuevaPO() {

    formPO.reset();


    const id =
        document.getElementById(
            "po_id"
        );


    if (id) {

        id.value =
            "";
    }


    const fecha =
        document.getElementById(
            "fecha"
        );


    if (fecha) {

        fecha.value =
            hoyISO();
    }


    const titulo =
        document.getElementById(
            "modalTitulo"
        );


    if (titulo) {

        titulo.textContent =
            "Nueva Purchase Order";
    }


    actualizarInfoCliente();


    modal.classList.add(
        "show"
    );
}


// ============================================================
// EDITAR PO
// ============================================================

function editarPO(id) {

    const po =
        purchaseOrders.find(
            item =>
                item.id === id
        );


    if (!po) {

        return;
    }


    const asignar =
        (
            idElemento,
            valor
        ) => {

            const elemento =
                document.getElementById(
                    idElemento
                );


            if (elemento) {

                elemento.value =
                    valor ?? "";
            }
        };


    asignar(
        "po_id",
        po.id
    );


    asignar(
        "cliente_id",
        po.cliente_id
    );


    asignar(
        "numero_po_cliente",
        po.numero_po_cliente
    );


    asignar(
        "gpmid",
        po.gpmid
    );


    asignar(
        "asunto",
        po.asunto
    );


    asignar(
        "valor_po",
        po.valor_po
    );


    asignar(
        "fecha",
        po.fecha
    );


    asignar(
        "fabricante",
        po.fabricante
    );


    asignar(
        "pm",
        po.pm
    );


    asignar(
        "estatus",
        po.estatus
    );


    asignar(
        "gp_porcentaje",
        po.gp_porcentaje
    );


    const titulo =
        document.getElementById(
            "modalTitulo"
        );


    if (titulo) {

        titulo.textContent =
            "Editar Purchase Order";
    }


    actualizarInfoCliente();


    modal.classList.add(
        "show"
    );
}


// ============================================================
// CERRAR PO
// ============================================================

function cerrarModal() {

    modal.classList.remove(
        "show"
    );
}


// ============================================================
// GUARDAR PO
// ============================================================

formPO.addEventListener(
    "submit",
    async event => {

        event.preventDefault();


        const formData =
            new FormData(
                formPO
            );


        const id =
            document.getElementById(
                "po_id"
            )
            ?.value;


        let url =
            "/api/pos";


        let method =
            "POST";


        if (id) {

            url =
                `/api/pos/${id}`;

            method =
                "PUT";
        }


        try {

            const response =
                await fetch(
                    url,
                    {
                        method,
                        body:
                            formData
                    }
                );


            if (!response.ok) {

                const error =
                    await response.json()
                        .catch(
                            () => ({})
                        );


                throw new Error(
                    error.detail ||
                    "No fue posible guardar la PO"
                );
            }


            cerrarModal();


            await cargarPOs();


            notificar(
                id
                    ? "Purchase Order actualizada"
                    : "Purchase Order creada"
            );
        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
    }
);


// ============================================================
// ELIMINAR PO
// ============================================================

function eliminarPO(id) {

    poAEliminar =
        id;


    modalEliminar.classList.add(
        "show"
    );
}


function cerrarModalEliminar() {

    poAEliminar =
        null;


    modalEliminar.classList.remove(
        "show"
    );
}


async function confirmarEliminarPO() {

    if (!poAEliminar) {

        return;
    }


    try {

        const response =
            await fetch(
                `/api/pos/${poAEliminar}`,
                {
                    method:
                        "DELETE"
                }
            );


        if (!response.ok) {

            const error =
                await response.json()
                    .catch(
                        () => ({})
                    );


            throw new Error(
                error.detail ||
                "No fue posible eliminar la PO"
            );
        }


        cerrarModalEliminar();


        await cargarPOs();


        notificar(
            "Purchase Order eliminada"
        );
    }
    catch (error) {

        console.error(error);

        notificar(
            error.message,
            "error"
        );
    }
}


// ============================================================
// NUEVO CLIENTE
// ============================================================

function nuevoCliente() {

    formCliente.reset();


    const id =
        document.getElementById(
            "cliente_edit_id"
        );


    if (id) {

        id.value =
            "";
    }


    const titulo =
        document.getElementById(
            "modalClienteTitulo"
        );


    if (titulo) {

        titulo.textContent =
            "Nuevo cliente";
    }


    modalCliente.classList.add(
        "show"
    );
}


// ============================================================
// EDITAR CLIENTE
// ============================================================

function editarCliente(id) {

    const cliente =
        clientes.find(
            item =>
                item.id === id
        );


    if (!cliente) {

        return;
    }


    const asignar =
        (
            idElemento,
            valor
        ) => {

            const elemento =
                document.getElementById(
                    idElemento
                );


            if (elemento) {

                elemento.value =
                    valor ?? "";
            }
        };


    asignar(
        "cliente_edit_id",
        cliente.id
    );


    asignar(
        "cliente_nombre",
        cliente.nombre
    );


    asignar(
        "cliente_razon_social",
        cliente.razon_social
    );


    asignar(
        "cliente_identificacion_fiscal",
        cliente.identificacion_fiscal
    );


    asignar(
        "cliente_pais",
        cliente.pais
    );


    asignar(
        "cliente_impuesto_nombre",
        cliente.impuesto_nombre
    );


    asignar(
        "cliente_impuesto_porcentaje",
        cliente.impuesto_porcentaje
    );


    asignar(
        "cliente_moneda",
        cliente.moneda
    );


    const titulo =
        document.getElementById(
            "modalClienteTitulo"
        );


    if (titulo) {

        titulo.textContent =
            "Editar cliente";
    }


    modalCliente.classList.add(
        "show"
    );
}


// ============================================================
// CERRAR CLIENTE
// ============================================================

function cerrarModalCliente() {

    modalCliente.classList.remove(
        "show"
    );
}


// ============================================================
// GUARDAR CLIENTE
// ============================================================

formCliente.addEventListener(
    "submit",
    async event => {

        event.preventDefault();


        const id =
            document.getElementById(
                "cliente_edit_id"
            )
            ?.value;


        const payload = {

            nombre:
                document.getElementById(
                    "clienteNombre"
                ).value.trim(),

            razon_social:
                document.getElementById(
                    "clienteRazonSocial"
                ).value.trim(),

            identificacion_fiscal:
                document.getElementById(
                    "clienteIdentificacion"
                ).value.trim(),

            pais:
                document.getElementById(
                    "clientePais"
                ).value.trim(),

            moneda:
                document.getElementById(
                    "clienteMonedaForm"
                ).value,

            impuesto_nombre:
                document.getElementById(
                    "clienteImpuestoNombre"
                ).value.trim(),

            impuesto_porcentaje:
                numero(
                    document.getElementById(
                        "clienteImpuestoValor"
                    ).value
                )
        };


        let url =
            "/api/clients";


        let method =
            "POST";


        if (id) {

            url =
                `/api/clients/${id}`;

            method =
                "PUT";
        }


        try {

            const formData = new FormData();

            formData.append(
                "nombre",
                payload.nombre
            );

            formData.append(
                "razon_social",
                payload.razon_social
            );

            formData.append(
                "identificacion_fiscal",
                payload.identificacion_fiscal
            );

            formData.append(
                "pais",
                payload.pais
            );

            formData.append(
                "moneda",
                payload.moneda
            );

            formData.append(
                "impuesto_nombre",
                payload.impuesto_nombre
            );

            formData.append(
                "impuesto_porcentaje",
                String(payload.impuesto_porcentaje)
            );


            const response = await fetch(
                url,
                {
                    method: method,
                    body: formData
                }
            );


            if (!response.ok) {

                const error =
                    await response.json();

                console.error(
                    "ERROR FASTAPI:",
                    error
                );

                console.error(
                    "PAYLOAD ENVIADO:",
                    payload
                );

                throw new Error(
                    JSON.stringify(
                        error.detail || error
                    )
                );
            }


            cerrarModalCliente();


            await cargarClientes();


            notificar(
                id
                    ? "Cliente actualizado"
                    : "Cliente creado"
            );
        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
    }
);


// ============================================================
// EVENTOS COTIZADOR
// ============================================================

document.getElementById(
    "btnNuevaCotizacion"
).addEventListener(
    "click",
    nuevaCotizacion
);


document.getElementById(
    "cerrarModalCotizacion"
).addEventListener(
    "click",
    cerrarModalCotizacion
);


document.getElementById(
    "cancelarCotizacion"
).addEventListener(
    "click",
    cerrarModalCotizacion
);


document.getElementById(
    "btnAgregarLineaCot"
).addEventListener(
    "click",
    () => {

        crearFilaCotizacion();
    }
);


document.getElementById(
    "cotClienteId"
).addEventListener(
    "change",
    async event => {

        try {

            await cargarTaxesCotizacion(
                event.target.value
            );
        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
    }
);


document.getElementById(
    "buscarCotizacion"
).addEventListener(
    "input",
    renderCotizaciones
);


document.getElementById(
    "filtroCotCliente"
).addEventListener(
    "change",
    renderCotizaciones
);


document.getElementById(
    "filtroCotEstatus"
).addEventListener(
    "change",
    renderCotizaciones
);


document.getElementById(
    "cerrarModalImpuestosCotizador"
).addEventListener(
    "click",
    cerrarModalImpuestosCotizador
);


document.getElementById(
    "cancelarImpuestosCotizador"
).addEventListener(
    "click",
    cerrarModalImpuestosCotizador
);


// ============================================================
// EVENTOS PO
// ============================================================

document.getElementById(
    "btnNueva"
).addEventListener(
    "click",
    nuevaPO
);


document.getElementById(
    "cerrarModal"
).addEventListener(
    "click",
    cerrarModal
);


document.getElementById(
    "cancelar"
).addEventListener(
    "click",
    cerrarModal
);


document.getElementById(
    "confirmarEliminar"
).addEventListener(
    "click",
    confirmarEliminarPO
);


document.getElementById(
    "cerrarEliminar"
).addEventListener(
    "click",
    cerrarModalEliminar
);


document.getElementById(
    "cancelarEliminar"
).addEventListener(
    "click",
    cerrarModalEliminar
);


// ============================================================
// EVENTOS CLIENTE
// ============================================================

document.getElementById(
    "btnNuevoCliente"
).addEventListener(
    "click",
    nuevoCliente
);


document.getElementById(
    "cerrarModalCliente"
).addEventListener(
    "click",
    cerrarModalCliente
);


document.getElementById(
    "cancelarCliente"
).addEventListener(
    "click",
    cerrarModalCliente
);


document.getElementById(
    "buscarCliente"
).addEventListener(
    "input",
    renderClientes
);


// ============================================================
// EVENTOS FINANCIEROS PO
// ============================================================

document.getElementById(
    "cliente_id"
).addEventListener(
    "change",
    actualizarInfoCliente
);


document.getElementById(
    "valor_po"
).addEventListener(
    "input",
    actualizarCalculosFormulario
);


document.getElementById(
    "gp_porcentaje"
).addEventListener(
    "input",
    actualizarCalculosFormulario
);


// ============================================================
// FILTROS PO
// ============================================================

document.getElementById(
    "buscar"
).addEventListener(
    "input",
    renderPO
);


document.getElementById(
    "filtroCliente"
).addEventListener(
    "change",
    renderPO
);


document.getElementById(
    "filtroFabricante"
).addEventListener(
    "change",
    renderPO
);


document.getElementById(
    "filtroPM"
).addEventListener(
    "change",
    renderPO
);


document.getElementById(
    "filtroEstatus"
).addEventListener(
    "change",
    renderPO
);


document.getElementById(
    "filtroFechaDesde"
).addEventListener(
    "change",
    renderPO
);


document.getElementById(
    "filtroFechaHasta"
).addEventListener(
    "change",
    renderPO
);


// ============================================================
// LIMPIAR FILTROS
// ============================================================

document.getElementById(
    "btnLimpiarFiltros"
).addEventListener(
    "click",
    () => {

        document.getElementById(
            "buscar"
        ).value =
            "";

        document.getElementById(
            "filtroFechaDesde"
        ).value =
            "";

        document.getElementById(
            "filtroFechaHasta"
        ).value =
            "";

        document.getElementById(
            "filtroCliente"
        ).value =
            "";

        document.getElementById(
            "filtroFabricante"
        ).value =
            "";

        document.getElementById(
            "filtroPM"
        ).value =
            "";

        document.getElementById(
            "filtroEstatus"
        ).value =
            "";

        renderPO();
    }
);


// ============================================================
// EXPORTAR ESTADÍSTICAS
// ============================================================

document.getElementById(
    "btnExportar"
).addEventListener(
    "click",
    () => {

        const params =
            new URLSearchParams();


        const buscar =
            document.getElementById(
                "buscar"
            ).value.trim();


        const fechaDesde =
            document.getElementById(
                "filtroFechaDesde"
            ).value;


        const fechaHasta =
            document.getElementById(
                "filtroFechaHasta"
            ).value;


        const cliente =
            document.getElementById(
                "filtroCliente"
            ).value;


        const fabricante =
            document.getElementById(
                "filtroFabricante"
            ).value;


        const pm =
            document.getElementById(
                "filtroPM"
            ).value;


        const estatus =
            document.getElementById(
                "filtroEstatus"
            ).value;


        if (buscar) {

            params.set(
                "buscar",
                buscar
            );
        }


        if (fechaDesde) {

            params.set(
                "fecha_desde",
                fechaDesde
            );
        }


        if (fechaHasta) {

            params.set(
                "fecha_hasta",
                fechaHasta
            );
        }


        if (cliente) {

            params.set(
                "cliente",
                cliente
            );
        }


        if (fabricante) {

            params.set(
                "fabricante",
                fabricante
            );
        }


        if (pm) {

            params.set(
                "pm",
                pm
            );
        }


        if (estatus) {

            params.set(
                "estatus",
                estatus
            );
        }


        let url =
            "/api/export/statistics";


        const query =
            params.toString();


        if (query) {

            url +=
                "?" + query;
        }


        window.location.href =
            url;
    }
);


// ============================================================
// CLICK FUERA DE MODALES
// ============================================================

modal.addEventListener(
    "click",
    event => {

        if (
            event.target === modal
        ) {

            cerrarModal();
        }
    }
);


modalCliente.addEventListener(
    "click",
    event => {

        if (
            event.target === modalCliente
        ) {

            cerrarModalCliente();
        }
    }
);


modalEliminar.addEventListener(
    "click",
    event => {

        if (
            event.target === modalEliminar
        ) {

            cerrarModalEliminar();
        }
    }
);





modalImpuestosCotizador.addEventListener(
    "click",
    event => {

        if (
            event.target === modalImpuestosCotizador
        ) {

            cerrarModalImpuestosCotizador();
        }
    }
);


// ============================================================
// ESCAPE
// ============================================================

document.addEventListener(
    "keydown",
    event => {

        if (
            event.key === "Escape"
        ) {

            cerrarModal();

            cerrarModalCliente();

            cerrarModalEliminar();

            // NO cerrar cotización con Escape
            // cerrarModalCotizacion();

            cerrarModalImpuestosCotizador();
        }
    }
);


document.getElementById(
    "btnActualizarEstatusCotizacion"
).addEventListener(
    "click",
    async () => {

        const id =
            document.getElementById(
                "cotizacionOrigenId"
            ).value;

        const estatus =
            document.getElementById(
                "cotEstatus"
            ).value;

        if (!id) {
            return;
        }

        try {

            const response =
                await fetch(
                    `/api/quotations/${id}/status`,
                    {
                        method: "PUT",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({
                            estatus: estatus
                        })
                    }
                );


            if (!response.ok) {

                const error =
                    await response.json()
                        .catch(() => ({}));

                throw new Error(
                    error.detail ||
                    "No fue posible actualizar el estatus"
                );
            }


            cerrarModalCotizacion();

            await cargarCotizaciones();

            notificar(
                "Estatus actualizado"
            );

        }
        catch (error) {

            console.error(error);

            notificar(
                error.message,
                "error"
            );
        }
    }
);

// ============================================================
// INICIO
// ============================================================

cargarTodo();