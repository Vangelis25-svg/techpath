const toggle = document.getElementById("theme-toggle");
const root = document.documentElement;

if (localStorage.getItem("techpathTheme") === "light") {
    root.setAttribute("data-theme", "light");
}

if (toggle) toggle.addEventListener("click", function () {
    if (root.getAttribute("data-theme") === "light") {
        root.removeAttribute("data-theme");
        localStorage.setItem("techpathTheme", "dark");
    } else {
        root.setAttribute("data-theme", "light");
        localStorage.setItem("techpathTheme", "light");
    }
});