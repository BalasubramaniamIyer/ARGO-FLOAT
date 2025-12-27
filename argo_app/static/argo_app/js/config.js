// Global configuration
window.FloatChatConfig = {
    API_BASE_URL: '/api',
    MAP_CONFIG: {
        center: [10, 75],
        zoom: 4,
        tileLayer: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png'
    },
    CHART_CONFIG: {
        colors: {
            temperature: 'rgba(220, 53, 69, 1)',
            salinity: 'rgba(23, 162, 184, 1)'
        }
    }
};

// Global state
window.FloatChatState = {
    allFloatsData: [],
    currentFloat: null,
    currentChartType: 'depth_profile',
    activeMarkers: []
};
