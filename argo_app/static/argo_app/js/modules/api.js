// API module for all server communications
window.FloatChatAPI = {
    async fetchDashboardData() {
        try {
            const response = await fetch('/api/dashboard/');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error('Error fetching dashboard data:', error);
            throw error;
        }
    },

    async fetchFloatProfile(floatId, cycle = null) {
        try {
            let url = `/api/float/${floatId}/profile/`;
            if (cycle && cycle !== 'latest') {
                url += `?cycle=${cycle}`;
            }
            const response = await fetch(url);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error('Error fetching float profile:', error);
            throw error;
        }
    },

    async fetchFloatDetails(floatId) {
        try {
            const response = await fetch(`/api/float/${floatId}/details/`);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error('Error fetching float details:', error);
            throw error;
        }
    },
// api.js — ADD this function at the end of FloatChatAPI
async fetchBgcProfile(floatId, cycle = null) {
  try {
    let url = `/api/float/${floatId}/bgc-profile/`;
    if (cycle && cycle !== 'latest') {
      url += `?cycle=${cycle}`;
    }
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } catch (error) {
    console.error('Error fetching BGC profile:', error);
    throw error;
  }
},

    async fetchFloatTrajectory(floatId) {
    try {
        const response = await fetch(`/api/float/${floatId}/trajectory/`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching float trajectory:', error);
        throw error;
    }
}
,
    // Add to your FloatChatAPI object in api.js
async fetchDerivedData(floatId, cycle = null) {
    try {
        let url = `/api/float/${floatId}/derived-data/`;
        if (cycle && cycle !== 'latest') {
            url += `?cycle=${cycle}`;
        }
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching derived data:', error);
        throw error;
    }
}

};


