import { Navbar } from "../components/Navbar.js";

export function Home() {

    const page = document.createElement("div");

    page.appendChild(Navbar());

    const contenido = document.createElement("main");

    contenido.innerHTML = `
        <h1>Buttons</h1>
        <p>Sistema de administración</p>
    `;

    page.appendChild(contenido);

    return page;
}