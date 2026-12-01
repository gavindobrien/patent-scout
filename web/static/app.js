let domainsData = [];
let transcriptText = null;

const domainSelect = document.getElementById("domain-select");
const domainHelp = document.getElementById("domain-help");
const checklistPanel = document.getElementById("checklist-panel");
const checklistDomainLabel = document.getElementById("checklist-domain-label");
const checklistItems = document.getElementById("checklist-items");
const checklistExtraNotes = document.getElementById("checklist-extra-notes");
const transcriptInput = document.getElementById("transcript-input");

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

loadDomains();
