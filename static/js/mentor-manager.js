(() => {
  const root = document.getElementById('study-manager');
  if (!root) return;
  const csrf = root.dataset.csrf;
  const byId = id => document.getElementById(id);
  const status = byId('manager-status');
  const results = byId('manager-results');

  async function send(payload) {
    const response = await fetch('/api/mentor/manage', {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf},
      body: JSON.stringify(payload)
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.ok) throw new Error(data.error || 'The request could not be completed.');
    return data;
  }

  byId('manager-log')?.addEventListener('click', async () => {
    const payload = {
      action: 'log_session', skill: byId('manager-skill').value,
      topic: byId('manager-topic').value.trim(), minutes: byId('manager-minutes').value,
      notes: byId('manager-notes').value.trim()
    };
    status.textContent = 'Saving study session...';
    try {
      const data = await send(payload);
      status.textContent = data.message;
      byId('manager-topic').value = ''; byId('manager-notes').value = '';
    } catch (error) { status.textContent = error.message; }
  });

  byId('manager-overview')?.addEventListener('click', async () => {
    status.textContent = 'Loading your recorded progress...'; results.replaceChildren();
    try {
      const data = await send({action: 'overview'});
      const heading = document.createElement('h3'); heading.textContent = 'Your recorded progress';
      const totals = document.createElement('p');
      totals.textContent = `${data.overview.sessions} study sessions recorded · ${data.overview.minutes} total minutes`;
      const nextTitle = document.createElement('h4'); nextTitle.textContent = 'Next best step';
      const next = document.createElement('p');
      next.textContent = `${data.overview.next_step.title}: ${data.overview.next_step.reason} ${data.overview.next_step.action}`;
      const insightTitle = document.createElement('h4'); insightTitle.textContent = 'Learning insights';
      const insightList = document.createElement('ul');
      (data.overview.insights || []).forEach(message => {
        const li = document.createElement('li'); li.textContent = message; insightList.append(li);
      });
      if (!insightList.children.length) {
        const li = document.createElement('li'); li.textContent = 'Your recorded activity is balanced enough that no additional pattern needs attention right now.'; insightList.append(li);
      }
      const counts = document.createElement('p');
      const c = data.overview.counts;
      counts.textContent = `Pending lessons: ${c.pending_lessons} · Open challenges: ${c.pending_challenges} · Unsubmitted assignments: ${c.pending_assignments} · Overdue assignments: ${c.overdue_assignments} · Open goals: ${c.open_goals}`;
      const list = document.createElement('ul');
      data.overview.by_skill.forEach(item => {
        const li = document.createElement('li'); li.textContent = `${item.skill}: ${item.sessions} sessions, ${item.minutes} minutes`; list.append(li);
      });
      const recentTitle = document.createElement('h4'); recentTitle.textContent = 'Recent sessions';
      const recent = document.createElement('ul');
      data.overview.recent.forEach(item => {
        const li = document.createElement('li'); li.textContent = `${item.session_date}: ${item.skill} · ${item.topic} (${item.minutes} min)`; recent.append(li);
      });
      if (!data.overview.recent.length) { const li = document.createElement('li'); li.textContent = 'No study sessions recorded yet.'; recent.append(li); }
      const goalTitle = document.createElement('h4'); goalTitle.textContent = 'Goals';
      const goals = document.createElement('ul');
      data.overview.goals.forEach(item => { const li = document.createElement('li'); li.textContent = `${item.done ? 'Completed' : 'In progress'}: ${item.title}`; goals.append(li); });
      if (!data.overview.goals.length) { const li = document.createElement('li'); li.textContent = 'No goals saved yet.'; goals.append(li); }
      const profile = data.overview.learning_profile || {};
      const profileTitle = document.createElement('h3'); profileTitle.textContent = 'Your learning profile';
      const profileSummary = document.createElement('p');
      profileSummary.textContent = `${profile.activity_label || 'Profile unavailable'} · ${profile.confidence || 'Limited data'}`;
      const profileStats = document.createElement('p');
      profileStats.textContent = `Average session: ${profile.average_session_minutes || 0} min · Active days this week: ${profile.active_days_last_7_days || 0} · Study time this week: ${profile.minutes_last_7_days || 0} min · Study time last 30 days: ${profile.minutes_last_30_days || 0} min`;
      const profileInsights = document.createElement('ul');
      (profile.insights || []).forEach(message => {
        const li = document.createElement('li'); li.textContent = message; profileInsights.append(li);
      });
      if (!profileInsights.children.length) {
        const li = document.createElement('li'); li.textContent = 'Record more sessions to build a useful learning profile.'; profileInsights.append(li);
      }
      const profileNote = document.createElement('p');
      profileNote.className = 'meta';
      profileNote.textContent = 'This profile describes recorded study activity. It does not measure intelligence, understanding or mastery.';
      results.append(heading, totals, nextTitle, next, insightTitle, insightList, profileTitle, profileSummary, profileStats, profileInsights, profileNote, counts, list, recentTitle, recent, goalTitle, goals);
      status.textContent = 'Progress loaded from your TechPath database.';
    } catch (error) { status.textContent = error.message; }
  });

  byId('manager-add-goal')?.addEventListener('click', async () => {
    status.textContent = 'Saving goal...';
    try {
      const data = await send({action: 'create_goal', title: byId('manager-goal').value.trim(), target_date: byId('manager-date').value});
      status.textContent = data.message; byId('manager-goal').value = ''; byId('manager-date').value = '';
    } catch (error) { status.textContent = error.message; }
  });
})();
