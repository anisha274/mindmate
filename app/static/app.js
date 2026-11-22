// Owner: Member 4. Chat UI + voice output (Web Speech API, works best in Chrome).
const sessionId = crypto.randomUUID();
const orb = document.getElementById('orb');
const chat = document.getElementById('chat');
const statusEl = document.getElementById('status');
const crisisEl = document.getElementById('crisis');
let voiceOn = true;

function setOrb(state) { orb.className = 'orb ' + state; }

function addMsg(text, who) {
  const div = document.createElement('div');
  div.className = 'msg ' + who;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function speak(text) {
  if (!voiceOn || !('speechSynthesis' in window)) { setOrb('idle'); return; }
  const u = new SpeechSynthesisUtterance(text);
  u.rate = 0.95;
  u.onstart = () => setOrb('speaking');
  u.onend = () => setOrb('idle');
  speechSynthesis.cancel();
  speechSynthesis.speak(u);
}

document.getElementById('mute').onclick = (e) => {
  voiceOn = !voiceOn;
  e.target.textContent = voiceOn ? '🔊' : '🔇';
  if (!voiceOn) speechSynthesis.cancel();
};

document.getElementById('form').onsubmit = async (e) => {
  e.preventDefault();
  const input = document.getElementById('text');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  addMsg(text, 'user');
  setOrb('thinking');
  statusEl.textContent = 'Thinking...';
  try {
    const res = await fetch('/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                       body: JSON.stringify({ session_id: sessionId, text }) });
    const data = await res.json();
    if (data.risk) { crisisEl.textContent = data.reply; crisisEl.classList.remove('hidden'); }
    addMsg(data.reply, 'bot');
    statusEl.textContent = '';
    speak(data.reply);
  } catch (err) {
    addMsg('Sorry, I could not reach the server.', 'bot');
    setOrb('idle');
  }
};
