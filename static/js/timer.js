const setup = document.getElementById("setup");
const running = document.getElementById("running");
const runningLabel = document.getElementById("running-label");
const startBtn = document.getElementById("start-btn");

startBtn.addEventListener("click", function () {
    const skillSelect = document.getElementById("skill");
    const topic = document.getElementById("topic").value.trim();

    if (topic === "") {
        alert("Please type what you will study first.");
        return;
    }

    const session = {
        skillId: skillSelect.value,
        skillName: skillSelect.options[skillSelect.selectedIndex].text,
        topic: topic,
        startTime: Date.now(),
        pausedAt: null,
        pausedMs: 0
    };

    localStorage.setItem("techpathSession", JSON.stringify(session));

    runningLabel.textContent = session.skillName + ": " + session.topic;
    setup.hidden = true;
    running.hidden = false;
    startClock(session);
});
const clock = document.getElementById("clock");

function formatTime(totalSeconds) {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return String(hours).padStart(2, "0") + ":" +
           String(minutes).padStart(2, "0") + ":" +
           String(seconds).padStart(2, "0");
}

function startClock() {
    function update() {
        const saved = localStorage.getItem("techpathSession");
        if (!saved) {
            return;
        }
        const session = JSON.parse(saved);
        const now = session.pausedAt || Date.now();
        const elapsed = Math.floor((now - session.startTime - (session.pausedMs || 0)) / 1000);
        clock.textContent = formatTime(elapsed);
        document.getElementById("break-note").hidden = elapsed < 1500 || Boolean(session.pausedAt);
    }
    update();
    setInterval(update, 1000);
}
const stopBtn = document.getElementById("stop-btn");

stopBtn.addEventListener("click", function () {
    const saved = localStorage.getItem("techpathSession");
    if (!saved) {
        return;
    }

    const session = JSON.parse(saved);
    const endMoment = session.pausedAt || Date.now();
    const activeMs = endMoment - session.startTime - (session.pausedMs || 0);
    const minutes = Math.max(1, Math.round(activeMs / 60000));

    document.getElementById("form-skill").value = session.skillId;
    document.getElementById("form-topic").value = session.topic;
    document.getElementById("form-minutes").value = minutes;
    document.getElementById("form-notes").value = document.getElementById("session-notes").value;

    localStorage.removeItem("techpathSession");
    document.getElementById("save-form").submit();
});
const savedSession = localStorage.getItem("techpathSession");

if (savedSession) {
        if (session.pausedAt) {
        document.getElementById("pause-btn").textContent = "Resume";
    }
    const session = JSON.parse(savedSession);
    runningLabel.textContent = session.skillName + ": " + session.topic;
    setup.hidden = true;
    running.hidden = false;
    startClock(session);
}
const params = new URLSearchParams(window.location.search);
const chosenSkill = params.get("skill");

if (chosenSkill) {
    document.getElementById("skill").value = chosenSkill;
}
const pauseBtn = document.getElementById("pause-btn");

pauseBtn.addEventListener("click", function () {
    const saved = localStorage.getItem("techpathSession");
    if (!saved) {
        return;
    }
    const session = JSON.parse(saved);

    if (session.pausedAt) {
        session.pausedMs = (session.pausedMs || 0) + (Date.now() - session.pausedAt);
        session.pausedAt = null;
        pauseBtn.textContent = "Pause";
    } else {
        session.pausedAt = Date.now();
        pauseBtn.textContent = "Resume";
    }

    localStorage.setItem("techpathSession", JSON.stringify(session));
});