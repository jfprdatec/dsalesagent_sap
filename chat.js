const chat = document.getElementById("chat");
const messageInput = document.getElementById("message");
const sendBtn = document.getElementById("send");
const statusEl = document.getElementById("status");
const endpointInput = document.getElementById("endpoint");
const conversationIdInput = document.getElementById("conversationId");
const accountIdInput = document.getElementById("accountId");

let conversationId = "";

function addBubble(text, who) {
  const wrap = document.createElement("div");
  wrap.className = `bubble ${who}`;
  wrap.textContent = text;
  chat.appendChild(wrap);
  chat.scrollTop = chat.scrollHeight;
}

function setStatus(text) {
  statusEl.textContent = text;
}

function buildPayload(content) {
  if (!conversationId) {
    const manual = conversationIdInput.value.trim();
    conversationId = manual || String(Math.floor(Math.random() * 900000) + 100000);
  }
  return {
    active_agent_bot: true,
    message_type: "incoming",
    content,
    account: { id: Number(accountIdInput.value) || 123 },
    conversation: {
      id: Number(conversationId),
      channel: "Channel::Api",
      meta: { assignee: null },
      messages: [{ attachments: [] }]
    }
  };
}

async function sendMessage() {
  const text = messageInput.value.trim();
  if (!text) return;

  addBubble(text, "user");
  messageInput.value = "";
  sendBtn.disabled = true;
  setStatus("Enviando...");

  try {
    const res = await fetch(endpointInput.value, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload(text))
    });
    const data = await res.json();
    if (data?.status === "queued") {
      setStatus("Esperando más mensajes...");
      return;
    }
    const reply = data?.response?.content || JSON.stringify(data);
    addBubble(reply, "bot");
    setStatus("Listo");
  } catch (err) {
    addBubble(`Error: ${err.message}`, "bot");
    setStatus("Error");
  } finally {
    sendBtn.disabled = false;
    messageInput.focus();
  }
}

sendBtn.addEventListener("click", sendMessage);
messageInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
