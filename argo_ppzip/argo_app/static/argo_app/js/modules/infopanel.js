// argo_app/static/argo_app/js/modules/infoPanel.js

window.FloatChatInfoPanel = {
    container: null,

    initialize() {
        this.container = document.getElementById('info-panel-container');
        this.clear();
        console.log('Info Panel Initialized with Event Delegation.');

        // This single event listener on the parent container will handle all button clicks inside it.
        this.container.addEventListener('click', (event) => {
            const button = event.target.closest('.details-action-btn');
            if (!button) return; // If the click wasn't on a button, do nothing.

            const floatId = FloatChatState.currentFloat ? FloatChatState.currentFloat.id : null;
            if (!floatId) return; // If no float is selected, do nothing.

            if (button.textContent.includes('Show Trajectory')) {
                console.log(`Event Captured: "Show Trajectory" clicked for float ${floatId}.`);
                
                // Call the map module to draw the path.
                if (window.FloatChatMap && typeof window.FloatChatMap.showTrajectory === 'function') {
                    window.FloatChatMap.showTrajectory(floatId);
                } else {
                    console.error("Critical Error: FloatChatMap.showTrajectory() is not available.");
                }
            }
        });
    },

    clear() {
        this.container.innerHTML = `<h3>Select a float on the map to see its details</h3>`;
    },

    update(float) {
        if (!float) {
            this.clear();
            return;
        }
        
        this.render(float);
    },

    render(float) {
        this.container.innerHTML = `
            <div class="float-details-panel">
                <h3>Float ${float.id} <span class="status-tag ${float.status}">${float.status}</span></h3>
                <div class="info-grid">
                    <div><p class="info-label">PROJECT</p><p class="info-value">${float.project}</p></div>
                    <div><p class="info-label">PI NAME</p><p class="info-value">${float.pi_name}</p></div>
                    <div><p class="info-label">DEPLOYMENT</p><p class="info-value">${float.deployment_date}</p></div>
                    <div><p class="info-label">CYCLE</p><p class="info-value">${float.cycle_number}</p></div>
                </div>
            </div>
            <div class="float-actions-panel">
                <button class="details-action-btn active">
                    <i class='bx bx-git-branch'></i> Show Trajectory
                </button>
                <button class="details-action-btn" onclick="FloatChatInfoPanel.downloadData('${float.id}', 'netcdf')">
                    <i class='bx bx-download'></i> Download NetCDF
                </button>
                <button class="details-action-btn" onclick="FloatChatInfoPanel.downloadData('${float.id}', 'csv')">
                    <i class='bx bx-file'></i> Download CSV
                </button>
            </div>
        `;
    },

    async downloadData(floatId, format) {
        try {
            const response = await fetch(`/api/float/${floatId}/download/?format=${format}`);
            if (!response.ok) throw new Error("Download failed");

            // Convert to blob and trigger download
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = `float_${floatId}.${format === 'netcdf' ? 'nc' : 'csv'}`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
        } catch (err) {
            console.error("Download error:", err);
            alert("⚠️ Could not download file.");
        }
    }
};
