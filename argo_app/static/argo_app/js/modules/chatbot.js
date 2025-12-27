// FloatChatBot Module - Fixed Version
window.FloatChatBot = {
    messageElement: null,

    initialize() {
        console.log('FloatChatBot initializing...');
        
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
                    input.value = "";
                }
            });

            // Press Enter key
            input.addEventListener("keypress", (e) => {
                if (e.key === "Enter") {
                    sendBtn.click();
                }
            });
        }

        console.log("FloatChatBot initialized");
    },

    updateStatus(message, isUser = false) {
        if (!this.messageElement) return;

        const messageDiv = document.createElement("div");
        messageDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;
        
        // Avatar
        const avatarDiv = document.createElement("div");
        avatarDiv.className = "message-avatar";
        
        if (isUser) {
            avatarDiv.textContent = "You";
        } else {
            const avatarImg = document.createElement("img");
            avatarImg.src = "../../static/argo_app/images/wave.png";
            avatarImg.alt = "AI";
            avatarDiv.appendChild(avatarImg);
        }
        
        // Content
        const contentDiv = document.createElement("div");
        contentDiv.className = "message-content";
        
        if (isUser) {
            contentDiv.innerHTML = `<p>${this.escapeHtml(message)}</p>`;
        } else {
            contentDiv.innerHTML = this.formatBotResponse(message);
        }
        
        messageDiv.appendChild(avatarDiv);
        messageDiv.appendChild(contentDiv);
        this.messageElement.appendChild(messageDiv);
        this.messageElement.scrollTop = this.messageElement.scrollHeight;
    },

    formatBotResponse(message) {
        console.log("Original message:", message);
        let formatted = this.escapeHtml(message);
        
        // First, convert line breaks
        formatted = formatted.replace(/\n/g, '<br>');
        
        // Format SQL Query section - match the exact format from your Django view
        formatted = formatted.replace(
            /\*\*Generated Query:\*\*<br>`([^`]+)`/g,
            '<div class="response-section"><div class="section-title">🔍 Generated Query</div><div class="sql-query-container"><code>$1</code></div></div>'
        );
        
        // Format Summary section - match the exact format
        formatted = formatted.replace(
            /\*\*Summary:\*\*<br>([^<]+)(?=<br>\*\*Table|<br>---|$)/g,
            (match, summaryText) => {
                const bulletPoints = this.convertToBulletPoints(summaryText);
                return `<div class="response-section"><div class="section-title">📝 Summary</div>${bulletPoints}</div>`;
            }
        );
        
        // Format Table section - match the exact format
        formatted = formatted.replace(
            /\*\*Table \(Averages\):\*\*<br><br>([^]+?)(?=<br>---|$)/g,
            (match, tableContent) => {
                const tableHTML = this.createTableFromMarkdown(tableContent);
                return `<div class="response-section"><div class="section-title">📊 Data Table</div><div class="table-container">${tableHTML}</div></div>`;
            }
        );
        
        console.log("Formatted message:", formatted);
        return formatted;
    },

    convertToBulletPoints(summaryText) {
        // Clean the summary text and split into sentences
        const cleanText = summaryText.replace(/<br>/g, ' ').trim();
        
        // Split by periods but keep the sentences meaningful
        const sentences = cleanText.split(/\.(?:\s|$)/).filter(sentence => {
            return sentence.trim().length > 10; // Only keep meaningful sentences
        });
        
        if (sentences.length === 0) {
            // If no proper sentences found, just return the text as a paragraph
            return `<div class="summary-text">${cleanText}</div>`;
        }
        
        let bulletPoints = '<ul class="bullet-points">';
        sentences.forEach(sentence => {
            const trimmedSentence = sentence.trim();
            if (trimmedSentence) {
                bulletPoints += `<li>${trimmedSentence}.</li>`;
            }
        });
        bulletPoints += '</ul>';
        
        return bulletPoints;
    },

    createTableFromMarkdown(tableContent) {
        console.log("Table content:", tableContent);
        
        // Split by <br> tags to get rows
        const rows = tableContent.split('<br>').filter(row => row.trim().startsWith('|'));
        
        console.log("Table rows:", rows);
        
        if (rows.length < 2) return '<div class="summary-text">No table data found</div>';
        
        let tableHTML = '<table class="data-table">';
        
        // Header row (first row)
        const headerCells = rows[0].split('|').slice(1, -1); // Remove first and last empty cells
        tableHTML += '<thead><tr>';
        headerCells.forEach(cell => {
            tableHTML += `<th>${cell.trim()}</th>`;
        });
        tableHTML += '</tr></thead><tbody>';
        
        // Data rows (skip the separator row which is usually the second row with ---)
        for (let i = 2; i < rows.length; i++) {
            const cells = rows[i].split('|').slice(1, -1); // Remove first and last empty cells
            if (cells.length === headerCells.length) {
                tableHTML += '<tr>';
                cells.forEach(cell => {
                    tableHTML += `<td>${cell.trim()}</td>`;
                });
                tableHTML += '</tr>';
            }
        }
        
        tableHTML += '</tbody></table>';
        console.log("Generated table HTML:", tableHTML);
        return tableHTML;
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    async askQuery(query) {
        // Add user message
        this.updateStatus(query, true);
        
        // Add thinking message
        const thinkingMsg = this.addThinkingMessage();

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

            // Remove thinking message
            if (thinkingMsg.parentNode) {
                thinkingMsg.parentNode.removeChild(thinkingMsg);
            }

            if (data.reply) {
                this.updateStatus(data.reply, false);
            } else {
                this.updateStatus("⚠️ No response from chatbot.", false);
            }
        } catch (err) {
            console.error("Chatbot error:", err);
            // Remove thinking message
            if (thinkingMsg.parentNode) {
                thinkingMsg.parentNode.removeChild(thinkingMsg);
            }
            this.updateStatus("⚠️ Error contacting chatbot server.", false);
        }
    },

    addThinkingMessage() {
        const thinkingDiv = document.createElement("div");
        thinkingDiv.className = "message bot-message";
        thinkingDiv.innerHTML = `
            <div class="message-avatar">
            <img src
            </div>
            <div class="message-content">
                <p><span class="thinking-dots"><span></span><span></span><span></span></span></p>
            </div>
        `;
        this.messageElement.appendChild(thinkingDiv);
        this.messageElement.scrollTop = this.messageElement.scrollHeight;
        return thinkingDiv;
    },

    getCSRFToken() {
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        return match ? match[1] : "";
    }
};

// Keep your existing DOMContentLoaded handler
document.addEventListener("DOMContentLoaded", () => {
    if (window.FloatChatBot) {
        window.FloatChatBot.initialize();
    }
    
    // Your existing chatbot expansion logic
    const chatbotContainer = document.getElementById('chatbot-main-container');
    
    document.addEventListener('click', function(event) {
        const isClickInsideChatbot = chatbotContainer.contains(event.target);
        const isChatbotExpanded = chatbotContainer.classList.contains('expanded');
        
        if (!isChatbotExpanded && isClickInsideChatbot) {
            chatbotContainer.classList.add('expanded');
            return;
        }
        
        if (isChatbotExpanded && !isClickInsideChatbot) {
            chatbotContainer.classList.remove('expanded');
            return;
        }
        
        if (event.target.id === 'chatbot-close-btn') {
            chatbotContainer.classList.remove('expanded');
            return;
        }
    });
});