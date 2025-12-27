// Main application orchestrator
class FloatChatApp {
    constructor() {
        this.isInitialized = false;
    }

    async initialize() {
        try {
            console.log('Initializing FloatChat Dashboard...');
            
            // Initialize all modules
            FloatChatMap.initialize();
            FloatChatChart.initialize();
            FloatChatSidebar.initialize();
            FloatChatInfoPanel.initialize();
            FloatChatBot.initialize();
            
            // Initialize BGC chart
            if (typeof BgcFloatChart !== 'undefined') {
                BgcFloatChart.initialize();
            }
            
            // Load initial data
            FloatChatBot.updateStatus('Loading ARGO data from database...');
            
            const data = await FloatChatAPI.fetchDashboardData();
            
            if (!data || !data.floats || data.floats.length === 0) {
                throw new Error('No float data found');
            }
            
            // Store data globally
            FloatChatState.allFloatsData = data.floats;
            
            // Update UI components
            FloatChatSidebar.updateKPIs(data.kpis);
            FloatChatSidebar.populateFilters(data.floats);
            FloatChatMap.drawMarkers(data.floats);
            
            // Select first float by default
            if (data.floats.length > 0) {
                const initialFloat = data.floats[0];
                await this.handleFloatSelection(initialFloat);
            }
            
            FloatChatBot.updateStatus('Welcome! Click a float on the map to see its data.');
            this.isInitialized = true;
            
            console.log('FloatChat Dashboard initialized successfully');
            
        } catch (error) {
            console.error('Failed to initialize FloatChat Dashboard:', error);
            FloatChatBot.updateStatus('Error loading ARGO data. Please refresh the page or contact support.');
        }
    }

    async handleFloatSelection(float) {
        if (!float) return;
        
        console.log('Selected float:', float.id, 'Type:', float.float_type);
        
        // Update global state
        FloatChatState.currentFloat = float;
        
        // Update info panel
        await FloatChatInfoPanel.update(float);
        
        // Update core chart
        await FloatChatChart.update(float);
        
        // Handle BGC chart
        await this.handleBgcChart(float);
    }

    async handleBgcChart(float) {
        const bgcChartContainer = document.querySelector('.bgc-chart');
        
        if (!bgcChartContainer) {
            console.log('BGC chart container not found in DOM');
            return;
        }

        const isBgcFloat = float && float.float_type === 'BGC ARGO';
        
        if (isBgcFloat && typeof BgcFloatChart !== 'undefined') {
            // Show and update BGC chart
            bgcChartContainer.style.display = 'block';
            await BgcFloatChart.update(float);
            console.log('BGC chart updated for float:', float.id);
        } else {
            // Hide BGC chart
            bgcChartContainer.style.display = 'none';
            if (typeof BgcFloatChart !== 'undefined') {
                BgcFloatChart.showWaitingMessage();
            }
        }
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const app = new FloatChatApp();
    app.initialize();
});

// JavaScript to handle Chatbot click and expansion

// Example JavaScript for making the circle expandable

document.addEventListener('DOMContentLoaded', function() {
    const chatbotContainer = document.getElementById('chatbot-main-container');
    
    // This single event listener manages all click interactions for the chatbot.
    document.addEventListener('click', function(event) {
        
        const isClickInsideChatbot = chatbotContainer.contains(event.target);
        const isChatbotExpanded = chatbotContainer.classList.contains('expanded');
        
        // CASE 1: The chatbot is collapsed, and the user clicks the icon to open it.
        // We check isClickInsideChatbot to identify the icon click.
        if (!isChatbotExpanded && isClickInsideChatbot) {
            chatbotContainer.classList.add('expanded');
            return; // Stop further processing
        }
        
        // CASE 2: The chatbot is expanded, and the user clicks OUTSIDE of it to close it.
        if (isChatbotExpanded && !isClickInsideChatbot) {
            chatbotContainer.classList.remove('expanded');
            return; // Stop further processing
        }
        
        // CASE 3: The user clicks the 'X' button to close it.
        // We identify the button by its ID.
        if (event.target.id === 'chatbot-close-btn') {
            chatbotContainer.classList.remove('expanded');
            return; // Stop further processing
        }
        
        // If none of the above cases are met, it means the user is clicking
        // inside the already expanded chatbot (e.g., typing or clicking a button).
        // In this scenario, we do nothing.

    });
});

// Make float selection handler globally accessible
window.handleFloatSelection = async function(float) {
    const app = new FloatChatApp();
    await app.handleFloatSelection(float);
};
