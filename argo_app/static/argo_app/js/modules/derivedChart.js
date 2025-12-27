// derivedChart.js - FINAL CORRECTED VERSION
window.DerivedChart = {
    charts: {},
    currentData: null,

    initialize() {
        console.log('✅ DerivedChart initialized');
        this.bindEvents();
        this.bindTabEvents();
        this.syncWithFloatChatChart();
    },

    syncWithFloatChatChart() {
        if (window.FloatChatChart) {
            const originalUpdate = FloatChatChart.update;
            FloatChatChart.update = function(float) {
                originalUpdate.call(this, float);
                DerivedChart.update(float);
            };
            console.log('✅ DerivedChart synced with FloatChatChart');
        }
    },

    bindEvents() {
        document.addEventListener('click', (e) => {
            if (e.target.id === 'export-derived-data') {
                this.exportToCSV();
            }
        });
        document.addEventListener('change', (e) => {
            if (e.target.id === 'derived-cycle-selector' && this.currentData) {
                const floatId = this.currentData.float_id;
                const cycleNumber = e.target.value;
                this.handleCycleChange(floatId, cycleNumber);
            }
        });
    },

    bindTabEvents() {
        const tabButtons = document.querySelectorAll('.tab-button');
        tabButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                const tabId = e.target.getAttribute('data-tab');
                tabButtons.forEach(btn => btn.classList.remove('active'));
                e.target.classList.add('active');
                const tabContents = document.querySelectorAll('.tab-content');
                tabContents.forEach(content => content.classList.remove('active'));
                document.getElementById(`${tabId}Tab`).classList.add('active');

                setTimeout(() => {
                    const chartId = `${tabId}Chart`;
                    if (this.charts[chartId] && this.charts[chartId].resize) {
                        this.charts[chartId].resize();
                    }
                }, 50); // A small delay is reliable
            });
        });
    },

    async update(float, cycle = null) {
        if (!float?.id) {
            this.showNoDataMessage();
            return;
        }
        try {
            this.showLoading(true);
            const url = cycle ? `/api/float/${float.id}/derived/?cycle=${cycle}` : `/api/float/${float.id}/derived/`;
            const response = await fetch(url);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const data = await response.json();
            if (data.error) throw new Error(data.error);

            this.currentData = data;
            this.renderAll(data.derived);
            this.updateCycleSelector(data.available_cycles || [data.cycle], data.cycle);
        } catch (error) {
            console.error('Error in DerivedChart.update:', error);
            this.showError('Failed to load derived data: ' + error.message);
            this.renderAll(null); // Clear panels on error
        } finally {
            this.showLoading(false);
        }
    },

    renderAll(derivedData) {
        this.destroyCharts();
        
        const hasData = derivedData && derivedData.depth && derivedData.depth.length > 0;

        if (!hasData) {
            this.showNoDataMessage();
            return;
        }

        // Data is valid, so render everything
        this.renderCharts(derivedData);
        this.renderDataTable(derivedData);
        this.renderAverages(derivedData.averages || {});
    },
    
    // FIX: Recreates canvases if they were deleted by a previous "No Data" message.
    recreateCanvas(tabId, chartId) {
        const container = document.getElementById(tabId);
        if (container && !container.querySelector('canvas')) {
            container.innerHTML = `<canvas id="${chartId}"></canvas>`;
        }
        return document.getElementById(chartId);
    },
    
    renderCharts(derivedData) {
        this.renderTSDiagram(derivedData.ts_diagram || []);
        this.renderProfileChart('densityProfile', derivedData.depth, derivedData.density_profile, 'Density Profile', 'rgba(255, 99, 132, 0.8)', 'kg/m³');
        this.renderProfileChart('soundSpeed', derivedData.depth, derivedData.sound_speed, 'Sound Speed', 'rgba(54, 162, 235, 0.8)', 'm/s');
        this.renderProfileChart('freezingPoint', derivedData.depth, derivedData.freezing_point, 'Freezing Point', 'rgba(153, 102, 255, 0.8)', '°C');
        this.renderProfileChart('dynamicHeight', derivedData.depth, derivedData.dynamic_height, 'Dynamic Height', 'rgba(75, 192, 192, 0.8)', 'm');
        this.renderProfileChart('buoyancy', derivedData.depth, derivedData.buoyancy_frequency, 'Buoyancy Frequency', 'rgba(255, 206, 86, 0.8)', 's⁻¹');
        this.renderProfileChart('spice', derivedData.depth, derivedData.spice, 'Spice', 'rgba(255, 159, 64, 0.8)', '');
        
        // After rendering, ensure the currently visible chart is sized correctly.
        const activeTab = document.querySelector('.tab-button.active');
        if (activeTab) {
           setTimeout(() => activeTab.click(), 50);
        }
    },

    renderTSDiagram(tsData) {
        const canvas = this.recreateCanvas('tsDiagramTab', 'tsDiagramChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        if (tsData.length === 0) {
            this.showNoDataMessageForTab('tsDiagramTab');
            return;
        }

        this.charts.tsDiagramChart = new Chart(ctx, {
            type: 'scatter',
            data: { datasets: [{ label: 'T-S Points', data: tsData.map(p => ({ x: p.sal, y: p.temp })), backgroundColor: 'rgba(54, 162, 235, 0.6)' }] },
            options: { responsive: true, maintainAspectRatio: false, scales: { x: { title: { display: true, text: 'Salinity (PSU)' } }, y: { title: { display: true, text: 'Temperature (°C)' } } } }
        });
    },

    renderProfileChart(tabName, depthData, paramData, label, color, unit) {
        const tabId = `${tabName}Tab`;
        const chartId = `${tabName}Chart`;
        const canvas = this.recreateCanvas(tabId, chartId);
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        if (!paramData || paramData.length === 0) {
            this.showNoDataMessageForTab(tabId);
            return;
        }

        const dataPoints = paramData.map((val, i) => ({ x: val, y: depthData[i] })).filter(p => p.x !== null && p.y !== null);

        this.charts[chartId] = new Chart(ctx, {
            type: 'line',
            data: { datasets: [{ label: `${label} (${unit})`, data: dataPoints, borderColor: color, tension: 0.1 }] },
            options: { responsive: true, maintainAspectRatio: false, scales: { x: { title: { display: true, text: `${label} (${unit})` } }, y: { reverse: true, title: { display: true, text: 'Depth (m)' } } } }
        });
    },

    // And so on for all your other functions (renderDataTable, exportToCSV, etc.)...
    // The following are helper functions and the rest of your original, correct code.
    
    showNoDataMessage() {
        this.destroyCharts();
        this.showNoDataMessageForTab('tsDiagramTab');
        this.showNoDataMessageForTab('densityProfileTab');
        this.showNoDataMessageForTab('soundSpeedTab');
        this.showNoDataMessageForTab('freezingPointTab');
        this.showNoDataMessageForTab('dynamicHeightTab');
        this.showNoDataMessageForTab('buoyancyTab');
        this.showNoDataMessageForTab('spiceTab');
        this.showNoDataMessageForTab('averagesTab');
        this.showNoDataMessageForTab('dataTableTab');
    },

    showNoDataMessageForTab(tabId) {
        const container = document.getElementById(tabId);
        if (container) {
            container.innerHTML = '<div style="display:flex; align-items:center; justify-content:center; height:100%; color:#666;">No derived data available for this cycle.</div>';
        }
    },

    renderAverages(averages) {
        const container = document.getElementById('averagesTab');
        if (!container) return;
        if (!averages || Object.keys(averages).length === 0) {
             this.showNoDataMessageForTab('averagesTab');
             return;
        }
        container.innerHTML = `<div class="averages-grid"><div class="average-card"><div class="average-value">${averages.avg_temp?.toFixed(2) || 'N/A'}</div><div class="average-label">Avg Temp (°C)</div></div><div class="average-card"><div class="average-value">${averages.avg_sal?.toFixed(2) || 'N/A'}</div><div class="average-label">Avg Salinity (PSU)</div></div></div>`;
    },

    renderDataTable(derivedData) {
        const container = document.getElementById('dataTableTab');
        if (!container) return;
        // Recreate table structure if it was wiped
        container.innerHTML = `<div id="derivedDataTable" style="overflow-x: auto;"><h4>Data Table (<span id="derivedDataCount">0 records</span>)</h4><table style="width: 100%; border-collapse: collapse;"><thead><tr><th>Depth (m)</th><th>Temp (°C)</th><th>Salinity (PSU)</th><th>Density (kg/m³)</th><th>Sound Speed (m/s)</th><th>Freezing Pt (°C)</th><th>Dyn. Height (m)</th><th>Buoyancy (s⁻¹)</th><th>Spice</th></tr></thead><tbody id="derivedTableBody"></tbody></table></div>`;
        
        const tableBody = document.getElementById('derivedTableBody');
        const depthData = derivedData.depth || [];

        if (depthData.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="9" style="text-align: center; padding: 20px;">No data available</td></tr>';
            return;
        }

        let tableHTML = '';
        depthData.forEach((depth, index) => {
            tableHTML += `<tr>
                <td>${depth?.toFixed(1) || 'N/A'}</td>
                <td>${derivedData.ts_diagram?.[index]?.temp?.toFixed(2) || 'N/A'}</td>
                <td>${derivedData.ts_diagram?.[index]?.sal?.toFixed(2) || 'N/A'}</td>
                <td>${derivedData.density_profile?.[index]?.toFixed(2) || 'N/A'}</td>
                <td>${derivedData.sound_speed?.[index]?.toFixed(2) || 'N/A'}</td>
                <td>${derivedData.freezing_point?.[index]?.toFixed(3) || 'N/A'}</td>
                <td>${derivedData.dynamic_height?.[index]?.toFixed(3) || 'N/A'}</td>
                <td>${derivedData.buoyancy_frequency?.[index]?.toExponential(2) || 'N/A'}</td>
                <td>${derivedData.spice?.[index]?.toFixed(3) || 'N/A'}</td>
            </tr>`;
        });
        tableBody.innerHTML = tableHTML;

        document.getElementById('derivedDataCount').textContent = `${depthData.length} records`;
    },

    updateCycleSelector(availableCycles, currentCycle) {
        const selector = document.getElementById('derived-cycle-selector');
        if (!selector) return;
        selector.innerHTML = availableCycles.map(cycle => 
            `<option value="${cycle}" ${cycle == currentCycle ? 'selected' : ''}>Cycle ${cycle}</option>`
        ).join('');
        selector.style.display = availableCycles.length > 1 ? 'block' : 'none';
    },

    async handleCycleChange(floatId, cycleNumber) {
        await this.update({ id: floatId }, cycleNumber);
    },

    exportToCSV() { /* ... your existing export function ... */ },
    destroyCharts() {
        Object.values(this.charts).forEach(chart => chart && chart.destroy());
        this.charts = {};
    },
    showLoading(show) { /* ... your existing showLoading function ... */ },
    showError(message) { /* ... your existing showError function ... */ }
};

document.addEventListener('DOMContentLoaded', () => {
    DerivedChart.initialize();
    console.log('🚀 DerivedChart loaded and ready');
});