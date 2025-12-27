// Sidebar module for KPIs and filters
window.FloatChatSidebar = {
    elements: {},

    initialize() {
        this.elements = {
            activeFloats: document.getElementById('sb-active-floats'),
            totalProfiles: document.getElementById('sb-total-profiles'),
            measurements: document.getElementById('sb-measurements'),
            bgcFloats: document.getElementById('sb-bgc-floats'),
            floatTypeSelect: document.getElementById('float-type'),
            activityLevelSelect: document.getElementById('activity-level'),
            applyFiltersBtn: document.querySelector('.apply-filters-btn')
        };

        this.elements.applyFiltersBtn.addEventListener('click', () => this.applyFilters());
        console.log('Sidebar initialized');
    },

    updateKPIs(kpis) {
        this.elements.activeFloats.textContent = kpis.active_floats;
        this.elements.totalProfiles.textContent = kpis.total_profiles.toLocaleString();
        this.elements.measurements.textContent = kpis.measurements.toLocaleString();
        this.elements.bgcFloats.textContent = kpis.bgc_floats;
    },

    populateFilters(floatsData) {
        // Float types
        const floatTypes = ['All Types', ...new Set(floatsData.map(f => f.float_type))];
        this.elements.floatTypeSelect.innerHTML = '';
        floatTypes.forEach(type => {
            const option = document.createElement('option');
            option.textContent = type;
            option.value = type;
            this.elements.floatTypeSelect.appendChild(option);
        });

        // Activity levels
        const activityLevels = ['All Activity', ...new Set(floatsData.map(f => f.status))];
        this.elements.activityLevelSelect.innerHTML = '';
        activityLevels.forEach(status => {
            const option = document.createElement('option');
            option.textContent = status;
            option.value = status;
            this.elements.activityLevelSelect.appendChild(option);
        });
    },

    applyFilters() {
        const selectedFloatType = this.elements.floatTypeSelect.value;
        const selectedActivityLevel = this.elements.activityLevelSelect.value;

        let filteredFloats = FloatChatState.allFloatsData.slice();

        if (selectedFloatType !== 'All Types') {
            filteredFloats = filteredFloats.filter(f => f.float_type === selectedFloatType);
        }

        if (selectedActivityLevel !== 'All Activity') {
            filteredFloats = filteredFloats.filter(f => f.status === selectedActivityLevel);
        }

        FloatChatMap.drawMarkers(filteredFloats);
        
        // Update KPIs for filtered data
        const filteredKPIs = {
            active_floats: filteredFloats.filter(f => f.status === 'Active').length,
            total_profiles: filteredFloats.reduce((sum, f) => sum + f.cycle_number, 0),
            measurements: filteredFloats.length * 100,  // Approximate
            bgc_floats: filteredFloats.filter(f => f.float_type === 'BGC ARGO').length
        };
        
        this.updateKPIs(filteredKPIs);
        
        // Clear selection
        FloatChatState.currentFloat = null;
        FloatChatInfoPanel.clear();
        FloatChatChart.showWaitingMessage();
    }
};
