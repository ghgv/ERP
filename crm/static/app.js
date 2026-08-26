// ============================================================
// ESTADO GLOBAL
// ============================================================

let issues = [];
let clients = [];
let currentIssue = null;


// ============================================================
// INICIALIZACIÓN
// ============================================================

async function init() {

    try {

        await loadClients();
        await loadDashboard();
        await loadIssues();

    } catch (error) {

        console.error(error);

        alert(
            "Error cargando el CRM: " +
            error.message
        );
    }
}


// ============================================================
// API
// ============================================================

async function api(url, options = {}) {

    const response = await fetch(
        url,
        options
    );

    if (!response.ok) {

        let message = "Error en la solicitud";

        try {

            const data =
                await response.json();

            message =
                data.detail || message;

        } catch {
            // La respuesta no era JSON.
        }

        throw new Error(message);
    }

    return await response.json();
}


// ============================================================
// DASHBOARD
// ============================================================

async function loadDashboard() {

    const data =
        await api("/api/dashboard");

    document.getElementById(
        "count-open"
    ).textContent =
        data.abiertos ?? 0;

    document.getElementById(
        "count-high"
    ).textContent =
        data.alta ?? 0;

    document.getElementById(
        "count-closed"
    ).textContent =
        data.cerrados ?? 0;

    document.getElementById(
        "count-clients"
    ).textContent =
        data.clientes ?? 0;
}


// ============================================================
// CLIENTES
// ============================================================

async function loadClients() {

    clients =
        await api("/api/clients");

    renderClientSelectors();
    
    renderIssueCountries();

    renderIssueClients();
}


// ============================================================
// SELECTORES DE CLIENTES
// ============================================================

function renderClientSelectors() {

    const filter =
        document.getElementById(
            "filter-client"
        );

    const selectedFilter =
        filter.value;

    const selectedCountry =
        document.getElementById(
            "filter-country"
        ).value;


    // ========================================================
    // SELECT CLIENTE DEL FILTRO PRINCIPAL
    // ========================================================

    filter.innerHTML = `
        <option value="">
            Todos los clientes
        </option>
    `;


    const filteredClients =
        clients.filter(client => {

            if (!selectedCountry) {
                return true;
            }

            return (
                client.pais ===
                selectedCountry
            );
        });


    filteredClients.forEach(client => {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            client.id;


        // Si ya escogimos país,
        // no hace falta mostrarlo otra vez.

        if (selectedCountry) {

            option.textContent =
                client.nombre;

        } else {

            option.textContent =
                `${client.nombre} - ${client.pais}`;
        }


        filter.appendChild(option);
    });


    // Restaurar selección anterior
    // solamente si todavía existe.

    const exists =
        [...filter.options]
            .some(
                option =>
                    option.value ===
                    selectedFilter
            );


    if (exists) {

        filter.value =
            selectedFilter;
    }
}
// ============================================================
// PAÍSES DEL FORMULARIO NUEVO ISSUE
// ============================================================

function renderIssueCountries() {

    const countrySelect =
        document.getElementById(
            "issue-country"
        );


    countrySelect.innerHTML = `
        <option value="">
            Seleccione país...
        </option>
    `;


    // Obtener países únicos de los clientes
    // existentes en la base de datos.

    const countries = [
        ...new Set(
            clients
                .map(
                    client =>
                        client.pais
                )
                .filter(Boolean)
        )
    ];


    // Orden alfabético

    countries.sort(
        (a, b) =>
            a.localeCompare(
                b,
                "es"
            )
    );


    countries.forEach(country => {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            country;

        option.textContent =
            country;

        countrySelect.appendChild(
            option
        );
    });
}


// ============================================================
// CLIENTES DEL PAÍS SELECCIONADO
// ============================================================

function renderIssueClients() {

    const country =
        document.getElementById(
            "issue-country"
        ).value;


    const clientSelect =
        document.getElementById(
            "issue-client"
        );


    clientSelect.innerHTML = "";


    // Sin país seleccionado

    if (!country) {

        clientSelect.disabled = true;

        clientSelect.innerHTML = `
            <option value="">
                Primero seleccione un país...
            </option>
        `;

        return;
    }


    // Clientes pertenecientes
    // al país seleccionado.

    const countryClients =
        clients
            .filter(
                client =>
                    client.pais ===
                    country
            )
            .sort(
                (a, b) =>
                    a.nombre.localeCompare(
                        b.nombre,
                        "es"
                    )
            );


    clientSelect.disabled = false;


    clientSelect.innerHTML = `
        <option value="">
            Seleccione cliente...
        </option>
    `;


    countryClients.forEach(client => {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            client.id;

        // Aquí SOLO mostramos cliente.
        // Ya sabemos el país.

        option.textContent =
            client.nombre;

        clientSelect.appendChild(
            option
        );
    });
}


// ============================================================
// CREAR CLIENTE
// ============================================================

function showClientForm() {

    document.getElementById(
        "client-name"
    ).value = "";

    document.getElementById(
        "client-country"
    ).value = "";

    document
        .getElementById(
            "client-modal"
        )
        .classList
        .remove("hidden");


    setTimeout(() => {

        document.getElementById(
            "client-name"
        ).focus();

    }, 100);
}


function hideClientForm() {

    document
        .getElementById(
            "client-modal"
        )
        .classList
        .add("hidden");
}


async function createClient() {

    const nombre =
        document
            .getElementById(
                "client-name"
            )
            .value
            .trim();

    const pais =
        document
            .getElementById(
                "client-country"
            )
            .value
            .trim();


    if (!nombre) {

        alert(
            "Ingrese el nombre del cliente."
        );

        return;
    }


    if (!pais) {

        alert(
            "Seleccione el país."
        );

        return;
    }


    try {

        await api(
            "/api/clients",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify({
                        nombre,
                        pais
                    })
            }
        );


        hideClientForm();

        await loadClients();
        await loadDashboard();


    } catch (error) {

        alert(
            "No fue posible crear el cliente: " +
            error.message
        );
    }
}


// ============================================================
// CARGAR ISSUES
// ============================================================

async function loadIssues() {

    issues =
        await api("/api/issues");

    renderIssues();
}


// ============================================================
// RENDERIZAR TABLA
// ============================================================

function renderIssues() {

    const tbody =
        document.getElementById(
            "issues-table"
        );

    tbody.innerHTML = "";


    // --------------------------------------------------------
    // FILTROS
    // --------------------------------------------------------

    const countryFilter =
        document.getElementById(
            "filter-country"
        ).value;

    const clientFilter =
        document.getElementById(
            "filter-client"
        ).value;

    const statusFilter =
        document.getElementById(
            "filter-status"
        ).value;

    const criticalFilter =
        document.getElementById(
            "filter-critical"
        ).value;

    const search =
        document.getElementById(
            "search"
        )
        .value
        .trim()
        .toLowerCase();


    // --------------------------------------------------------
    // FILTRAR
    // --------------------------------------------------------

    const filtered =
        issues.filter(issue => {


            // PAÍS

            if (
                countryFilter &&
                issue.pais !==
                    countryFilter
            ) {

                return false;
            }


            // CLIENTE

            if (
                clientFilter &&
                String(
                    issue.client_id
                ) !== clientFilter
            ) {

                return false;
            }


            // ESTADO

            if (
                statusFilter &&
                issue.estatus !==
                    statusFilter
            ) {

                return false;
            }


            // CRITICIDAD

            if (
                criticalFilter &&
                issue.criticidad !==
                    criticalFilter
            ) {

                return false;
            }


            // BUSCADOR

            if (search) {

                const text = [

                    issue.cliente,
                    issue.pais,
                    issue.titulo,
                    issue.estatus,
                    issue.criticidad,
                    issue.pre_sales,
                    issue.project_manager,
                    issue.marca,
                    issue.am_fabricante,
                    issue.peer_cliente

                ]
                    .filter(Boolean)
                    .join(" ")
                    .toLowerCase();


                if (
                    !text.includes(search)
                ) {

                    return false;
                }
            }


            return true;
        });


    // --------------------------------------------------------
    // SIN RESULTADOS
    // --------------------------------------------------------

    if (
        filtered.length === 0
    ) {

        const tr =
            document.createElement(
                "tr"
            );

        tr.innerHTML = `
            <td
                colspan="9"
                style="
                    text-align:center;
                    padding:45px;
                    color:#718096;
                "
            >
                No hay issues para mostrar.
            </td>
        `;

        tbody.appendChild(tr);

        return;
    }


    // --------------------------------------------------------
    // CREAR FILAS
    // --------------------------------------------------------

    filtered.forEach(issue => {

        const tr =
            document.createElement(
                "tr"
            );


        tr.addEventListener(
            "click",
            () => {
                openIssue(
                    issue.id
                );
            }
        );


        tr.innerHTML = `

            <td>
                ${escapeHtml(
                    issue.pais || "-"
                )}
            </td>

            <td>
                <strong>
                    ${escapeHtml(
                        issue.cliente
                    )}
                </strong>
            </td>

            <td>
                ${escapeHtml(
                    issue.titulo
                )}
            </td>

            <td>
                <span class="status">
                    ${escapeHtml(
                        issue.estatus
                    )}
                </span>
            </td>

            <td>
                <span class="
                    critical
                    ${criticalClass(
                        issue.criticidad
                    )}
                ">
                    ${escapeHtml(
                        issue.criticidad
                    )}
                </span>
            </td>

            <td>
                ${formatDate(
                    issue.fecha_actualizacion
                )}
            </td>

            <td>
                ${escapeHtml(
                    issue.pre_sales || "-"
                )}
            </td>

            <td>
                ${escapeHtml(
                    issue.project_manager || "-"
                )}
            </td>

            <td>
                ${escapeHtml(
                    issue.marca || "-"
                )}
            </td>
        `;


        tbody.appendChild(tr);
    });
}


// ============================================================
// CAMBIO DE PAÍS
// ============================================================

function countryChanged() {

    /*
     * Al seleccionar Colombia,
     * el selector de clientes
     * solo muestra clientes
     * colombianos.
     */

    document.getElementById(
        "filter-client"
    ).value = "";

    renderClientSelectors();

    renderIssues();
}


// ============================================================
// NUEVO ISSUE
// ============================================================

function showIssueForm() {

    if (
        clients.length === 0
    ) {

        alert(
            "Primero debe crear un cliente."
        );

        return;
    }


    // Limpiar formulario

    document.getElementById(
        "issue-country"
    ).value = "";

renderIssueClients();

    document.getElementById(
        "issue-client"
    ).value = "";

    document.getElementById(
        "issue-title"
    ).value = "";

    document.getElementById(
        "issue-status"
    ).value = "Abierto";

    document.getElementById(
        "issue-critical"
    ).value = "Media";

    document.getElementById(
        "issue-presales"
    ).value = "";

    document.getElementById(
        "issue-pm"
    ).value = "";

    document.getElementById(
        "issue-brand"
    ).value = "";

    document.getElementById(
        "issue-am"
    ).value = "";

    document.getElementById(
        "issue-peer"
    ).value = "";


    document
        .getElementById(
            "issue-modal"
        )
        .classList
        .remove("hidden");
}


function hideIssueForm() {

    document
        .getElementById(
            "issue-modal"
        )
        .classList
        .add("hidden");
}


// ============================================================
// CREAR ISSUE
// ============================================================

async function createIssue() {

    const clientId =
        document.getElementById(
            "issue-client"
        ).value;

    const titulo =
        document.getElementById(
            "issue-title"
        ).value.trim();


    if (!clientId) {

        alert(
            "Seleccione un cliente."
        );

        return;
    }


    if (!titulo) {

        alert(
            "Ingrese el nombre del Issue."
        );

        return;
    }


    const data = {

        client_id:
            Number(clientId),

        titulo,

        estatus:
            document.getElementById(
                "issue-status"
            ).value,

        criticidad:
            document.getElementById(
                "issue-critical"
            ).value,

        pre_sales:
            emptyToNull(
                document.getElementById(
                    "issue-presales"
                ).value
            ),

        project_manager:
            emptyToNull(
                document.getElementById(
                    "issue-pm"
                ).value
            ),

        marca:
            emptyToNull(
                document.getElementById(
                    "issue-brand"
                ).value
            ),

        am_fabricante:
            emptyToNull(
                document.getElementById(
                    "issue-am"
                ).value
            ),

        peer_cliente:
            emptyToNull(
                document.getElementById(
                    "issue-peer"
                ).value
            )
    };


    try {

        await api(
            "/api/issues",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(data)
            }
        );


        hideIssueForm();

        await loadIssues();
        await loadDashboard();


    } catch (error) {

        alert(
            "No fue posible crear el Issue: " +
            error.message
        );
    }
}


// ============================================================
// ABRIR ISSUE
// ============================================================

async function openIssue(id) {

    try {

        currentIssue =
            await api(
                `/api/issues/${id}`
            );


        document
            .querySelector(
                ".table-container"
            )
            .classList
            .add("hidden");


        document
            .querySelector(
                ".filters"
            )
            .classList
            .add("hidden");


        document
            .getElementById(
                "dashboard"
            )
            .classList
            .add("hidden");


        document
            .getElementById(
                "detail"
            )
            .classList
            .remove("hidden");


        renderIssueDetail();


        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });


    } catch (error) {

        alert(
            "No fue posible abrir el Issue: " +
            error.message
        );
    }
}


// ============================================================
// RENDERIZAR DETALLE
// ============================================================

function renderIssueDetail() {

    if (!currentIssue) return;

    const issue = currentIssue;

    const info = document.getElementById("issue-info");

    info.innerHTML = `

        <h1>

            ${escapeHtml(issue.cliente)}

            /

            ${escapeHtml(issue.titulo)}

        </h1>

        <div class="issue-edit-grid">

            <div class="field">

                <label>País</label>

                <select id="edit-country"></select>

            </div>

            <div class="field">

                <label>Cliente</label>

                <select id="edit-client"></select>

            </div>

            <div class="field">

                <label>Estado</label>

                <select id="edit-status">

                    <option value="Abierto">
                        Abierto
                    </option>

                    <option value="Cerrado">
                        Cerrado
                    </option>

                </select>

            </div>

            <div class="field">

                <label>Criticidad</label>

                <select id="edit-critical">

                    <option value="Alta">
                        Alta
                    </option>

                    <option value="Media">
                        Media
                    </option>

                    <option value="Baja">
                        Baja
                    </option>

                </select>

            </div>

            <div class="field">

                <label>Marca</label>

                <input id="edit-brand">

            </div>

            <div class="field">

                <label>Pre-sales</label>

                <input id="edit-presales">

            </div>

            <div class="field">

                <label>Project Manager</label>

                <input id="edit-pm">

            </div>

            <div class="field">

                <label>AM Fabricante</label>

                <input id="edit-am">

            </div>

            <div class="field">

                <label>Peer Cliente</label>

                <input id="edit-peer">

            </div>

        </div>

        <div style="margin-top:25px">

            <button
                class="primary"
                onclick="saveIssue()">

                💾 Guardar cambios

            </button>

        </div>

    `;

    //
    // Cargar países
    //

    renderEditCountries();

    document.getElementById(
        "edit-country"
    ).value = issue.pais;

    renderEditClients();

    document.getElementById(
        "edit-client"
    ).value = issue.client_id;

    document.getElementById(
        "edit-status"
    ).value = issue.estatus;

    document.getElementById(
        "edit-critical"
    ).value = issue.criticidad;

    document.getElementById(
        "edit-brand"
    ).value = issue.marca || "";

    document.getElementById(
        "edit-presales"
    ).value = issue.pre_sales || "";

    document.getElementById(
        "edit-pm"
    ).value = issue.project_manager || "";

    document.getElementById(
        "edit-am"
    ).value = issue.am_fabricante || "";

    document.getElementById(
        "edit-peer"
    ).value = issue.peer_cliente || "";

    document
        .getElementById(
            "edit-country"
        )
        .addEventListener(
            "change",
            renderEditClients
        );

    renderTimeline();

}


function renderTimeline(){

    const timeline =
        document.getElementById(
            "timeline"
        );

    timeline.innerHTML = "";

    (currentIssue.updates || []).forEach(update=>{

        const div =
            document.createElement("div");

        div.className =
            "timeline-item";

        div.innerHTML = `

            <div class="timeline-date">

                ${formatDateTime(update.fecha)}

            </div>

            <div class="timeline-comment">

                ${formatMultiline(update.comentario)}

            </div>

            <div class="timeline-author">

                ${escapeHtml(update.autor||"")}

            </div>

        `;

        timeline.appendChild(div);

    });

}

function renderEditCountries(){

    const select =
        document.getElementById(
            "edit-country"
        );

    select.innerHTML = "";

    const countries = [

        ...new Set(

            clients.map(
                c=>c.pais
            )

        )

    ].sort();

    countries.forEach(country=>{

        const option =
            document.createElement("option");

        option.value = country;

        option.textContent = country;

        select.appendChild(option);

    });

}

function renderEditClients(){

    const country =
        document
            .getElementById(
                "edit-country"
            )
            .value;

    const select =
        document
            .getElementById(
                "edit-client"
            );

    select.innerHTML = "";

    clients

        .filter(
            c=>c.pais===country
        )

        .sort(
            (a,b)=>

                a.nombre.localeCompare(
                    b.nombre,
                    "es"
                )

        )

        .forEach(client=>{

            const option =
                document.createElement(
                    "option"
                );

            option.value =
                client.id;

            option.textContent =
                client.nombre;

            select.appendChild(option);

        });

}


function exportIssues(){

    window.location.href =
        "/api/export/issues";

}


// ============================================================
// CERRAR DETALLE
// ============================================================

function closeDetail() {

    currentIssue = null;


    document
        .getElementById(
            "detail"
        )
        .classList
        .add("hidden");


    document
        .querySelector(
            ".table-container"
        )
        .classList
        .remove("hidden");


    document
        .querySelector(
            ".filters"
        )
        .classList
        .remove("hidden");


    document
        .getElementById(
            "dashboard"
        )
        .classList
        .remove("hidden");


    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


// ============================================================
// AGREGAR ACTUALIZACIÓN
// ============================================================

async function addUpdate() {

    if (!currentIssue) {
        return;
    }


    const comentario =
        document
            .getElementById(
                "new-update"
            )
            .value
            .trim();


    const autor =
        document
            .getElementById(
                "update-author"
            )
            .value
            .trim();


    if (!comentario) {

        alert(
            "Escriba una actualización."
        );

        return;
    }


    try {

        await api(
            `/api/issues/${currentIssue.id}/updates`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify({
                        comentario,
                        autor:
                            autor || null
                    })
            }
        );


        // Limpiar formulario

        document.getElementById(
            "new-update"
        ).value = "";


        // Recargar detalle

        currentIssue =
            await api(
                `/api/issues/${currentIssue.id}`
            );


        renderIssueDetail();

        await loadIssues();
        await loadDashboard();


    } catch (error) {

        alert(
            "No fue posible agregar la actualización: " +
            error.message
        );
    }
}


// ============================================================
// UTILIDADES
// ============================================================

function escapeHtml(value) {

    if (
        value === null ||
        value === undefined
    ) {

        return "";
    }


    return String(value)

        .replaceAll(
            "&",
            "&amp;"
        )

        .replaceAll(
            "<",
            "&lt;"
        )

        .replaceAll(
            ">",
            "&gt;"
        )

        .replaceAll(
            '"',
            "&quot;"
        )

        .replaceAll(
            "'",
            "&#039;"
        );
}


// ============================================================
// TEXTO MULTILÍNEA
// ============================================================

function formatMultiline(value) {

    return escapeHtml(
        value || ""
    ).replace(
        /\r?\n/g,
        "<br>"
    );
}


// ============================================================
// NULL SI ESTÁ VACÍO
// ============================================================

function emptyToNull(value) {

    const text =
        value.trim();

    return text || null;
}


// ============================================================
// CLASE DE CRITICIDAD
// ============================================================

function criticalClass(value) {

    if (!value) {
        return "";
    }

    return value
        .toLowerCase()
        .normalize("NFD")
        .replace(
            /[\u0300-\u036f]/g,
            ""
        );
}


// ============================================================
// FECHA
// ============================================================

function formatDate(value) {

    if (!value) {
        return "-";
    }


    /*
     * Si SQLite contiene:
     *
     * 2026-08-04
     *
     * no usamos directamente:
     *
     * new Date("2026-08-04")
     *
     * porque el navegador puede
     * interpretarlo como UTC y mostrar
     * el día anterior dependiendo de
     * la zona horaria.
     */

    const dateOnly =
        /^(\d{4})-(\d{2})-(\d{2})$/
            .exec(value);


    if (dateOnly) {

        const year =
            Number(dateOnly[1]);

        const month =
            Number(dateOnly[2]);

        const day =
            Number(dateOnly[3]);


        const date =
            new Date(
                year,
                month - 1,
                day
            );


        return date.toLocaleDateString(
            "es-CO",
            {
                day: "2-digit",
                month: "short",
                year: "numeric"
            }
        );
    }


    const date =
        new Date(value);


    if (
        Number.isNaN(
            date.getTime()
        )
    ) {

        return value;
    }


    return date.toLocaleDateString(
        "es-CO",
        {
            day: "2-digit",
            month: "short",
            year: "numeric"
        }
    );
}


// ============================================================
// FECHA + HORA
// ============================================================

function formatDateTime(value) {

    if (!value) {
        return "-";
    }


    // Fecha solamente

    if (
        /^\d{4}-\d{2}-\d{2}$/
            .test(value)
    ) {

        return formatDate(value);
    }


    const date =
        new Date(value);


    if (
        Number.isNaN(
            date.getTime()
        )
    ) {

        return value;
    }


    return date.toLocaleString(
        "es-CO",
        {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        }
    );
}


// ============================================================
// EVENTOS DE FILTROS
// ============================================================

document
    .getElementById(
        "filter-country"
    )
    .addEventListener(
        "change",
        countryChanged
    );


document
    .getElementById(
        "filter-client"
    )
    .addEventListener(
        "change",
        renderIssues
    );


document
    .getElementById(
        "filter-status"
    )
    .addEventListener(
        "change",
        renderIssues
    );


document
    .getElementById(
        "filter-critical"
    )
    .addEventListener(
        "change",
        renderIssues
    );


document
    .getElementById(
        "search"
    )
    .addEventListener(
        "input",
        renderIssues
    );

document
    .getElementById(
        "issue-country"
    )
    .addEventListener(
        "change",
        renderIssueClients
    );


// ============================================================
// CERRAR MODALES HACIENDO CLICK FUERA
// ============================================================

document
    .getElementById(
        "client-modal"
    )
    .addEventListener(
        "click",
        event => {

            if (
                event.target.id ===
                "client-modal"
            ) {

                hideClientForm();
            }
        }
    );


document
    .getElementById(
        "issue-modal"
    )
    .addEventListener(
        "click",
        event => {

            if (
                event.target.id ===
                "issue-modal"
            ) {

                hideIssueForm();
            }
        }
    );


// ============================================================
// ESC CIERRA MODALES
// ============================================================

document.addEventListener(
    "keydown",
    event => {

        if (
            event.key === "Escape"
        ) {

            hideClientForm();
            hideIssueForm();
        }
    }
);


// ============================================================
// ARRANCAR
// ============================================================

init();

async function saveIssue() {

    if (!currentIssue) return;

    const body = {

        client_id: Number(
            document.getElementById(
                "edit-client"
            ).value
        ),

        estatus:
            document.getElementById(
                "edit-status"
            ).value,

        criticidad:
            document.getElementById(
                "edit-critical"
            ).value,

        marca:
            emptyToNull(
                document.getElementById(
                    "edit-brand"
                ).value
            ),

        pre_sales:
            emptyToNull(
                document.getElementById(
                    "edit-presales"
                ).value
            ),

        project_manager:
            emptyToNull(
                document.getElementById(
                    "edit-pm"
                ).value
            ),

        am_fabricante:
            emptyToNull(
                document.getElementById(
                    "edit-am"
                ).value
            ),

        peer_cliente:
            emptyToNull(
                document.getElementById(
                    "edit-peer"
                ).value
            )

    };

    try{

        await api(

            `/api/issues/${currentIssue.id}`,

            {

                method:"PUT",

                headers:{
                    "Content-Type":
                        "application/json"
                },

                body:JSON.stringify(body)

            }

        );

        //
        // Recargar el issue
        //

        currentIssue =
            await api(
                `/api/issues/${currentIssue.id}`
            );

        renderIssueDetail();

        await loadIssues();

        await loadDashboard();

        alert(
            "Issue actualizado."
        );

    }

    catch(error){

        alert(error.message);

    }

}