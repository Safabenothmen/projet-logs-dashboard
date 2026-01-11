// frontend/js/dashboard.js
document.addEventListener('DOMContentLoaded', function() {
    // Initialiser les chartes
    let logsChart = null;
    let levelsChart = null;
    
    // Éléments DOM
    const totalLogsEl = document.getElementById('total-logs');
    const todayLogsEl = document.getElementById('today-logs');
    const errorLogsEl = document.getElementById('error-logs');
    const errorPercentEl = document.getElementById('error-percent');
    const filesCountEl = document.getElementById('files-count');
    const esStatusEl = document.getElementById('es-status');
    const transactionsCountEl = document.getElementById('transactions-count');
    const usersCountEl = document.getElementById('users-count');
    const recentLogsEl = document.getElementById('recent-logs');
    const refreshBtn = document.getElementById('refresh-btn');
    
    // Initialiser le dashboard
    loadDashboard();
    
    // Rafraîchir toutes les 30 secondes
    setInterval(loadDashboard, 30000);
    
    // Bouton rafraîchir manuel
    if (refreshBtn) {
        refreshBtn.addEventListener('click', loadDashboard);
    }
    
    async function loadDashboard() {
        try {
            // Charger les statistiques
            const stats = await API.getStats();
            if (stats) {
                updateStats(stats);
            }
            
            // Charger les derniers logs
            loadRecentLogs();
            
            // Charger les graphiques
            loadCharts();
            
        } catch (error) {
            console.error('Erreur chargement dashboard:', error);
        }
    }
    
    function updateStats(stats) {
        // Formater les nombres
        totalLogsEl.textContent = stats.total_logs.toLocaleString();
        todayLogsEl.textContent = stats.today_logs.toLocaleString();
        errorLogsEl.textContent = stats.error_logs.toLocaleString();
        filesCountEl.textContent = stats.files_uploaded.toLocaleString();
        
        // Calculer le pourcentage d'erreurs
        const errorPercent = stats.total_logs > 0 
            ? ((stats.error_logs / stats.total_logs) * 100).toFixed(1)
            : '0';
        errorPercentEl.textContent = `${errorPercent}%`;
        
        // Statut Elasticsearch
        esStatusEl.textContent = stats.es_connected ? 'En ligne' : 'Hors ligne';
        esStatusEl.className = stats.es_connected ? 'text-success' : 'text-warning';
        
        // Données simulées pour les transactions
        const transactions = Math.floor(stats.total_logs * 0.3);
        const users = Math.floor(transactions * 0.1);
        
        transactionsCountEl.textContent = transactions.toLocaleString();
        usersCountEl.textContent = users.toLocaleString();
    }
    
    async function loadRecentLogs() {
        try {
            const searchResult = await API.searchLogs({
                level: 'ERROR',
                page: 1,
                page_size: 5
            });
            
            if (searchResult.logs && searchResult.logs.length > 0) {
                displayRecentLogs(searchResult.logs);
            } else {
                recentLogsEl.innerHTML = `
                    <tr>
                        <td colspan="5" class="text-center text-muted py-4">
                            <i class="bi bi-info-circle"></i> Aucun log d'erreur récent
                        </td>
                    </tr>
                `;
            }
        } catch (error) {
            console.error('Erreur chargement logs récents:', error);
        }
    }
    
    function displayRecentLogs(logs) {
        recentLogsEl.innerHTML = '';
        
        logs.forEach(log => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${Utils.formatDate(log.timestamp)}</td>
                <td>${Utils.getLevelBadge(log.level)}</td>
                <td>${log.service || 'N/A'}</td>
                <td>${Utils.truncateText(log.message, 80)}</td>
                <td>
                    <button class="btn btn-sm btn-outline-primary" onclick="viewLogDetail('${log.id}')">
                        <i class="bi bi-eye"></i>
                    </button>
                </td>
            `;
            recentLogsEl.appendChild(row);
        });
    }
    
    function loadCharts() {
        // Données simulées pour les graphiques
        const last7Days = Array.from({length: 7}, (_, i) => {
            const date = new Date();
            date.setDate(date.getDate() - i);
            return date.toLocaleDateString('fr-FR', { weekday: 'short' });
        }).reverse();
        
        const logsData = Array.from({length: 7}, () => Math.floor(Math.random() * 1000) + 500);
        const levelsData = {
            labels: ['ERROR', 'WARNING', 'INFO', 'DEBUG'],
            values: [15, 25, 50, 10]
        };
        
        // Graphique d'évolution
        const logsCtx = document.getElementById('logsChart');
        if (logsCtx) {
            if (logsChart) logsChart.destroy();
            
            logsChart = new Chart(logsCtx, {
                type: 'line',
                data: {
                    labels: last7Days,
                    datasets: [{
                        label: 'Nombre de logs',
                        data: logsData,
                        borderColor: '#3498db',
                        backgroundColor: 'rgba(52, 152, 219, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: {
                                drawBorder: false
                            }
                        },
                        x: {
                            grid: {
                                display: false
                            }
                        }
                    }
                }
            });
        }
        
        // Graphique de répartition
        const levelsCtx = document.getElementById('levelsChart');
        if (levelsCtx) {
            if (levelsChart) levelsChart.destroy();
            
            levelsChart = new Chart(levelsCtx, {
                type: 'doughnut',
                data: {
                    labels: levelsData.labels,
                    datasets: [{
                        data: levelsData.values,
                        backgroundColor: [
                            '#e74c3c', // ERROR
                            '#f39c12', // WARNING
                            '#3498db', // INFO
                            '#95a5a6'  // DEBUG
                        ],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
    
    // Fonction globale pour voir les détails d'un log
    window.viewLogDetail = function(logId) {
        Utils.showToast('Fonctionnalité en développement', 'info');
    };
});
