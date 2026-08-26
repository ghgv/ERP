import { router, navigate } from "./router.js";


document.addEventListener("click", event => {

    const link = event.target.closest("[data-link]");

    if (!link) {
        return;
    }

    event.preventDefault();

    navigate(link.getAttribute("href"));
});


window.addEventListener("popstate", router);


router();