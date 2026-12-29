(() => {
  const root = document.getElementById('mentor-app');
  if (!root) return;
  const csrf = root.dataset.csrf;
  const skill = document.getElementById('mentor-skill');
  const topic = document.getElementById('mentor-topic');
  const start = document.getElementById('mentor-start');
  const lessonBox = document.getElementById('mentor-lesson');
  const status = document.getElementById('mentor-status');
  const answer = document.getElementById('mentor-answer');
  const submit = document.getElementById('mentor-submit');
  const feedback = document.getElementById('mentor-feedback');
  const newLesson = document.getElementById('mentor-new');

  async function post(url, body = {}) {
    const response = await fetch(url, {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf},
      body: JSON.stringify(body)
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    return data;
  }

  start?.addEventListener('click', async () => {
    const chosenTopic = topic.value.trim();
    if (!chosenTopic) { status.textContent = 'Enter a topic you want to learn.'; topic.focus(); return; }
    start.disabled = true;
    status.textContent = 'Preparing your lesson. This can take a little while...';
    feedback.textContent = '';
    try {
      const data = await post('/api/mentor/start', {skill: skill.value, topic: chosenTopic});
      document.getElementById('lesson-concept').textContent = data.lesson.concept;
      document.getElementById('lesson-explanation').textContent = data.lesson.explanation;
      document.getElementById('lesson-example').textContent = data.lesson.example;
      document.getElementById('lesson-question').textContent = data.lesson.question;
      answer.value = '';
      submit.disabled = false;
      newLesson.hidden = true;
      lessonBox.hidden = false;
      status.textContent = 'Lesson ready. Take your time and answer the question.';
    } catch (error) { status.textContent = error.message; }
    finally { start.disabled = false; }
  });

  submit?.addEventListener('click', async () => {
    if (!answer.value.trim()) { status.textContent = 'Write an answer first.'; answer.focus(); return; }
    submit.disabled = true;
    status.textContent = 'Checking your answer...';
    try {
      const data = await post('/api/mentor/answer', {answer: answer.value.trim()});
      const result = data.evaluation;
      feedback.replaceChildren();
      const heading = document.createElement('h4');
      heading.textContent = result.result.replaceAll('_', ' ');
      const detail = document.createElement('p'); detail.textContent = result.feedback;
      feedback.append(heading, detail);
      if (result.evidence) { const evidence = document.createElement('p'); evidence.textContent = 'What I found in your answer: ' + result.evidence; feedback.append(evidence); }
      if (result.accepted) {
        status.textContent = 'Lesson completed and saved to your learning history.';
        newLesson.hidden = false;
        submit.hidden = true;
        answer.disabled = true;
      } else {
        const hint = document.createElement('p'); hint.textContent = result.hint ? 'Hint: ' + result.hint : 'Review the explanation and try again.';
        feedback.append(hint);
        status.textContent = 'Not accepted yet. You can improve your answer and try again.';
      }
    } catch (error) { status.textContent = error.message; }
    finally { submit.disabled = false; }
  });

  newLesson?.addEventListener('click', async () => {
    try { await post('/api/mentor/reset'); } catch (_) { /* next start replaces the active lesson */ }
    lessonBox.hidden = true;
    submit.hidden = false;
    answer.disabled = false;
    feedback.textContent = '';
    status.textContent = 'Choose your next topic when you are ready.';
    topic.focus();
  });
})();
