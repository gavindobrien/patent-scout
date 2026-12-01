let domainsData = [];
let transcriptText = null;
let ws = null;
let reviewBaseText = "";
let reviewFlags = [];

const FLAG_PATTERN =
  /\((assumed detail, not confirmed by inventor|suggested by interviewer, adopted by inventor): ([^)]*)\)/g;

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
const reviewPreview = document.getElementById("review-preview");
const runPipelineBtn = document.getElementById("run-pipeline-btn");
const runLog = document.getElementById("run-log");
const runResult = document.getElementById("run-result");
const runSavedPath = document.getElementById("run-saved-path");
const runMemo = document.getElementById("run-memo");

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

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function enterReviewScreen(summary) {
  reviewBaseText = summary;
  reviewFlags = [...summary.matchAll(FLAG_PATTERN)].map((match) => ({
    start: match.index,
    end: match.index + match[0].length,
    kind: match[1].startsWith("assumed") ? "assumed" : "suggested",
    detail: match[2],
    decision: "accept", // "accept" | "edit" | "remove"
    editedText: match[2],
  }));

  showScreen("screen-review");
  renderReviewPreview();
  renderReviewChips();
}

function renderReviewPreview() {
  let html = "";
  let cursor = 0;
  for (const flag of reviewFlags) {
    html += escapeHtml(reviewBaseText.slice(cursor, flag.start));
    html += `<mark class="${flag.kind}">${escapeHtml(reviewBaseText.slice(flag.start, flag.end))}</mark>`;
    cursor = flag.end;
  }
  html += escapeHtml(reviewBaseText.slice(cursor));
  reviewPreview.innerHTML = html;
}

function renderReviewChips() {
  reviewChips.innerHTML = "";

  if (reviewFlags.length === 0) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "No assumed or suggested details were flagged — nothing to resolve.";
    reviewChips.appendChild(p);
    return;
  }

  reviewFlags.forEach((flag) => {
    const chip = document.createElement("div");
    chip.className = "chip";

    const kindLabel = document.createElement("div");
    kindLabel.className = "chip-kind";
    kindLabel.textContent =
      flag.kind === "assumed" ? "Assumed detail, not confirmed by inventor" : "Suggested by interviewer, adopted";
    chip.appendChild(kindLabel);

    const detailText = document.createElement("div");
    detailText.className = "chip-detail";
    chip.appendChild(detailText);

    const textarea = document.createElement("textarea");
    textarea.value = flag.editedText;
    textarea.hidden = true;
    textarea.addEventListener("input", () => {
      flag.editedText = textarea.value;
      detailText.textContent = flag.editedText;
    });
    chip.appendChild(textarea);

    function refresh() {
      chip.classList.toggle("decision-remove", flag.decision === "remove");
      textarea.hidden = flag.decision !== "edit";
      detailText.textContent = flag.decision === "remove" ? "(will be removed)" : flag.editedText;
    }

    const actions = document.createElement("div");
    actions.className = "chip-actions";

    const acceptBtn = document.createElement("button");
    acceptBtn.type = "button";
    acceptBtn.textContent = "Accept";
    acceptBtn.addEventListener("click", () => {
      flag.decision = "accept";
      flag.editedText = flag.detail;
      textarea.value = flag.editedText;
      refresh();
    });

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => {
      flag.decision = "edit";
      refresh();
      textarea.focus();
    });

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.textContent = "Remove";
    removeBtn.addEventListener("click", () => {
      flag.decision = "remove";
      refresh();
    });

    actions.append(acceptBtn, editBtn, removeBtn);
    chip.appendChild(actions);
    refresh();

    reviewChips.appendChild(chip);
  });
}

function reconstructInventionText() {
  let result = "";
  let cursor = 0;
  for (const flag of reviewFlags) {
    result += reviewBaseText.slice(cursor, flag.start);
    if (flag.decision !== "remove") {
      result += flag.editedText;
    }
    cursor = flag.end;
  }
  result += reviewBaseText.slice(cursor);
  // A removed clause can leave a double space behind (nothing fills the
  // gap where the parenthetical used to sit).
  return result.replace(/ {2,}/g, " ");
}

function appendRunLine(text) {
  runLog.textContent += `${text}\n`;
  runLog.scrollTop = runLog.scrollHeight;
}

async function startPipelineRun() {
  const domain = domainSelect.value;
  const inventionText = reconstructInventionText();

  showScreen("screen-run");
  runLog.textContent = "";
  runResult.hidden = true;

  const startResponse = await fetch("/api/pipeline/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ invention_text: inventionText, domain }),
  });
  const { run_id } = await startResponse.json();

  const source = new EventSource(`/api/pipeline/stream/${run_id}`);

  source.addEventListener("subagent", (event) => {
    const data = JSON.parse(event.data);
    appendRunLine(`-> delegating to subagent: ${data.name}`);
  });

  source.addEventListener("narration", (event) => {
    const data = JSON.parse(event.data);
    appendRunLine(data.text.slice(0, 200));
  });

  source.addEventListener("finishing", () => {
    appendRunLine("Finishing up...");
  });

  source.addEventListener("done", (event) => {
    const data = JSON.parse(event.data);
    runSavedPath.textContent = `Memo saved to: ${data.path}`;
    runMemo.textContent = data.memo;
    runResult.hidden = false;
    source.close();
  });

  source.addEventListener("error", (event) => {
    if (event.data) {
      const data = JSON.parse(event.data);
      appendRunLine(`Error: ${data.text}`);
    } else {
      appendRunLine("Connection to the server was lost.");
    }
    source.close();
  });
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

runPipelineBtn.addEventListener("click", () => {
  startPipelineRun();
});

loadDomains();
