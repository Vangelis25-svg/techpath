const clock = document.getElementById("clock");
const notes = document.getElementById("session-notes");

function formatTime(totalSeconds) {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return String(hours).padStart(2, "0") + ":" +
           String(minutes).padStart(2, "0") + ":" +
           String(seconds).padStart(2, "0");
}

if (clock) {
    // A timer is running: the server tells us how long it has been.
    const startElapsed = Number(clock.dataset.elapsed);
    const paused = clock.dataset.paused === "1";
    const loadedAt = Date.now();

    function update() {
        const sinceLoad = paused ? 0 : Math.floor((Date.now() - loadedAt) / 1000);
        const elapsed = startElapsed + sinceLoad;
        clock.textContent = formatTime(elapsed);
        document.getElementById("break-note").hidden = paused || elapsed < 1500;
    }
    update();
    setInterval(update, 1000);
    document.addEventListener("visibilitychange", function () {
        if (!document.hidden) {
            location.reload();
        }
    });  

    // Keep typed notes when Pause or Resume reloads the page.
    notes.value = localStorage.getItem("techpathNotes") || "";
    notes.addEventListener("input", function () {
        localStorage.setItem("techpathNotes", notes.value);
    });
} else {
    // No timer running: clear old notes.
    localStorage.removeItem("techpathNotes");
}