// Contract Compliance Auditor - Frontend Logic

// Tab switching
document.querySelectorAll('.tab-link').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        const tabId = link.dataset.tab;

        // Update active tab link
        document.querySelectorAll('.tab-link').forEach(l => l.classList.remove('active'));
        link.classList.add('active');

        // Show/hide tab content
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        document.getElementById(tabId).classList.add('active');
    });
});

// Run full audit
async function runAudit() {
    const btn = document.getElementById('run-audit-btn');
    const loading = document.getElementById('audit-loading');
    const result = document.getElementById('audit-result');
    const content = document.getElementById('audit-content');

    btn.disabled = true;
    btn.setAttribute('aria-busy', 'true');
    loading.style.display = 'block';
    result.style.display = 'none';

    try {
        const response = await fetch('/api/audit', { method: 'POST' });
        const data = await response.json();

        if (data.status === 'success') {
            content.innerHTML = data.report;
            result.style.display = 'block';
        } else {
            content.innerHTML = `<p style="color:red;">Error: ${data.message}</p>`;
            result.style.display = 'block';
        }
    } catch (err) {
        content.innerHTML = `<p style="color:red;">Network error: ${err.message}</p>`;
        result.style.display = 'block';
    } finally {
        btn.disabled = false;
        btn.removeAttribute('aria-busy');
        loading.style.display = 'none';
    }
}

// Generate checklist
async function runChecklist() {
    const btn = document.getElementById('run-checklist-btn');
    const loading = document.getElementById('audit-loading');
    const result = document.getElementById('audit-result');
    const content = document.getElementById('audit-content');

    btn.disabled = true;
    btn.setAttribute('aria-busy', 'true');
    loading.style.display = 'block';
    result.style.display = 'none';

    try {
        const response = await fetch('/api/checklist', { method: 'POST' });
        const data = await response.json();

        if (data.status === 'success') {
            content.innerHTML = data.checklist;
            result.style.display = 'block';
        } else {
            content.innerHTML = `<p style="color:red;">Error: ${data.message}</p>`;
            result.style.display = 'block';
        }
    } catch (err) {
        content.innerHTML = `<p style="color:red;">Network error: ${err.message}</p>`;
        result.style.display = 'block';
    } finally {
        btn.disabled = false;
        btn.removeAttribute('aria-busy');
        loading.style.display = 'none';
    }
}

// Reset agent
async function resetAgent() {
    await fetch('/api/reset', { method: 'POST' });
    document.getElementById('audit-result').style.display = 'none';
    document.getElementById('chat-messages').innerHTML = '';
}

// Chat - send message
async function sendMessage(event) {
    event.preventDefault();
    const input = document.getElementById('chat-input');
    const question = input.value.trim();
    if (!question) return;

    appendMessage('user', question);
    input.value = '';
    input.disabled = true;

    // Show typing indicator
    const typingId = appendMessage('assistant', '<p aria-busy="true">Thinking...</p>');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question }),
        });
        const data = await response.json();

        // Remove typing indicator
        document.getElementById(typingId).remove();

        if (data.status === 'success') {
            appendMessage('assistant', data.answer);
        } else {
            appendMessage('assistant', `<p style="color:red;">Error: ${data.message}</p>`);
        }
    } catch (err) {
        document.getElementById(typingId).remove();
        appendMessage('assistant', `<p style="color:red;">Network error: ${err.message}</p>`);
    } finally {
        input.disabled = false;
        input.focus();
    }
}

// Ask a predefined question
function askQuestion(question) {
    document.getElementById('chat-input').value = question;
    // Switch to chat tab
    document.querySelectorAll('.tab-link').forEach(l => l.classList.remove('active'));
    document.querySelector('[data-tab="chat"]').classList.add('active');
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.getElementById('chat').classList.add('active');
}

// Helper: append chat message
let msgCounter = 0;
function appendMessage(role, html) {
    const messages = document.getElementById('chat-messages');
    const id = `msg-${++msgCounter}`;
    const div = document.createElement('div');
    div.id = id;
    div.className = `chat-msg ${role}`;
    div.innerHTML = role === 'user' ? `<p>${escapeHtml(html)}</p>` : html;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return id;
}

// Helper: escape HTML for user messages
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
