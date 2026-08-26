import { Button } from "../components/Buttons.js";

export function Login() {

    const page = document.createElement("div");

    page.innerHTML = `
        <h1>Login</h1>

        <input
            id="email"
            type="email"
            placeholder="Email"
        >

        <input
            id="password"
            type="password"
            placeholder="Password"
        >
    `;

    const boton = Button("Ingresar", () => {

        const email =
            page.querySelector("#email").value;

        const password =
            page.querySelector("#password").value;

        console.log(email, password);
    });

    page.appendChild(boton);

    return page;
}