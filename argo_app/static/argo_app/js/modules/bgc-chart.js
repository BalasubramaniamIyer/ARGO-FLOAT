// BGC Profile Chart Module (Biogeochemical Data) - Linked to Depth Data Labels
window.FloatBGCChart = {
    chart: null,
    canvas: null,

    initialize() {
        this.canvas = document.getElementById('bgcChart');
        console.log('BGC Chart module initialized');
    },

    renderBGCChart(float, profileData, sharedPressureLabels) {
        // Use bgc_profile and align with shared depth_data labels (pressures)
        const bgc = profileData.bgc_profile;
        const pres = sharedPressureLabels;  // Linked from depth_data.labels
        
        if (!bgc || !pres || pres.length === 0) {
            // Hide or clear chart if no BGC data
            if (this.chart) { this.chart.destroy(); this.chart = null; }
            this.canvas.style.display = 'none';
            return;
        }

        // Show canvas
        this.canvas.style.display = 'block';

        // Compute max pressure to align x-axis
        const validPres = pres.filter(p => p !== null && !isNaN(p));
        const maxPressure = validPres.length ? Math.max(...validPres) : 0;

        // Helper to build {x,y} points aligned to pressure labels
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

        // Common choices — tune labels/units to match your BGC metadata
        addDatasetIfHasData(bgc.chla, 'Chlorophyll-a (µg L⁻¹)', 'chlaAxis', { borderColor: 'rgba(75, 192, 192, 1)', backgroundColor: 'rgba(75, 192, 192, 0.08)' });
        addDatasetIfHasData(bgc.bbp700, 'bbp700 (m⁻1)', 'bbpAxis', { borderColor: 'rgba(153, 102, 255, 1)', backgroundColor: 'rgba(153, 102, 255, 0.08)' });
        addDatasetIfHasData(bgc.doxy, 'DOXY (µmol/kg)', 'doxyAxis', { borderColor: 'rgba(255, 159, 64, 1)', backgroundColor: 'rgba(255, 159, 64, 0.08)' });
        addDatasetIfHasData(bgc.nitrate, 'Nitrate (µmol/L)', 'nitrateAxis', { borderColor: 'rgba(54, 162, 235, 1)', backgroundColor: 'rgba(54, 162, 235, 0.08)' });
        addDatasetIfHasData(bgc.cdom, 'CDOM', 'cdomAxis', { borderColor: 'rgba(201, 203, 207, 1)', backgroundColor: 'rgba(201, 203, 207, 0.08)' });
        addDatasetIfHasData(bgc.ph, 'pH (total)', 'phAxis', { borderColor: 'rgba(220, 53, 69, 1)', backgroundColor: 'rgba(220, 53, 69, 0.08)' });

        // Destroy existing chart if exists
        if (this.chart) this.chart.destroy();

        const ctx = this.canvas.getContext('2d');
        this.chart = new Chart(ctx, {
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
                    // Define multiple y axes (only shown if a dataset references them)
                    chlaAxis: { display: true, position: 'left', title: { display: true, text: 'Chlorophyll-a' } },
                    bbpAxis: { display: true, position: 'right', title: { display: true, text: 'bbp700' }, grid: { drawOnChartArea: false } },
                    doxyAxis: { display: true, position: 'right', title: { display: true, text: 'DOXY' }, grid: { drawOnChartArea: false }, offset: true },
                    nitrateAxis: { display: false, position: 'right', title: { display: true, text: 'Nitrate' }, grid: { drawOnChartArea: false }, offset: true },
                    cdomAxis: { display: false, position: 'left', title: { display: true, text: 'CDOM' } },
                    phAxis: { display: false, position: 'left', title: { display: true, text: 'pH' } }
                }
            }
        });
    }
};
