const chatBox = document.getElementById("chat-box");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const thinkingText = document.getElementById("thinking-text");

/* ---------------- DARK MODE ---------------- */
const themeToggle = document.getElementById("theme-toggle");

if (localStorage.getItem("theme") === "dark") {
    document.body.classList.add("dark");
}

themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    localStorage.setItem("theme",
        document.body.classList.contains("dark") ? "dark" : "light");
});

/* ---------------- SEND MESSAGE ---------------- */
sendBtn.addEventListener("click", sendMessage);
input.addEventListener("keypress", e => {
    if (e.key === "Enter") sendMessage();
});

function sendMessage() {
    const message = input.value.trim();
    if (!message) return;

    addMessage("user", message);
    input.value = "";
    thinkingText.style.display = "block";
    sendBtn.disabled = true;


    // NORMAL AI CHAT
    fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
    })
    .then(res => res.json())
    .then(data => {
        thinkingText.style.display = "none";
        sendBtn.disabled = false;
        addMessage("bot", data.reply);
    })
    .catch(() => {
        thinkingText.style.display = "none";
        sendBtn.disabled = false;
        addMessage("bot", "Something went wrong.");
    });
}

/* ---------------- ADD MESSAGE ---------------- */
function addMessage(sender, text) {
    const msg = document.createElement("div");
    msg.classList.add("message", sender);
    msg.textContent = text; // SAFE (no innerHTML)
    chatBox.appendChild(msg);
    chatBox.scrollTop = chatBox.scrollHeight;
    saveChat();
}

/* ---------------- CLEAR CHAT ---------------- */
document.getElementById("clear-chat").addEventListener("click", () => {
    chatBox.innerHTML = "";
    localStorage.removeItem("chatHistory");
    fetch("/clear", { method: "POST" });
});

/* ---------------- EXPORT PDF ---------------- */
document.getElementById("export-chat").addEventListener("click", () => {
    window.location.href = "/export";
});

/* ---------------- LOCAL STORAGE ---------------- */
function saveChat() {
    localStorage.setItem("chatHistory", chatBox.innerHTML);
}

function loadChat() {
    const saved = localStorage.getItem("chatHistory");
    if (saved) chatBox.innerHTML = saved;
}

window.onload = loadChat;