const tiltCards = document.querySelectorAll(".card, .skill-btn, .stat");

tiltCards.forEach(function (card) {
    card.addEventListener("mousemove", function (event) {
        const box = card.getBoundingClientRect();
        const x = event.clientX - box.left;
        const y = event.clientY - box.top;

        const rotateY = ((x / box.width) - 0.5) * 12;
        const rotateX = ((y / box.height) - 0.5) * -12;

        card.style.transform =
            "perspective(800px) rotateX(" + rotateX + "deg) rotateY(" + rotateY + "deg)";
    });

    card.addEventListener("mouseleave", function () {
        card.style.transform = "";
    });
});