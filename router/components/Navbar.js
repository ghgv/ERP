export function Navbar() {

    const nav = document.createElement("nav");

    nav.innerHTML = `
        <a href="/" data-link>Inicio</a>
        <a href="/clientes" data-link>Clientes</a>
        <a href="/login" data-link>Login</a>
    `;

    return nav;
}