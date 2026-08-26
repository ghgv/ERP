import { Navbar } from "../components/Navbar.js";
import { ClienteCard } from "../components/ClientCard.js";

export function Clientes() {

    const page = document.createElement("div");

    page.appendChild(Navbar());

    const contenido = document.createElement("main");

    contenido.innerHTML = `
        <h1>Clientes</h1>
    `;

    const clientes = [
        {
            id: 1,
            nombre: "Bancolombia",
            email: "admin@bancolombia.com"
        },
        {
            id: 2,
            nombre: "Coltanques",
            email: "admin@coltanques.com"
        }
    ];

    clientes.forEach(cliente => {

        contenido.appendChild(
            ClienteCard(cliente)
        );

    });

    page.appendChild(contenido);

    return page;
}