let domainsData = [];
let transcriptText = null;
let ws = null;
let finalInventionText = null;

const domainSelect = document.getElementById("domain-select");
const domainHelp = document.getElementById("domain-help");
const checklistPanel = document.getElementById("checklist-panel");
const checklistDomainLabel = document.getElementById("checklist-domain-label");
const checklistItems = document.getElementById("checklist-items");
const checklistExtraNotes = document.getElementById("checklist-extra-notes");
const transcriptInput = document.getElementById("transcript-input");
const startInterviewBtn = document.getElementById("start-interview-btn");
const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatDoneBtn = document.getElementById("chat-done-btn");
const reviewChips = document.getElementById("review-chips");

function showScreen(id) {
  for (const screen of document.querySelectorAll(".screen")) {
    screen.hidden = screen.id !== id;
  }
}

function appendChatLine(cls, text) {
  const div = document.createElement("div");
  div.className = cls;
  div.textContent = text;
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function connectInterview(domain, transcript) {
  const wsProtocol = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${wsProtocol}//${location.host}/ws/interview`);

  ws.addEventListener("open", () => {
    ws.send(JSON.stringify({ domain, transcript }));
  });

  ws.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "question") {
      appendChatLine("question", message.text);
      chatInput.disabled = false;
      chatInput.focus();
    } else if (message.type === "summary") {
      enterReviewScreen(message.text);
    }
  });

  ws.addEventListener("close", () => {
    chatInput.disabled = true;
  });
}

function sendAnswer(text) {
  appendChatLine("answer", text);
  ws.send(JSON.stringify({ text }));
  chatInput.disabled = true;
}

function enterReviewScreen(summary) {
  finalInventionText = summary;
  showScreen("screen-review");
  reviewChips.textContent = summary;
}

function renderChecklist(domainValue) {
  const domain = domainsData.find((d) => d.value === domainValue);
  if (!domain) return;

  checklistDomainLabel.textContent = domain.label;
  checklistItems.innerHTML = "";
  for (const item of domain.checklist) {
    const li = document.createElement("li");
    li.textContent = item;
    checklistItems.appendChild(li);
  }

  checklistExtraNotes.innerHTML = "";
  for (const note of domain.extra_notes) {
    const li = document.createElement("li");
    li.textContent = note;
    checklistExtraNotes.appendChild(li);
  }

  checklistPanel.hidden = false;
  domainHelp.textContent = `Interviewer will treat this as a ${domain.label} invention.`;
}

async function loadDomains() {
  const response = await fetch("/api/domains");
  domainsData = await response.json();

  domainSelect.innerHTML = "";
  for (const domain of domainsData) {
    const option = document.createElement("option");
    option.value = domain.value;
    option.textContent = domain.label;
    domainSelect.appendChild(option);
  }

  renderChecklist(domainSelect.value);
}

domainSelect.addEventListener("change", () => renderChecklist(domainSelect.value));

transcriptInput.addEventListener("change", async () => {
  const file = transcriptInput.files[0];
  transcriptText = file ? await file.text() : null;
});

startInterviewBtn.addEventListener("click", () => {
  showScreen("screen-chat");
  chatLog.innerHTML = "";
  chatInput.disabled = true;
  connectInterview(domainSelect.value, transcriptText);
});

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = chatInput.value.trim();
  if (!text || !ws) return;
  sendAnswer(text);
  chatInput.value = "";
});

chatDoneBtn.addEventListener("click", () => {
  if (!ws) return;
  sendAnswer("done");
});

loadDomains();
