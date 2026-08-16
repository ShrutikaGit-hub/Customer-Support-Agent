const question = document.querySelector('#question');
const send = document.querySelector('#send');
const empty = document.querySelector('#empty');
const result = document.querySelector('#result');
const answer = document.querySelector('#answer');
const trace = document.querySelector('#trace');
const badge = document.querySelector('#agent-badge');

async function ask() {
  const text = question.value.trim();
  if (!text) return question.focus();
  send.disabled = true;
  send.textContent = 'Agents are working…';
  try {
    const response = await fetch('/api/ask', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question: text})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    empty.hidden = true;
    result.hidden = false;
    badge.textContent = `${data.specialist} · ${data.engine}`;
    answer.innerHTML = data.answer.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    trace.innerHTML = data.steps.map(step => `<div class="step"><span>${step.agent}</span><p>${step.action}</p></div>`).join('');
  } catch (error) {
    alert(error.message || 'Something went wrong.');
  } finally {
    send.disabled = false;
    send.innerHTML = 'Ask AgentDesk <span>→</span>';
  }
}

send.addEventListener('click', ask);
question.addEventListener('keydown', event => { if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') ask(); });
document.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => { question.value = button.dataset.question; ask(); }));
