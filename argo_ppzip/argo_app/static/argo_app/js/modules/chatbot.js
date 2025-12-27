window.FloatChatBot = {
    messageElement: null,

    initialize() {
        // Grab the message container
        this.messageElement = document.querySelector(".chatbot-messages");

        // Handle preset buttons
        document.querySelectorAll(".chatbot-prompts button").forEach(btn => {
            btn.addEventListener("click", () => {
                this.askQuery(btn.textContent);
            });
        });

        // Handle free-text input
        const input = document.getElementById("chatbot-user-input");
        const sendBtn = document.getElementById("chatbot-send-btn");

        if (input && sendBtn) {
            // Click event
            sendBtn.addEventListener("click", () => {
                const query = input.value.trim();
                if (query) {
                    this.askQuery(query);
                    input.value = ""; // clear input
                }
            });

            // Press Enter key
            input.addEventListener("keypress", (e) => {
                if (e.key === "Enter") {
                    sendBtn.click();
                }
            });
        }

        console.log("FloatChatBot initialized with free-text input");
    },

    updateStatus(message) {
        if (this.messageElement) {
            const msgEl = document.createElement("p");
            msgEl.innerHTML = message;
            this.messageElement.appendChild(msgEl);
            this.messageElement.scrollTop = this.messageElement.scrollHeight; // auto-scroll
        }
    },

    async askQuery(query) {
        this.updateStatus(`<strong>You:</strong> ${query} <br><em>Thinking...</em>`);

        try {
            const response = await fetch("/api/chatbot/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": this.getCSRFToken()
                },
                body: JSON.stringify({ query })
            });

            const data = await response.json();

            if (data.reply) {
                this.updateStatus(`<strong>Bot:</strong> ${data.reply}`);
            } else {
                this.updateStatus("⚠️ No response from chatbot.");
            }
        } catch (err) {
            console.error("Chatbot error:", err);
            this.updateStatus("⚠️ Error contacting chatbot server.");
        }
    },

    getCSRFToken() {
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        return match ? match[1] : "";
    }
};

// Initialize when DOM is ready
document.addEventListener("DOMContentLoaded", () => {
    if (window.FloatChatBot) {
        window.FloatChatBot.initialize();
    }
});
