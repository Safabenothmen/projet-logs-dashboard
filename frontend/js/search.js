// frontend/js/search.js
document.addEventListener('DOMContentLoaded', function() {
    // Initialiser les sélecteurs de date
    flatpickr('#dateFrom', {
        locale: 'fr',
        dateFormat: 'Y-m-d',
        maxDate: 'today'
    });

    flatpickr('#dateTo', {
        locale: 'fr',
        dateFormat: 'Y-m-d',
        maxDate: 'today'
    });

    // Éléments DOM
    const searchBtn = document.getElementById('searchBtn');
    const resetBtn = document.getElementById('resetBtn');
    const exportBtn = document.getElementById('exportBtn');
    const resultsCount = document.getElementById('resultsCount');
    const searchSource = document.getElementById('searchSource');
    const searchResults = document.getElementById('searchResults');
    const paginationContainer = document.getElementById('paginationContainer');

    // Variables de pagination
    let currentPage = 1;
    let currentSearchParams = {};

    // Rechercher au chargement
    performSearch();

    // Écouteurs d'événements
    if (searchBtn) {
        searchBtn.addEventListener('click', () => {
            currentPage = 1;
            performSearch();
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener('click', resetSearch);
    }

    if (exportBtn) {
        exportBtn.addEventListener('click', exportResults);
    }

    // Recherche avec Enter
    document.getElementById('searchQuery').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            currentPage = 1;
            performSearch();
        }
    });

    async function performSearch() {
        try {
            // Afficher le loading
            Utils.showLoading(searchResults);
            paginationContainer.innerHTML = '';

            // Récupérer les paramètres
            const params = getSearchParams();
            params.page = currentPage;
            currentSearchParams = params;

            // Exécuter la recherche
            const result = await API.searchLogs(params);

            // Afficher les résultats
            displayResults(result);
            
            // Mettre à jour le compteur
            resultsCount.textContent = `(${result.total.toLocaleString()} résultats)`;
            
            // Mettre à jour la source
            searchSource.textContent = result.source === 'elasticsearch' ? 'Elasticsearch' : 'Local files';
            searchSource.className = result.source === 'elasticsearch' 
                ? 'badge bg-success' 
                : 'badge bg-info';

        } catch (error) {
            console.error('Erreur recherche:', error);
            Utils.showError(searchResults, 'Erreur lors de la recherche');
        }
    }

    function getSearchParams() {
    return {
        q: document.getElementById('searchQuery').value.trim(),
        level: document.getElementById('logLevel').value,
        service: document.getElementById('logService').value, // Ceci correspond à log_category
        from: document.getElementById('dateFrom').value,
        to: document.getElementById('dateTo').value,
        page_size: parseInt(document.getElementById('pageSize').value)
    };
}
    function displayResults(result) {
        if (!result.logs || result.logs.length === 0) {
            searchResults.innerHTML = `
                <tr>
                    <td colspan="5" class="text-center text-muted py-5">
                        <i class="bi bi-search display-4 d-block mb-3"></i>
                        <h5>Aucun résultat trouvé</h5>
                        <p class="small">Essayez avec d'autres critères de recherche</p>
                    </td>
                </tr>
            `;
            paginationContainer.innerHTML = '';
            return;
        }

        // Afficher les logs
        let html = '';
        result.logs.forEach(log => {
            html += `
                <tr>
                    <td>${Utils.formatDate(log.timestamp)}</td>
                    <td>${Utils.getLevelBadge(log.level)}</td>
                    <td>${log.service || 'N/A'}</td>
                    <td>${Utils.truncateText(log.message, 120)}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary" onclick="showLogDetail('${log.id}')">
                            <i class="bi bi-eye"></i> Détails
                        </button>
                    </td>
                </tr>
            `;
        });

        searchResults.innerHTML = html;

        // Afficher la pagination
        displayPagination(result.total, result.page_size, currentPage);
    }

    function displayPagination(total, pageSize, currentPage) {
        const totalPages = Math.ceil(total / pageSize);
        
        if (totalPages <= 1) {
            paginationContainer.innerHTML = '';
            return;
        }

        let html = `
            <ul class="pagination">
        `;

        // Bouton précédent
        html += `
            <li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="goToPage(${currentPage - 1})">
                    <i class="bi bi-chevron-left"></i>
                </a>
            </li>
        `;

        // Pages
        const maxVisible = 5;
        let start = Math.max(1, currentPage - Math.floor(maxVisible / 2));
        let end = Math.min(totalPages, start + maxVisible - 1);

        if (end - start + 1 < maxVisible) {
            start = Math.max(1, end - maxVisible + 1);
        }

        if (start > 1) {
            html += `
                <li class="page-item">
                    <a class="page-link" href="#" onclick="goToPage(1)">1</a>
                </li>
                ${start > 2 ? '<li class="page-item disabled"><span class="page-link">...</span></li>' : ''}
            `;
        }

        for (let i = start; i <= end; i++) {
            html += `
                <li class="page-item ${i === currentPage ? 'active' : ''}">
                    <a class="page-link" href="#" onclick="goToPage(${i})">${i}</a>
                </li>
            `;
        }

        if (end < totalPages) {
            html += `
                ${end < totalPages - 1 ? '<li class="page-item disabled"><span class="page-link">...</span></li>' : ''}
                <li class="page-item">
                    <a class="page-link" href="#" onclick="goToPage(${totalPages})">${totalPages}</a>
                </li>
            `;
        }

        // Bouton suivant
        html += `
            <li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="goToPage(${currentPage + 1})">
                    <i class="bi bi-chevron-right"></i>
                </a>
            </li>
        `;

        html += '</ul>';
        paginationContainer.innerHTML = html;
    }

    function resetSearch() {
        document.getElementById('searchQuery').value = '';
        document.getElementById('logLevel').value = '';
        document.getElementById('logService').value = '';
        document.getElementById('dateFrom').value = '';
        document.getElementById('dateTo').value = '';
        document.getElementById('pageSize').value = '50';
        
        currentPage = 1;
        performSearch();
    }

    function exportResults() {
        const params = getSearchParams();
        API.exportLogs(params);
        Utils.showToast('Export démarré', 'success');
    }

    // Fonctions globales
    window.goToPage = function(page) {
        currentPage = page;
        performSearch();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    window.showLogDetail = async function(logId) {
        try {
            const log = await fetch(`${API_BASE_URL}/api/v1/logs/${logId}`).then(r => r.json());
            
            if (log.error) {
                Utils.showToast('Log non trouvé', 'warning');
                return;
            }

            const modalContent = document.getElementById('logDetailContent');
            modalContent.innerHTML = `
                <div class="row">
                    <div class="col-md-6">
                        <h6><i class="bi bi-calendar"></i> Date/Heure</h6>
                        <p>${Utils.formatDate(log.timestamp)}</p>
                    </div>
                    <div class="col-md-6">
                        <h6><i class="bi bi-exclamation-triangle"></i> Niveau</h6>
                        <p>${Utils.getLevelBadge(log.level)}</p>
                    </div>
                </div>
                
                ${log.service ? `
                <div class="row mt-3">
                    <div class="col-12">
                        <h6><i class="bi bi-gear"></i> Service</h6>
                        <p>${log.service}</p>
                    </div>
                </div>
                ` : ''}
                
                ${log.endpoint ? `
                <div class="row mt-3">
                    <div class="col-12">
                        <h6><i class="bi bi-link"></i> Endpoint</h6>
                        <p><code>${log.endpoint}</code></p>
                    </div>
                </div>
                ` : ''}
                
                <div class="row mt-3">
                    <div class="col-12">
                        <h6><i class="bi bi-chat-left-text"></i> Message</h6>
                        <div class="alert alert-light">
                            ${log.error_message || log.message || 'Aucun message'}
                        </div>
                    </div>
                </div>
                
                ${log.user_id ? `
                <div class="row mt-3">
                    <div class="col-md-6">
                        <h6><i class="bi bi-person"></i> Utilisateur</h6>
                        <p>${log.user_id}</p>
                    </div>
                </div>
                ` : ''}
                
                ${log.ip_address ? `
                <div class="row mt-3">
                    <div class="col-md-6">
                        <h6><i class="bi bi-globe"></i> Adresse IP</h6>
                        <p><code>${log.ip_address}</code></p>
                    </div>
                </div>
                ` : ''}
                
                ${log.status_code ? `
                <div class="row mt-3">
                    <div class="col-md-6">
                        <h6><i class="bi bi-code"></i> Code Status</h6>
                        <p><span class="badge ${log.status_code >= 500 ? 'bg-danger' : 'bg-warning'}">${log.status_code}</span></p>
                    </div>
                </div>
                ` : ''}
                
                <div class="row mt-3">
                    <div class="col-12">
                        <h6><i class="bi bi-code-square"></i> Données brutes</h6>
                        <pre class="bg-dark text-light p-3 rounded small">${JSON.stringify(log, null, 2)}</pre>
                    </div>
                </div>
            `;

            const modal = new bootstrap.Modal(document.getElementById('logDetailModal'));
            modal.show();

        } catch (error) {
            console.error('Erreur chargement détail:', error);
            Utils.showToast('Erreur lors du chargement', 'danger');
        }
    };
});
