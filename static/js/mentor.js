(function () {
    const task = document.getElementById("task");
    const topic = document.getElementById("topic");
    const extra = document.getElementById("extra");
    const prompt = document.getElementById("prompt");
    const context = document.getElementById("context").value;
    const copy = document.getElementById("copy");

    function build() {
        let text = task.value + (topic.value || "(choose from my record)") + "\n";
        if (extra.value) {
            text += "\n" + extra.value + "\n";
        }
        prompt.value = text + "\n" + context;
    }

    [task, topic, extra].forEach(el => el.addEventListener("input", build));
    build();

    copy.addEventListener("click", function () {
        prompt.select();
        navigator.clipboard.writeText(prompt.value).then(
            () => { copy.textContent = "Copied"; },
            () => { copy.textContent = "Press Ctrl+C to copy"; }
        );
    });
})();
