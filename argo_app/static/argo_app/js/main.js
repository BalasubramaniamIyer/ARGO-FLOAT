// main.js

// Create a global app instance
let floatChatAppInstance = null;

class FloatChatApp {
    constructor() {
        this.isInitialized = false;
    }

    async initialize() {
        try {
            console.log('Initializing FloatChat Dashboard...');
            
            FloatChatMap.initialize();
            FloatChatChart.initialize();
            FloatChatSidebar.initialize();
            FloatChatInfoPanel.initialize();
            // Explicitly initialize DerivedChart here to ensure timing
            if (typeof DerivedChart !== 'undefined') {
                DerivedChart.initialize();
                console.log('DerivedChart initialized in main.js');
            } else {
                console.warn('DerivedChart not found during init');
            }
            if (typeof BgcFloatChart !== 'undefined') {
                BgcFloatChart.initialize();
            }
            
            FloatChatBot.updateStatus('Loading ARGO data from database...');
            const data = await FloatChatAPI.fetchDashboardData();
            
            if (!data || !data.floats || data.floats.length === 0) {
                throw new Error('No float data found');
            }
            
            FloatChatState.allFloatsData = data.floats;
            FloatChatSidebar.updateKPIs(data.kpis);
            FloatChatSidebar.populateFilters(data.floats);
            FloatChatMap.drawMarkers(data.floats);
            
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

        FloatChatState.currentFloat = float;

        await FloatChatInfoPanel.update(float);
        await FloatChatChart.update(float);

        if (typeof DerivedChart !== 'undefined') {
            console.log('Updating DerivedChart for float:', float.id);
            await DerivedChart.update(float);
        } else {
            console.warn('DerivedChart is not defined during selection');
        }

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
            bgcChartContainer.style.display = 'block';
            await BgcFloatChart.update(float);
            console.log('BGC chart updated for float:', float.id);
        } else {
            bgcChartContainer.style.display = 'none';
            if (typeof BgcFloatChart !== 'undefined') {
                BgcFloatChart.showWaitingMessage();
            }
        }
    }
}

window.handleFloatSelection = async function(float) {
    if (!floatChatAppInstance) {
        floatChatAppInstance = new FloatChatApp();
    }
    await floatChatAppInstance.handleFloatSelection(float);
};

document.addEventListener('DOMContentLoaded', () => {
    if (!floatChatAppInstance) {
        floatChatAppInstance = new FloatChatApp();
    }
    floatChatAppInstance.initialize();
});
