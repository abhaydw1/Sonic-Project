/**
 * Sonic Log Processing Platform - JavaScript Utilities
 */

// Chart utilities
class SonicChartUtils {
    static createVelocityPlot(elementId, depths, vp, vs, wellName) {
        const trace1 = {
            x: depths,
            y: vp,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'P-wave Velocity (VP)',
            line: {color: '#3498db', width: 2},
            marker: {size: 3}
        };
        
        const trace2 = {
            x: depths,
            y: vs,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'S-wave Velocity (VS)',
            line: {color: '#e74c3c', width: 2},
            marker: {size: 3}
        };
        
        const layout = {
            title: `${wellName} - Velocity Distribution`,
            xaxis: {title: 'Depth (m)', showgrid: true},
            yaxis: {title: 'Velocity (m/s)', showgrid: true},
            plot_bgcolor: '#ffffff',
            paper_bgcolor: '#f8f9fa',
            hovermode: 'closest'
        };
        
        Plotly.newPlot(elementId, [trace1, trace2], layout, {responsive: true});
    }
    
    static createImpedancePlot(elementId, depths, impedance, wellName) {
        const trace = {
            x: depths,
            y: impedance,
            type: 'scatter',
            mode: 'lines',
            name: 'Acoustic Impedance',
            line: {color: '#2ecc71', width: 2},
            fill: 'tozeroy',
            fillcolor: 'rgba(46, 204, 113, 0.3)'
        };
        
        const layout = {
            title: `${wellName} - Acoustic Impedance`,
            xaxis: {title: 'Depth (m)', showgrid: true},
            yaxis: {title: 'Impedance', showgrid: true},
            plot_bgcolor: '#ffffff',
            paper_bgcolor: '#f8f9fa'
        };
        
        Plotly.newPlot(elementId, [trace], layout, {responsive: true});
    }
    
    static createDepthHistogram(elementId, values, title) {
        const trace = {
            x: values,
            type: 'histogram',
            nbinsx: 30,
            marker: {color: '#3498db'}
        };
        
        const layout = {
            title: title,
            xaxis: {title: 'Value'},
            yaxis: {title: 'Frequency'},
            plot_bgcolor: '#ffffff',
            paper_bgcolor: '#f8f9fa'
        };
        
        Plotly.newPlot(elementId, [trace], layout, {responsive: true});
    }
}

// Data utilities
class SonicDataUtils {
    static calculateStatistics(values) {
        const filtered = values.filter(v => v !== null && v !== undefined);
        if (filtered.length === 0) return null;
        
        const sorted = filtered.sort((a, b) => a - b);
        const sum = filtered.reduce((a, b) => a + b, 0);
        const mean = sum / filtered.length;
        const variance = filtered.reduce((sq, n) => sq + Math.pow(n - mean, 2), 0) / filtered.length;
        const stdDev = Math.sqrt(variance);
        
        return {
            min: Math.min(...filtered),
            max: Math.max(...filtered),
            mean: mean,
            median: sorted[Math.floor(sorted.length / 2)],
            stdDev: stdDev,
            count: filtered.length
        };
    }
    
    static formatNumber(num, decimals = 2) {
        if (num === null || num === undefined) return '-';
        return parseFloat(num).toFixed(decimals);
    }
    
    static formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }
}

// UI utilities
class SonicUIUtils {
    static showLoader(elementId) {
        document.getElementById(elementId).innerHTML = `
            <div class="text-center p-5">
                <div class="spinner-border" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-3">Processing data...</p>
            </div>
        `;
    }
    
    static showAlert(message, type = 'info', duration = 5000) {
        const alertId = 'alert-' + Date.now();
        const alertHtml = `
            <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert">
                <i class="fas fa-check-circle"></i> ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        const container = document.querySelector('.alert-container') || document.querySelector('.main-content');
        const alertDiv = document.createElement('div');
        alertDiv.innerHTML = alertHtml;
        container.insertBefore(alertDiv.firstChild, container.firstChild);
        
        if (duration > 0) {
            setTimeout(() => {
                const alert = document.getElementById(alertId);
                if (alert) {
                    alert.style.opacity = '0';
                    alert.style.transition = 'opacity 0.3s';
                    setTimeout(() => alert.remove(), 300);
                }
            }, duration);
        }
    }
    
    static updateProgressBar(elementId, percentage) {
        const bar = document.getElementById(elementId);
        if (bar) {
            bar.style.width = percentage + '%';
            bar.textContent = Math.round(percentage) + '%';
        }
    }
    
    static toggleLoading(buttonId, loading = true) {
        const button = document.getElementById(buttonId);
        if (!button) return;
        
        if (loading) {
            button.disabled = true;
            button.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
        } else {
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-save"></i> Submit';
        }
    }
}

// API utilities
class SonicAPIUtils {
    static async fetchJSON(url, options = {}) {
        try {
            const response = await fetch(url, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Fetch error:', error);
            SonicUIUtils.showAlert('Error loading data', 'danger');
            throw error;
        }
    }
    
    static async uploadFile(url, formData) {
        try {
            const response = await fetch(url, {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`Upload failed! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Upload error:', error);
            SonicUIUtils.showAlert('Error uploading file', 'danger');
            throw error;
        }
    }
}

// Form utilities
class SonicFormUtils {
    static validateForm(formId) {
        const form = document.getElementById(formId);
        if (!form) return false;
        
        return form.checkValidity() === false ? false : true;
    }
    
    static getFormData(formId) {
        const form = document.getElementById(formId);
        if (!form) return null;
        
        return new FormData(form);
    }
    
    static resetForm(formId) {
        const form = document.getElementById(formId);
        if (form) form.reset();
    }
}

// Time utilities
class SonicTimeUtils {
    static formatDate(date) {
        if (typeof date === 'string') {
            date = new Date(date);
        }
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }
    
    static formatDateTime(date) {
        if (typeof date === 'string') {
            date = new Date(date);
        }
        return date.toLocaleString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }
    
    static getRelativeTime(date) {
        if (typeof date === 'string') {
            date = new Date(date);
        }
        
        const seconds = Math.floor((new Date() - date) / 1000);
        
        if (seconds < 60) return 'just now';
        if (seconds < 3600) return Math.floor(seconds / 60) + ' minutes ago';
        if (seconds < 86400) return Math.floor(seconds / 3600) + ' hours ago';
        return Math.floor(seconds / 86400) + ' days ago';
    }
}

// Export for use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        SonicChartUtils,
        SonicDataUtils,
        SonicUIUtils,
        SonicAPIUtils,
        SonicFormUtils,
        SonicTimeUtils
    };
}
