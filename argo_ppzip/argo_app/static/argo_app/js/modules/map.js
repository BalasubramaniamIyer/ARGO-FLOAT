// argo_app/static/argo_app/js/modules/map.js

window.FloatChatMap = {
    map: null,
    trajectoryLayer: null,
    trajectoryMarkers: null,

    initialize() {
        this.map = L.map('map-container').setView([10, 75], 4);
        L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', { 
            attribution: '&copy; CARTO' 
        }).addTo(this.map);
        this.trajectoryMarkers = L.layerGroup().addTo(this.map);
        console.log('Map Initialized.');
    },

    clearMarkers() {
        if (FloatChatState.activeMarkers) {
            FloatChatState.activeMarkers.forEach(marker => this.map.removeLayer(marker));
        }
        FloatChatState.activeMarkers = [];
    },

 drawMarkers(floatsData) {
    this.clearMarkers();

    floatsData.forEach(float => {
        const isBGC = float.float_type && float.float_type.toUpperCase().includes('BGC');
        const color = isBGC ? '#28A745' : '#007BFF';

        const iconSvg = `
            <svg width="30" height="30" viewBox="0 0 30 30" xmlns="http://www.w3.org/2000/svg">
                <circle cx="15" cy="15" r="14" fill="${color}" stroke="#FFFFFF" stroke-width="2"/>
                <circle cx="15" cy="15" r="8" fill="#FFFFFF"/>
            </svg>
        `;

        const customMarkerIcon = L.icon({
            iconUrl: 'data:image/svg+xml;base64,' + btoa(iconSvg),
            iconSize: [30, 30],
            iconAnchor: [15, 15],
            popupAnchor: [0, -15]
        });

        const marker = L.marker(float.location, { icon: customMarkerIcon }).addTo(this.map);

        // add tooltip and click handlers
        marker.bindTooltip(`Float ${float.id} - ${float.status}`);

        // when marker element is added to DOM, attach hover/select classes
        marker.on('add', () => {
            const el = marker.getElement && marker.getElement();
            if (!el) return;
            // mark base state
            el.classList.add('marker-base');
            // hover effects
            el.addEventListener('mouseover', () => el.classList.add('scale-up'));
            el.addEventListener('mouseout',  () => el.classList.remove('scale-up'));
            // map click selection visual
            el.addEventListener('click', () => {
                el.classList.add('selected');
                // keep selected state briefly for clarity
                setTimeout(() => el.classList.remove('selected'), 600);
            });
        });

        marker.on('click', () => {
            FloatChatState.currentFloat = float;
            FloatChatInfoPanel.update(float);
            FloatChatChart.update(float);
        });
        FloatChatState.activeMarkers.push(marker);
    });
},


    clearTrajectory() {
        if (this.trajectoryLayer) {
            this.map.removeLayer(this.trajectoryLayer);
            this.trajectoryLayer = null;
        }
        if (this.trajectoryMarkers) {
            this.trajectoryMarkers.clearLayers();
        }
    },

    async showTrajectory(floatId) {
        this.clearTrajectory();
        console.log(`Fetching trajectory for float ${floatId}...`);

        try {
            const data = await FloatChatAPI.fetchFloatTrajectory(floatId);
            const trajectory = data.trajectory;

            if (!trajectory || trajectory.length === 0) {
                alert(`No trajectory data found for float ${floatId}.`);
                return;
            }
            
            const latlngs = trajectory.map(point => [point.lat, point.lng]);
            
            this.trajectoryLayer = L.polyline(latlngs, {
                color: '#e63946',
                weight: 3
            }).addTo(this.map);

            trajectory.forEach(point => {
                L.circleMarker([point.lat, point.lng], {
                    radius: 3,
                    color: '#1d3557',
                    fillOpacity: 0.8
                }).bindPopup(`<b>Cycle:</b> ${point.cycle}<br><b>Date:</b> ${point.date}`)
                  .addTo(this.trajectoryMarkers);
            });
            
            this.map.fitBounds(this.trajectoryLayer.getBounds());
            console.log(`Trajectory for float ${floatId} drawn successfully.`);

        } catch (error) {
            console.error('Error in showTrajectory:', error);
            alert('Could not load trajectory. Check the console for more details.');
        }
    }
};
