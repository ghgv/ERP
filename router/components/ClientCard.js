import { Button } from "./Buttons.js";

export function ClienteCard(cliente) {

    const card = document.createElement("div");

    card.className = "cliente-card";

    card.innerHTML = `
        <h2>${cliente.nombre}</h2>
        <p>${cliente.email}</p>
    `;

    const boton = Button("Ver cliente", () => {
        console.log("Cliente:", cliente.id);
    });

    card.appendChild(boton);

    return card;
}