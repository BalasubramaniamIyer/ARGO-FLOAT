// Chart module - ONLY real database data with cycle selection
window.FloatChatChart = {
    chart: null,
    canvas: null,
    titleElement: null,
    loadingOverlay: null,
    cycleSelector: null,
    currentFloatId: null,
    currentCycle: null,

    initialize() {
        this.canvas = document.getElementById('profileChart');
        this.titleElement = document.getElementById('chart-title');
        this.loadingOverlay = document.getElementById('loading-overlay');
        this.bgcCanvas = document.getElementById('bgcChart');
        // Create cycle selector

        
        this.createCycleSelector();
        
        console.log('Chart module initialized');
        this.showWaitingMessage();
    },

    createCycleSelector() {
        // Add cycle selector to chart header
        const chartHeader = document.querySelector('.chart-header');
        this.cycleSelector = document.createElement('select');
        this.cycleSelector.className = 'cycle-selector';
        this.cycleSelector.innerHTML = '<option value="">Loading cycles...</option>';
        this.cycleSelector.style.display = 'none';
        this.cycleSelector.addEventListener('change', (e) => {
            this.onCycleChange(e.target.value);
        });
        
        const selectorContainer = document.createElement('div');
        selectorContainer.className = 'cycle-selector-container';
        selectorContainer.innerHTML = '<label for="cycle-selector">Cycle:</label>';
        selectorContainer.appendChild(this.cycleSelector);
        
        chartHeader.appendChild(selectorContainer);
    },

    showWaitingMessage() {
        this.titleElement.textContent = 'Select a float on the map to view its real database profile';
        this.cycleSelector.style.display = 'none';
        if (this.chart) {
            this.chart.destroy();
        }
        this.hideLoading();
    },

    showLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.classList.remove('hidden');
        }
    },

    hideLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.classList.add('hidden');
        }
    },

    async update(float) {
        if (!float) {
            this.showWaitingMessage();
            return;
        }
        
        this.currentFloatId = float.id;
        console.log('Updating chart for float:', float.id);
        this.showLoading();
        
        try {
            const response = await fetch(`/api/float/${float.id}/profile/`);
            const profileData = await response.json();
            
            if (response.ok && !profileData.error) {
                console.log('Got profile data:', profileData);
                this.updateCycleSelector(profileData.available_cycles, profileData.current_cycle);
                this.renderRealChart(float.id, profileData);
            } else {
                console.error('API returned error:', profileData.error || 'Unknown error');
                this.titleElement.textContent = `Float ${float.id} - ${profileData.error || 'Error Loading Data'}`;
                this.hideLoading();
            }
        } catch (error) {
            console.error('Fetch error:', error);
            this.titleElement.textContent = `Float ${float.id} - Network Error Loading Data`;
            this.hideLoading();
        }
    },

    updateCycleSelector(availableCycles, currentCycle) {
        if (!availableCycles || availableCycles.length === 0) {
            this.cycleSelector.innerHTML = '<option value="">No cycles available</option>';
            this.cycleSelector.style.display = 'none';
            return;
        }
        
        this.cycleSelector.innerHTML = '';
        availableCycles.forEach(cycle => {
            const option = document.createElement('option');
            option.value = cycle;
            option.textContent = `Cycle ${cycle}`;
            option.selected = cycle === currentCycle;
            this.cycleSelector.appendChild(option);
        });
        
        this.cycleSelector.style.display = 'inline-block';
        this.currentCycle = currentCycle;
    },

    async onCycleChange(cycleNumber) {
        if (!cycleNumber || !this.currentFloatId) return;
        
        this.showLoading();
        console.log(`Changing to cycle ${cycleNumber} for float ${this.currentFloatId}`);
        
        try {
            const response = await fetch(`/api/float/${this.currentFloatId}/profile/?cycle=${cycleNumber}`);
            const profileData = await response.json();
            
            if (response.ok && !profileData.error) {
                this.renderRealChart(this.currentFloatId, profileData);
            } else {
                console.error('Error loading cycle data:', profileData.error);
                this.hideLoading();
            }
        } catch (error) {
            console.error('Error changing cycle:', error);
            this.hideLoading();
        }
    },


    renderBGCChart(floatId, profileData) {
    // prefer bgc_profile (backend) or depth_profile.bgc if older
    const bgc = profileData.bgc_profile || profileData.depth_profile.bgc;
    const pres = profileData.depth_profile && profileData.depth_profile.labels;
    if (!bgc || !pres || pres.length === 0) {
        // hide or clear chart if no BGC data
        if (this.bgcChart) { this.bgcChart.destroy(); this.bgcChart = null; }
        this.bgcCanvas.style.display = 'none';
        return;
    }

    // Show canvas
    this.bgcCanvas.style.display = 'block';

    // compute max pressure to align x-axis
    const validPres = pres.filter(p => p !== null && !isNaN(p));
    const maxPressure = validPres.length ? Math.max(...validPres) : 0;

    // helper to build {x,y} points aligned to pressure labels
    const makePoints = (arr) => {
        if (!arr) return [];
        return pres.map((p, i) => {
            const y = (arr[i] === undefined || arr[i] === null) ? null : parseFloat(arr[i]);
            return { x: p, y: y };
        });
    };

    // Build datasets - only include datasets which have at least one non-null value
    const datasets = [];
    const addDatasetIfHasData = (arr, label, axisId, opts = {}) => {
        if (!arr) return;
        const has = arr.some(v => v !== null && v !== undefined);
        if (!has) return;
        datasets.push(Object.assign({
            label: label,
            data: makePoints(arr),
            borderWidth: 2,
            pointRadius: 1,
            tension: 0.3,
            spanGaps: true,
            yAxisID: axisId
        }, opts));
    };

    // common choices — tune labels/units to match your BGC metadata
    addDatasetIfHasData(bgc.chla, 'Chlorophyll-a (µg L⁻¹)', 'chlaAxis', { borderColor: 'rgba(75, 192, 192, 1)', backgroundColor: 'rgba(75, 192, 192, 0.08)' });
    addDatasetIfHasData(bgc.bbp700, 'bbp700 (m⁻1)', 'bbpAxis', { borderColor: 'rgba(153, 102, 255, 1)', backgroundColor: 'rgba(153, 102, 255, 0.08)' });
    addDatasetIfHasData(bgc.doxy, 'DOXY (µmol/kg)', 'doxyAxis', { borderColor: 'rgba(255, 159, 64, 1)', backgroundColor: 'rgba(255, 159, 64, 0.08)' });
    addDatasetIfHasData(bgc.nitrate, 'Nitrate (µmol/L)', 'nitrateAxis', { borderColor: 'rgba(54, 162, 235, 1)', backgroundColor: 'rgba(54, 162, 235, 0.08)' });
    addDatasetIfHasData(bgc.cdom, 'CDOM', 'cdomAxis', { borderColor: 'rgba(201, 203, 207, 1)', backgroundColor: 'rgba(201, 203, 207, 0.08)' });
    addDatasetIfHasData(bgc.ph, 'pH (total)', 'phAxis', { borderColor: 'rgba(220, 53, 69, 1)', backgroundColor: 'rgba(220, 53, 69, 0.08)' });

    // destroy existing chart if exists
    if (this.bgcChart) this.bgcChart.destroy();

    const ctx = this.bgcCanvas.getContext('2d');
    this.bgcChart = new Chart(ctx, {
        type: 'line',
        data: { datasets: datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top' },
                tooltip: { mode: 'index', intersect: false }
            },
            scales: {
                x: {
                    type: 'linear',
                    title: { display: true, text: 'Pressure (dbar)' },
                    min: 0,
                    max: Math.ceil(maxPressure / 100) * 100,
                    ticks: {
                        callback: function(value) {
                            if (value % 100 === 0) return value + ' dbar';
                            return null;
                        }
                    }
                },
                // define multiple y axes (only shown if a dataset references them)
                chlaAxis: { display: true, position: 'left', title: { display: true, text: 'Chlorophyll-a' } },
                bbpAxis: { display: true, position: 'right', title: { display: true, text: 'bbp700' }, grid: { drawOnChartArea: false } },
                doxyAxis: { display: true, position: 'right', title: { display: true, text: 'DOXY' }, grid: { drawOnChartArea: false }, offset: true },
                nitrateAxis: { display: false, position: 'right', title: { display: true, text: 'Nitrate' }, grid: { drawOnChartArea: false }, offset: true },
                cdomAxis: { display: false, position: 'left', title: { display: true, text: 'CDOM' } },
                phAxis: { display: false, position: 'left', title: { display: true, text: 'pH' } }
            }
        }
    });
},
renderRealChart(floatId, profileData) {
    const data = profileData.depth_profile;
    
    if (!data || !data.labels || data.labels.length === 0) {
        this.titleElement.textContent = `Float ${floatId} - No Profile Data Available`;
        this.hideLoading();
        return;
    }
    
    const ctx = this.canvas.getContext('2d');
    
    if (this.chart) this.chart.destroy();
    
    // Filter out null values and get valid pressure data
    const validLabels = data.labels.filter(label => label !== null);
    const maxPressure = Math.max(...validLabels);
    
    this.chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [
                {
                    label: 'Temperature (°C)',
                    data: data.temperature,
                    borderColor: 'rgba(220, 53, 69, 1)',
                    backgroundColor: 'rgba(220, 53, 69, 0.1)',
                    borderWidth: 2,
                    pointRadius: 1,
                    tension: 0.4,
                    yAxisID: 'temperatureAxis',
                    spanGaps: true
                },
                {
                    label: 'Salinity (PSU)',
                    data: data.salinity,
                    borderColor: 'rgba(23, 162, 184, 1)',
                    backgroundColor: 'rgba(23, 162, 184, 0.1)',
                    borderWidth: 2,
                    pointRadius: 1,
                    tension: 0.4,
                    yAxisID: 'salinityAxis',
                    spanGaps: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        boxWidth: 12,
                        padding: 10,
                        font: {
                            size: 11
                        }
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        title: function(context) {
                            return `Pressure: ${context[0].label} dbar`;
                        },
                        label: function(context) {
                            const label = context.dataset.label || '';
                            const value = context.parsed.y;
                            if (value === null || value === undefined) {
                                return `${label}: No data`;
                            }
                            return `${label}: ${parseFloat(value).toFixed(2)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    type: 'linear',
                    title: {
                        display: true,
                        text: 'Pressure (dbar)',
                        font: { size: 12, weight: 'bold' }
                    },
                    min: 0,
                    max: Math.ceil(maxPressure / 100) * 100,
                    ticks: {
                        // Use auto ticks instead of stepSize for better distribution
                        autoSkip: true,
                        maxTicksLimit: 10,
                        font: {
                            size: 10
                        },
                        callback: function(value) {
                            // Only show integer values
                            if (value % 100 === 0) {
                                return value + ' dbar';
                            }
                            return null; // Hide intermediate ticks
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.1)',
                    }
                },
                temperatureAxis: {
                    type: 'linear',
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Temperature (°C)',
                        color: 'rgba(220, 53, 69, 1)',
                        font: { size: 12, weight: 'bold' }
                    },
                    ticks: {
                        color: 'rgba(220, 53, 69, 1)',
                        font: {
                            size: 10
                        }
                    },
                    grid: {
                        color: 'rgba(220, 53, 69, 0.1)',
                        drawOnChartArea: true
                    }
                },
                salinityAxis: {
                    type: 'linear',
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Salinity (PSU)',
                        color: 'rgba(23, 162, 184, 1)',
                        font: { size: 12, weight: 'bold' }
                    },
                    ticks: {
                        color: 'rgba(23, 162, 184, 1)',
                        font: {
                            size: 10
                        }
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            }
        }
    });
    
    this.titleElement.textContent = `ARGO Float ${floatId}: Temperature & Salinity Profile (Cycle ${profileData.current_cycle})`;
    this.currentCycle = profileData.current_cycle;
    this.hideLoading();
     this.renderBGCChart(floatId, profileData);
     
     
}



};