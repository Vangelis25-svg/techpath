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
        startTime: Date.now()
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

function startClock(session) {
    function update() {
        const elapsed = Math.floor((Date.now() - session.startTime) / 1000);
        clock.textContent = formatTime(elapsed);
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
    const minutes = Math.max(1, Math.round((Date.now() - session.startTime) / 60000));

    document.getElementById("form-skill").value = session.skillId;
    document.getElementById("form-topic").value = session.topic;
    document.getElementById("form-minutes").value = minutes;

    localStorage.removeItem("techpathSession");
    document.getElementById("save-form").submit();
});
const savedSession = localStorage.getItem("techpathSession");

if (savedSession) {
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