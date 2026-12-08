const $ = (id) => document.getElementById(id);
const state = {
  runtime: localStorage.getItem("hacki.runtime") || "http://127.0.0.1:8765",
  comfy: localStorage.getItem("hacki.comfy") || "http://127.0.0.1:8188",
  workflow: localStorage.getItem("hacki.workflow") || "",
  promptNode: localStorage.getItem("hacki.promptNode") || ""
};
const messages = $("messages");
const welcome = $("welcome");

function showView(name) {
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === `view-${name}`));
  document.querySelectorAll(".nav").forEach((nav) => nav.classList.toggle("active", nav.dataset.view === name));
}
document.querySelectorAll(".nav").forEach((button) => button.addEventListener("click", () => showView(button.dataset.view)));
$("new-chat").addEventListener("click", () => { messages.replaceChildren(); welcome.hidden = false; showView("chat"); });

function addMessage(role, text, error = false) {
  welcome.hidden = true;
  const item = document.createElement("div");
  item.className = `message ${role}${error ? " error" : ""}`;
  item.textContent = text;
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
  return item;
}
async function sendMessage(text) {
  const clean = text.trim();
  if (!clean) return;
  addMessage("user", clean);
  const pending = addMessage("assistant", "Hacki está pensando…");
  try {
    const response = await fetch(`${state.runtime.replace(/\/$/, "")}/api/chat`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: clean })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.error || "No se pudo consultar el runtime local.");
    pending.textContent = data.reply;
  } catch (error) {
    pending.classList.add("error");
    pending.textContent = `No pude conectar con Hacki local: ${error.message}. Inicia el runtime en este dispositivo y comprueba la URL en Configuración.`;
  }
}
$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const field = $("message");
  const text = field.value;
  field.value = "";
  sendMessage(text);
});
$("message").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("chat-form").requestSubmit();
  }
});
document.querySelectorAll(".suggestion").forEach((button) => button.addEventListener("click", () => sendMessage(button.dataset.prompt)));

function loadSettings() {
  $("runtime-url").value = state.runtime;
  $("comfy-url").value = state.comfy;
  $("workflow").value = state.workflow;
  $("prompt-node").value = state.promptNode;
}
$("save-settings").addEventListener("click", () => {
  state.runtime = $("runtime-url").value.trim().replace(/\/$/, "");
  state.comfy = $("comfy-url").value.trim().replace(/\/$/, "");
  state.workflow = $("workflow").value.trim();
  state.promptNode = $("prompt-node").value.trim();
  localStorage.setItem("hacki.runtime", state.runtime);
  localStorage.setItem("hacki.comfy", state.comfy);
  localStorage.setItem("hacki.workflow", state.workflow);
  localStorage.setItem("hacki.promptNode", state.promptNode);
  $("settings-status").textContent = "Configuración guardada en este navegador.";
});
loadSettings();

async function generateImage(prompt) {
  if (!state.workflow || !state.promptNode) throw new Error("Configura el workflow API y el ID del nodo de prompt en Ajustes.");
  let workflow;
  try { workflow = JSON.parse(state.workflow); } catch { throw new Error("El workflow no contiene JSON válido."); }
  if (!workflow[state.promptNode]?.inputs || !("text" in workflow[state.promptNode].inputs)) {
    throw new Error("El nodo indicado debe tener una entrada llamada text. Comprueba el ID del nodo CLIP Text Encode.");
  }
  workflow[state.promptNode].inputs.text = prompt;
  const base = state.comfy.replace(/\/$/, "");
  const queued = await fetch(`${base}/prompt`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: workflow })
  });
  const queuedData = await queued.json();
  if (!queued.ok) throw new Error(queuedData.error?.message || "ComfyUI rechazó el workflow.");
  $("image-status").textContent = "Generación en curso en tu dispositivo…";
  for (let attempt = 0; attempt < 90; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    const historyResponse = await fetch(`${base}/history/${queuedData.prompt_id}`);
    const history = await historyResponse.json();
    const outputs = history[queuedData.prompt_id]?.outputs || {};
    const imageOutput = Object.values(outputs).flatMap((entry) => entry.images || [])[0];
    if (imageOutput) {
      const imageUrl = new URL(`${base}/view`);
      imageUrl.search = new URLSearchParams({
        filename: imageOutput.filename, subfolder: imageOutput.subfolder || "", type: imageOutput.type || "output"
      });
      const image = document.createElement("img");
      image.alt = prompt;
      image.src = imageUrl.toString();
      $("image-results").replaceChildren(image);
      $("image-status").textContent = "Imagen generada localmente.";
      return;
    }
  }
  throw new Error("La generación tardó demasiado. Revisa la cola de ComfyUI.");
}
$("image-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = $("image-prompt").value.trim();
  if (!prompt) return;
  $("image-status").textContent = "Conectando con ComfyUI local…";
  try { await generateImage(prompt); }
  catch (error) { $("image-status").textContent = error.message; }
});

async function checkRuntime() {
  try {
    const response = await fetch(`${state.runtime}/health`, { signal: AbortSignal.timeout(1800) });
    const data = await response.json();
    $("connection-state").textContent = response.ok ? `Conectado · ${data.model || "Hacki"} · ${data.device}` : "No disponible";
    document.querySelector(".status-dot").style.background = response.ok ? "#61d6a0" : "#d39d5b";
  } catch {
    $("connection-state").textContent = "Sin conectar";
    document.querySelector(".status-dot").style.background = "#d39d5b";
  }
}
checkRuntime();
