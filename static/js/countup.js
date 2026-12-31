const counters = document.querySelectorAll(".stat-number");

counters.forEach(function (counter) {
    const target = parseInt(counter.textContent, 10);
    if (Number.isNaN(target)) {
        return;
    }
    const duration = 1000;
    const startTime = performance.now();

    function update(now) {
        const progress = Math.min((now - startTime) / duration, 1);
        counter.textContent = Math.round(target * progress);

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
});