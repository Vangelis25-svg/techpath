(function () {
    const clock = document.getElementById("mini-clock");
    if (!clock) {
        return;
    }

    const startElapsed = Number(clock.dataset.elapsed);
    const paused = clock.dataset.paused === "1";
    const loadedAt = Date.now();

    function update() {
        const sinceLoad = paused ? 0 : Math.floor((Date.now() - loadedAt) / 1000);
        const total = startElapsed + sinceLoad;
        const parts = [Math.floor(total / 3600), Math.floor(total / 60) % 60, total % 60];
        clock.textContent = parts.map(n => String(n).padStart(2, "0")).join(":");
    }
    update();
    setInterval(update, 1000);

    // Include notes typed on the timer page when stopping from here.
    document.getElementById("mini-stop").addEventListener("submit", function () {
        document.getElementById("mini-notes").value = localStorage.getItem("techpathNotes") || "";
    });
})();