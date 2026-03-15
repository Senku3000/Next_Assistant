const chatArea = document.getElementById("chatArea");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const helpBtn = document.getElementById("helpBtn");
const helpOverlay = document.getElementById("helpOverlay");
const helpClose = document.getElementById("helpClose");

let sessionId = null;

// Help overlay toggle
helpBtn.addEventListener("click", () => helpOverlay.classList.add("active"));
helpClose.addEventListener("click", () => helpOverlay.classList.remove("active"));
helpOverlay.addEventListener("click", (e) => {
    if (e.target === helpOverlay) helpOverlay.classList.remove("active");
});

chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = messageInput.value.trim();
    if (!message) return;

    addMessage(message, "user");
    messageInput.value = "";
    sendBtn.disabled = true;

    const typingEl = showTypingIndicator();

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message, session_id: sessionId }),
        });

        if (!response.ok) throw new Error("Server error");

        const data = await response.json();
        sessionId = data.session_id;

        removeTypingIndicator(typingEl);
        addAssistantMessage(data.reply, data.thinking, data.tools_used);
    } catch (error) {
        removeTypingIndicator(typingEl);
        addMessage("Sorry, something went wrong. Please check that the server is running.", "assistant");
    } finally {
        sendBtn.disabled = false;
        messageInput.focus();
    }
});

function addMessage(text, role) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${role}-message`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "assistant" ? "N" : "Y";

    const content = document.createElement("div");
    content.className = "message-content";
    content.innerHTML = formatMessage(text);

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatArea.appendChild(messageDiv);
    chatArea.scrollTop = chatArea.scrollHeight;
}

function addAssistantMessage(reply, thinking, toolsUsed) {
    const messageDiv = document.createElement("div");
    messageDiv.className = "message assistant-message";

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "N";

    const content = document.createElement("div");
    content.className = "message-content";

    // Thinking block (if tools were used)
    if (thinking && thinking.length > 0) {
        const thinkingBlock = document.createElement("div");
        thinkingBlock.className = "thinking-block";

        const thinkingToggle = document.createElement("div");
        thinkingToggle.className = "thinking-toggle";
        thinkingToggle.innerHTML = `
            <svg class="thinking-chevron" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
            <span>Reasoning</span>
        `;

        const thinkingContent = document.createElement("div");
        thinkingContent.className = "thinking-content";
        thinking.forEach((step) => {
            const stepEl = document.createElement("div");
            stepEl.className = "thinking-step";
            stepEl.textContent = step;
            thinkingContent.appendChild(stepEl);
        });

        thinkingToggle.addEventListener("click", () => {
            thinkingBlock.classList.toggle("expanded");
        });

        thinkingBlock.appendChild(thinkingToggle);
        thinkingBlock.appendChild(thinkingContent);
        content.appendChild(thinkingBlock);
    }

    // Reply text
    const replyDiv = document.createElement("div");
    replyDiv.innerHTML = formatMessage(reply);
    content.appendChild(replyDiv);

    // Info icon (if tools were used)
    if (toolsUsed && toolsUsed.length > 0) {
        const infoWrapper = document.createElement("div");
        infoWrapper.className = "info-wrapper";

        const infoIcon = document.createElement("button");
        infoIcon.className = "info-icon";
        infoIcon.innerHTML = "i";
        infoIcon.title = "View tools used";

        const toolPopup = document.createElement("div");
        toolPopup.className = "tool-popup";
        toolPopup.innerHTML = `
            <div class="tool-popup-header">Tools Used</div>
            ${toolsUsed
                .map(
                    (t) => `
                <div class="tool-popup-item">
                    <span class="tool-popup-name">${t.name}</span>
                    <span class="tool-popup-args">${Object.entries(t.args)
                        .map(([k, v]) => `${k}: ${typeof v === "string" && v.length > 40 ? v.slice(0, 40) + "..." : v}`)
                        .join(", ")}</span>
                </div>
            `
                )
                .join("")}
        `;

        infoIcon.addEventListener("click", (e) => {
            e.stopPropagation();
            toolPopup.classList.toggle("active");
        });

        // Close popup when clicking elsewhere
        document.addEventListener("click", () => toolPopup.classList.remove("active"), { once: false });

        infoWrapper.appendChild(infoIcon);
        infoWrapper.appendChild(toolPopup);
        content.appendChild(infoWrapper);
    }

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatArea.appendChild(messageDiv);
    chatArea.scrollTop = chatArea.scrollHeight;
}

function formatMessage(text) {
    let html = text
        .replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
        .replace(/`([^`]+)`/g, '<code style="background:rgba(108,92,231,0.15);padding:2px 6px;border-radius:4px;font-size:13px;">$1</code>')
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>");

    if (!html.includes("<pre>") && !html.includes("<ul>")) {
        html = `<p>${html}</p>`;
    }

    return html;
}

function showTypingIndicator() {
    const messageDiv = document.createElement("div");
    messageDiv.className = "message assistant-message";

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "N";

    const content = document.createElement("div");
    content.className = "message-content";
    content.innerHTML = `
        <div class="tool-status">
            <div class="tool-status-dot"></div>
            Nexa is thinking...
        </div>
        <div class="typing-indicator">
            <span></span><span></span><span></span>
        </div>
    `;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatArea.appendChild(messageDiv);
    chatArea.scrollTop = chatArea.scrollHeight;

    return messageDiv;
}

function removeTypingIndicator(el) {
    if (el && el.parentNode) {
        el.parentNode.removeChild(el);
    }
}

// Allow Enter to send, Shift+Enter for newline
messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        chatForm.dispatchEvent(new Event("submit"));
    }
});
