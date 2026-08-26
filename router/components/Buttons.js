export function Button(texto, onClick) {

    const button = document.createElement("button");

    button.textContent = texto;

    button.addEventListener("click", onClick);

    return button;
}