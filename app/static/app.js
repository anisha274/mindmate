// Owner: Member 4. MindMate v4 chat UI ("letter" design).
// - MindMate replies read like a letter; the student's messages are short notes.
// - #orb is a small 3-bar presence meter: idle / thinking / speaking / listening.
// - Voice is OFF by default: each reply has its own Listen button; #mute turns on auto-read.
// Talks to POST /chat. Response (shared/contract.py ChatResponse):
//   reply, risk, need, follow_up, task {id, title, steps, source}, services
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const orb = $("orb"), chat = $("chat"), statusEl = $("status"), crisisEl = $("crisis");
  const form = $("form"), input = $("text"), autoBtn = $("mute");
  const micBtn = $("mic"), sendBtn = $("send"), chips = $("chips");
  const crisisText = $("crisis-text"), crisisList = $("crisis-list"), crisisClose = $("crisis-close");

  // One id per browser tab, so the dialogue manager remembers this conversation
  const sessionId = (window.crypto && crypto.randomUUID)
    ? crypto.randomUUID()
    : "s-" + Date.now() + "-" + Math.random().toString(36).slice(2);

  const STATUS = {
    idle: "Here with you",
    thinking: "Thinking",
    speaking: "Reading aloud",
    listening: "Listening to you"
  };
  const SPEAKER_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M16 8.5a5 5 0 0 1 0 7"/></svg>';
  const STOP_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"/></svg>';
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canSpeak = "speechSynthesis" in window;

  let autoRead = false;        // OFF by default
  let busy = false;
  let voice = null;
  let finishSpeech = null;
  let playingBtn = null;

  // ---------------- Presence meter + status ----------------
  function setOrb(state) {
    orb.className = "orb " + state;
    statusEl.textContent = STATUS[state] || "";
  }

  // ---------------- Messages ----------------
  function scrollDown() { chat.scrollTop = chat.scrollHeight; }

  function addUserMsg(text) {
    const div = document.createElement("div");
    div.className = "msg user";
    div.textContent = text;
    chat.appendChild(div);
    scrollDown();
  }

  // MindMate reply = letter text + its own Listen button
  function addBotMsg(text, speakText, extraClass) {
    const div = document.createElement("div");
    div.className = "msg bot" + (extraClass ? " " + extraClass : "");
    const body = document.createElement("div");
    body.className = "msg-text";
    body.textContent = text;
    div.appendChild(body);
    if (canSpeak) div.appendChild(makeListenButton(speakText || text));
    chat.appendChild(div);
    scrollDown();
    return { bubble: div, textEl: body };
  }

  function addDots() {
    const div = document.createElement("div");
    div.className = "msg bot";
    div.innerHTML = '<span class="dots"><span></span><span></span><span></span></span>';
    div.setAttribute("aria-label", "MindMate is writing");
    chat.appendChild(div);
    scrollDown();
    return div;
  }

  // Typing effect: shows the reply two letters at a time
  function typeInto(el, text) {
    return new Promise((resolve) => {
      if (reduceMotion || !text) { el.textContent = text; scrollDown(); return resolve(); }
      let i = 0;
      el.textContent = "";
      el.classList.add("typing");
      const timer = setInterval(() => {
        i += 2;
        el.textContent = text.slice(0, i);
        scrollDown();
        if (i >= text.length) {
          clearInterval(timer);
          el.classList.remove("typing");
          resolve();
        }
      }, 18);
    });
  }

  // Task = paper note; each step can be ticked off
  function addTaskCard(task) {
    if (!task || !Array.isArray(task.steps) || task.steps.length === 0) return;
    const card = document.createElement("div");
    card.className = "task-card";
    const h = document.createElement("h3");
    h.textContent = task.title || "Try this";
    const ol = document.createElement("ol");
    task.steps.forEach((step) => {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = step;
      b.setAttribute("aria-pressed", "false");
      b.addEventListener("click", () => {
        const done = li.classList.toggle("done");
        b.setAttribute("aria-pressed", String(done));
      });
      li.appendChild(b);
      ol.appendChild(li);
    });
    card.append(h, ol);
    if (task.source) {
      const src = document.createElement("p");
      src.className = "src";
      src.textContent = "Source: " + task.source;
      card.appendChild(src);
    }
    chat.appendChild(card);
    scrollDown();
  }

  // ---------------- Voice (only when asked) ----------------
  const CALM_VOICES = [
    "Google UK English Female", "Microsoft Aria", "Microsoft Jenny", "Microsoft Libby",
    "Microsoft Sonia", "Samantha", "Karen", "Moira", "Google US English"
  ];

  function pickVoice() {
    const all = window.speechSynthesis.getVoices();
    voice = CALM_VOICES.map((name) => all.find((v) => v.name.includes(name))).find(Boolean)
         || all.find((v) => /^en[-_]/i.test(v.lang))
         || null;
  }
  if (canSpeak) {
    pickVoice();
    window.speechSynthesis.onvoiceschanged = pickVoice;
  }

  // Speaks sentence by sentence (Chrome stops very long single utterances)
  function speak(text) {
    return new Promise((resolve) => {
      if (!canSpeak || !text) return resolve();
      window.speechSynthesis.cancel();
      const done = () => {
        if (finishSpeech === done) finishSpeech = null;
        resolve();
      };
      finishSpeech = done;
      const parts = text.match(/[^.!?]+[.!?]*/g) || [text];
      parts.forEach((part, idx) => {
        const u = new SpeechSynthesisUtterance(part.trim());
        if (voice) { u.voice = voice; u.lang = voice.lang; } else { u.lang = "en-US"; }
        u.rate = 0.93;
        u.pitch = 1.0;
        u.onerror = done;
        if (idx === parts.length - 1) u.onend = done;
        window.speechSynthesis.speak(u);
      });
    });
  }

  function setListenLook(btn, playing) {
    btn.classList.toggle("playing", playing);
    btn.innerHTML = (playing ? STOP_SVG : SPEAKER_SVG) + (playing ? "Stop" : "Listen");
  }

  function resetListenButton() {
    if (playingBtn) { setListenLook(playingBtn, false); playingBtn = null; }
  }

  function stopSpeech() {
    if (canSpeak) window.speechSynthesis.cancel();
    if (finishSpeech) finishSpeech();
    resetListenButton();
  }

  async function play(text, btn) {
    stopSpeech();
    if (btn) { playingBtn = btn; setListenLook(btn, true); }
    setOrb("speaking");
    await speak(text);
    if (btn && playingBtn === btn) resetListenButton();
    if (!busy) setOrb("idle");
  }

  function makeListenButton(text) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "listen";
    btn.setAttribute("aria-label", "Read this reply aloud");
    setListenLook(btn, false);
    btn.addEventListener("click", () => {
      if (playingBtn === btn) { stopSpeech(); setOrb("idle"); return; }
      play(text, btn);
    });
    return btn;
  }

  // #mute = auto-read toggle, OFF by default
  autoBtn.addEventListener("click", () => {
    autoRead = !autoRead;
    autoBtn.classList.toggle("on", autoRead);
    autoBtn.setAttribute("aria-pressed", String(autoRead));
    autoBtn.querySelector(".toggle-text").textContent = autoRead ? "Auto-read on" : "Auto-read off";
    if (!autoRead) { stopSpeech(); setOrb("idle"); }
  });

  // ---------------- Crisis banner ----------------
  // Puts text into an element and turns phone numbers into tap-to-call links
  function fillWithPhoneLinks(el, text) {
    el.textContent = "";
    String(text || "").split(/(\+?\d[\d\- ]{1,14}\d)/).forEach((piece, i) => {
      if (i % 2 === 1) {
        const a = document.createElement("a");
        a.href = "tel:" + piece.replace(/[^\d+]/g, "");
        a.textContent = piece;
        el.appendChild(a);
      } else if (piece) {
        el.appendChild(document.createTextNode(piece));
      }
    });
  }

  // Help box: the numbers live ONLY here (one line per service, from safety/crisis.py).
  // The chat bubble keeps the short, gentle reply text, and the student can keep writing.
  function showCrisis(data) {
    const services = (data.services || []).map((x) => String(x || "").trim()).filter(Boolean);
    crisisList.textContent = "";
    services.forEach((s) => {
      const li = document.createElement("li");
      fillWithPhoneLinks(li, s);
      crisisList.appendChild(li);
    });
    // Older crisis replies kept the numbers in the reply text: then show that text in the box instead
    const servicesHaveNumbers = services.some((s) => /\d{3}/.test(s));
    crisisText.classList.toggle("hidden", servicesHaveNumbers);
    if (!servicesHaveNumbers) {
      fillWithPhoneLinks(crisisText, data.reply || "Kaan Pete Roi: 09612-119911\nEmergency: 999");
    }
    crisisEl.classList.remove("hidden");      // stays until the student closes it; shown again only if needed
  }
  crisisClose.addEventListener("click", () => crisisEl.classList.add("hidden"));

  // ---------------- Send a message ----------------
  async function send(text) {
    if (busy) return;
    busy = true;
    sendBtn.disabled = true;
    stopSpeech();
    chips.classList.add("hidden");

    addUserMsg(text);
    setOrb("thinking");
    const dots = addDots();

    let data;
    try {
      const res = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, text: text })
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      data = await res.json();
    } catch (err) {
      console.error("chat error:", err);
      data = { reply: "MindMate can't reach the server right now. Check your connection and send your message again.", risk: false };
    }
    dots.remove();

    if (data.risk) showCrisis(data);

    // For a task the steps go in the note, so the reply stays short; Listen reads the full reply
    const hasTask = !data.risk && data.task && Array.isArray(data.task.steps) && data.task.steps.length;
    const shownText = hasTask
      ? "Let's try one small thing together. Tick each step as you go."
      : (data.reply || "");

    const { textEl, bubble } = addBotMsg("", data.reply || "");
    await typeInto(textEl, shownText);
    if (hasTask) addTaskCard(data.task);

    busy = false;
    sendBtn.disabled = false;
    setOrb("idle");
    input.focus();

    if (autoRead) play(data.reply || "", bubble.querySelector(".listen"));
  }

  // Pressing Enter in the text box submits the form
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    send(text);
  });

  chips.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => send(chip.textContent.trim()));
  });

  // ---------------- Mic input (Chrome / Edge) ----------------
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Recognition) {
    micBtn.classList.remove("hidden");
    const rec = new Recognition();
    rec.lang = "en-US";
    rec.interimResults = true;
    rec.continuous = false;
    let listening = false;

    rec.onresult = (e) => {
      input.value = Array.from(e.results).map((r) => r[0].transcript).join("");
    };
    const stopListening = () => {
      listening = false;
      micBtn.classList.remove("on");
      if (!busy) setOrb("idle");
      input.focus();
    };
    rec.onend = stopListening;
    rec.onerror = stopListening;

    micBtn.addEventListener("click", () => {
      if (listening) { rec.stop(); return; }
      stopSpeech();
      listening = true;
      micBtn.classList.add("on");
      setOrb("listening");
      try { rec.start(); } catch (err) { stopListening(); }
    });
  }

  // ---------------- Colour themes ----------------
  const THEMES = ["sky", "navy", "forest"];
  function setTheme(name) {
    if (!THEMES.includes(name)) name = "sky";
    document.body.dataset.theme = name;
    document.querySelectorAll(".theme-dot").forEach((d) => {
      const on = d.dataset.theme === name;
      d.classList.toggle("active", on);
      d.setAttribute("aria-pressed", String(on));
    });
    try { localStorage.setItem("mindmate-theme", name); } catch (e) { /* storage blocked: ignore */ }
  }
  document.querySelectorAll(".theme-dot").forEach((d) => {
    d.addEventListener("click", () => setTheme(d.dataset.theme));
  });
  let savedTheme = "sky";
  try { savedTheme = localStorage.getItem("mindmate-theme") || "sky"; } catch (e) { /* ignore */ }
  setTheme(savedTheme);

  // ---------------- Greeting ----------------
  const hello = addBotMsg("Hi. How are you feeling today?",
    "Hi. How are you feeling today? Write anything. Nothing you say here is judged.", "hello");
  const sub = document.createElement("span");
  sub.className = "sub";
  sub.textContent = "Write anything. Nothing you say here is judged.";
  hello.textEl.after(sub);
  setOrb("idle");
  input.focus();
})();
