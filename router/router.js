import { Home } from "./pages/Home.js";
import { Clientes } from "./pages/Clientes.js";
import { Login } from "./pages/Login.js";

const routes = {
    "/": Home,
    "/clientes": Clientes,
    "/login": Login
};


export function router() {

    const path = window.location.pathname;

    const Page = routes[path];

    const app = document.getElementById("app");

    app.innerHTML = "";

    if (!Page) {
        app.innerHTML = "<h1>404</h1>";
        return;
    }

    app.appendChild(Page());
}


export function navigate(path) {

    history.pushState({}, "", path);

    router();
}