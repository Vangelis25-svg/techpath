const glow = document.getElementById("cursor-glow");

document.addEventListener("mousemove", function (event) {
    glow.style.transform =
        "translate(" + event.clientX + "px, " + event.clientY + "px)";
});