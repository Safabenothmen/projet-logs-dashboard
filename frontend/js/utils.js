// frontend/js/utils.js
const API_BASE_URL = '';

class API {
    static async getStats() {
        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/stats`);
            return await response.json();
        } catch (error) {
            console.error('Erreur API stats:', error);
            return null;
        }
    }

    static async getFiles() {
        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/files`);
            return await response.json();
        } catch (error) {
            console.error('Erreur API files:', error);
            return [];
        }
    }

    static async searchLogs(params = {}) {
        try {
            const queryString = new URLSearchParams(params).toString();
            const response = await fetch(`${API_BASE_URL}/api/v1/search?${queryString}`);
            return await response.json();
        } catch (error) {
            console.error('Erreur API search:', error);
            return { logs: [], total: 0, page: 1 };
        }
    }

    static async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/upload`, {
                method: 'POST',
                body: formData
            });
            return await response.json();
        } catch (error) {
            console.error('Erreur API upload:', error);
            return { error: 'Erreur de connexion' };
        }
    }

    static async exportLogs(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        window.open(`${API_BASE_URL}/api/v1/export?${queryString}`, '_blank');
    }
}

class Utils {
    static formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    static formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleString('fr-FR');
    }

    static getLevelBadge(level) {
        const levels = {
            'ERROR': 'danger',
            'CRITICAL': 'danger',
            'WARNING': 'warning',
            'INFO': 'info',
            'DEBUG': 'secondary',
            'SUCCESS': 'success'
        };
        
        const color = levels[level] || 'secondary';
        return `<span class="badge bg-${color}">${level}</span>`;
    }

    static truncateText(text, maxLength = 100) {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }

    static showToast(message, type = 'success') {
        // Créer un toast Bootstrap
        const toastHTML = `
            <div class="toast align-items-center text-bg-${type} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;
        
        const toastContainer = document.getElementById('toast-container') || (() => {
            const container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
            document.body.appendChild(container);
            return container;
        })();
        
        toastContainer.innerHTML = toastHTML;
        const toastEl = toastContainer.querySelector('.toast');
        const toast = new bootstrap.Toast(toastEl);
        toast.show();
    }

    static showLoading(element) {
        element.innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Chargement...</span>
                </div>
                <p class="mt-2 text-muted">Chargement en cours...</p>
            </div>
        `;
    }

    static showError(element, message) {
        element.innerHTML = `
            <div class="alert alert-danger" role="alert">
                <i class="bi bi-exclamation-triangle"></i> ${message}
            </div>
        `;
    }
}
