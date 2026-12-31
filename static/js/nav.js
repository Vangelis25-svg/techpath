// Phone layout: the "More" button opens and closes the full menu.
const moreButton = document.getElementById("more-toggle");

if (moreButton) {
    moreButton.addEventListener("click", function () {
        const open = document.getElementById("sidebar").classList.toggle("open");
        moreButton.setAttribute("aria-expanded", open);
    });
}
