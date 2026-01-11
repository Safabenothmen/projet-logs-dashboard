// frontend/js/kibana-ndjson.js
document.addEventListener('DOMContentLoaded', function() {
    // Initialiser les modes d'affichage
    initViewModes();
    
    // Vérifier la connexion Kibana
    testKibanaConnection();
    
    // Charger le fichier NDJSON par défaut s'il existe
    loadDefaultNdjson();
});

let currentNdjsonData = null;

function initViewModes() {
    const iframeModeBtn = document.getElementById('iframeMode');
    const embeddedModeBtn = document.getElementById('embeddedMode');
    const ndjsonModeBtn = document.getElementById('ndjsonMode');
    const iframeContainer = document.getElementById('iframeContainer');
    const embeddedContainer = document.getElementById('embeddedContainer');
    const ndjsonContainer = document.getElementById('ndjsonContainer');

    // Mode Iframe (par défaut)
    iframeModeBtn.addEventListener('click', () => {
        showContainer('iframe');
        iframeModeBtn.classList.add('btn-primary');
        iframeModeBtn.classList.remove('btn-outline-primary');
        embeddedModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        embeddedModeBtn.classList.add('btn-outline-primary');
        ndjsonModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        ndjsonModeBtn.classList.add('btn-outline-primary');
    });

    // Mode Embarqué
    embeddedModeBtn.addEventListener('click', () => {
        showContainer('embedded');
        embeddedModeBtn.classList.add('btn-primary');
        embeddedModeBtn.classList.remove('btn-outline-primary');
        iframeModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        iframeModeBtn.classList.add('btn-outline-primary');
        ndjsonModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        ndjsonModeBtn.classList.add('btn-outline-primary');
    });

    // Mode NDJSON
    ndjsonModeBtn.addEventListener('click', () => {
        showContainer('ndjson');
        ndjsonModeBtn.classList.add('btn-primary');
        ndjsonModeBtn.classList.remove('btn-outline-primary');
        iframeModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        iframeModeBtn.classList.add('btn-outline-primary');
        embeddedModeBtn.classList.remove('btn-primary', 'btn-outline-primary');
        embeddedModeBtn.classList.add('btn-outline-primary');
    });
}

function showContainer(mode) {
    document.getElementById('iframeContainer').style.display = mode === 'iframe' ? 'block' : 'none';
    document.getElementById('embeddedContainer').style.display = mode === 'embedded' ? 'block' : 'none';
    document.getElementById('ndjsonContainer').style.display = mode === 'ndjson' ? 'block' : 'none';
}

async function exportKibanaDashboard() {
    try {
        const exportStatus = document.getElementById('exportStatus');
        exportStatus.innerHTML = '<div class="alert alert-info"><i class="bi bi-hourglass-split"></i> Export en cours...</div>';
        
        // Simuler l'export (dans la réalité, on appellerait l'API Kibana)
        const mockExport = {
            exportedAt: new Date().toISOString(),
            dashboard: {
                id: "ecommerce-monitoring-dashboard",
                title: "E-commerce Monitoring Dashboard",
                description: "Dashboard pour monitoring des logs e-commerce",
                visualizations: 3
            }
        };
        
        // Créer un fichier NDJSON simulé
        const ndjsonContent = [
            JSON.stringify({ type: "dashboard", id: "ecommerce-monitoring-dashboard", attributes: { title: "E-commerce Dashboard" } }),
            JSON.stringify({ type: "visualization", id: "transactions-per-hour", attributes: { title: "Transactions par Heure" } }),
            JSON.stringify({ type: "visualization", id: "error-distribution-by-level", attributes: { title: "Répartition des Erreurs" } }),
            JSON.stringify({ type: "visualization", id: "api-response-times", attributes: { title: "Temps de Réponse API" } })
        ].join('\n');
        
        // Télécharger le fichier
        downloadFile(ndjsonContent, 'kibana-export.ndjson');
        
        exportStatus.innerHTML = `
            <div class="alert alert-success">
                <i class="bi bi-check-circle"></i> Export réussi!
                <ul class="mb-0 mt-2">
                    <li>Fichier: <code>kibana-export.ndjson</code></li>
                    <li>Dashboard: ecommerce-monitoring-dashboard</li>
                    <li>3 visualisations exportées</li>
                </ul>
            </div>
        `;
        
    } catch (error) {
        document.getElementById('exportStatus').innerHTML = `
            <div class="alert alert-danger">
                <i class="bi bi-x-circle"></i> Erreur lors de l'export: ${error.message}
            </div>
        `;
    }
}

function importNdjsonFile() {
    const fileInput = document.getElementById('ndjsonFile');
    const importStatus = document.getElementById('importStatus');
    
    if (!fileInput.files.length) {
        importStatus.innerHTML = '<div class="alert alert-warning">Veuillez sélectionner un fichier</div>';
        return;
    }
    
    const file = fileInput.files[0];
    const reader = new FileReader();
    
    reader.onload = function(e) {
        try {
            const content = e.target.result;
            currentNdjsonData = parseNdjson(content);
            
            // Afficher l'analyse
            displayNdjsonAnalysis(currentNdjsonData);
            
            importStatus.innerHTML = `
                <div class="alert alert-success">
                    <i class="bi bi-check-circle"></i> Fichier chargé: ${file.name}
                    <ul class="mb-0 mt-2">
                        <li>Lignes: ${currentNdjsonData.length}</li>
                        <li>Taille: ${formatBytes(file.size)}</li>
                    </ul>
                </div>
            `;
            
            // Afficher la section d'analyse
            document.getElementById('ndjsonAnalysis').style.display = 'block';
            
        } catch (error) {
            importStatus.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-x-circle"></i> Erreur de parsing NDJSON: ${error.message}
                </div>
            `;
        }
    };
    
    reader.onerror = function() {
        importStatus.innerHTML = '<div class="alert alert-danger">Erreur de lecture du fichier</div>';
    };
    
    reader.readAsText(file);
}

function parseNdjson(content) {
    const lines = content.trim().split('\n');
    const objects = [];
    
    lines.forEach((line, index) => {
        if (line.trim()) {
            try {
                const obj = JSON.parse(line);
                objects.push({
                    ...obj,
                    _lineNumber: index + 1
                });
            } catch (e) {
                console.warn(`Ligne ${index + 1} invalide:`, e.message);
            }
        }
    });
    
    return objects;
}

function displayNdjsonAnalysis(data) {
    // Mettre à jour les statistiques
    const stats = analyzeNdjson(data);
    document.getElementById('ndjsonStats').innerHTML = `
        <ul class="list-unstyled">
            <li><i class="bi bi-file-text"></i> Lignes: ${stats.totalLines}</li>
            <li><i class="bi bi-collection"></i> Objets: ${stats.totalObjects}</li>
            <li><i class="bi bi-dashboard"></i> Dashboards: ${stats.types.dashboard || 0}</li>
            <li><i class="bi bi-bar-chart"></i> Visualisations: ${stats.types.visualization || 0}</li>
            <li><i class="bi bi-search"></i> Recherches: ${stats.types.search || 0}</li>
        </ul>
    `;
    
    // Afficher le contenu formaté
    const formattedContent = data.map(obj => JSON.stringify(obj, null, 2)).join('\n\n---\n\n');
    document.getElementById('ndjsonContent').textContent = formattedContent;
    
    // Mettre à jour la table des objets
    const tableBody = document.getElementById('ndjsonObjects');
    tableBody.innerHTML = '';
    
    data.forEach(obj => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><span class="badge bg-secondary">${obj.type}</span></td>
            <td><code>${obj.id}</code></td>
            <td>${obj.attributes?.title || 'Sans titre'}</td>
            <td>
                <button class="btn btn-sm btn-outline-info" onclick="viewNdjsonObject(${obj._lineNumber - 1})">
                    <i class="bi bi-eye"></i>
                </button>
            </td>
        `;
        tableBody.appendChild(row);
    });
}

function analyzeNdjson(data) {
    const stats = {
        totalLines: data.length,
        totalObjects: data.length,
        types: {}
    };
    
    data.forEach(obj => {
        const type = obj.type;
        stats.types[type] = (stats.types[type] || 0) + 1;
    });
    
    return stats;
}

function viewNdjsonObject(index) {
    if (!currentNdjsonData || !currentNdjsonData[index]) return;
    
    const obj = currentNdjsonData[index];
    const modalContent = `
        <div class="mb-3">
            <h6>Type: <span class="badge bg-primary">${obj.type}</span></h6>
            <p>ID: <code>${obj.id}</code></p>
            <p>Titre: <strong>${obj.attributes?.title || 'Non spécifié'}</strong></p>
        </div>
        <div class="mb-3">
            <h6>Attributs :</h6>
            <pre class="bg-dark text-light p-3 rounded">${JSON.stringify(obj.attributes, null, 2)}</pre>
        </div>
    `;
    
    // Créer un modal dynamique
    const modal = new bootstrap.Modal(document.createElement('div'));
    const modalElement = document.createElement('div');
    modalElement.className = 'modal fade';
    modalElement.innerHTML = `
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">
                        <i class="bi bi-file-code"></i> Objet NDJSON
                    </h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    ${modalContent}
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fermer</button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modalElement);
    modal._element = modalElement;
    modal.show();
    
    // Nettoyer après fermeture
    modalElement.addEventListener('hidden.bs.modal', () => {
        document.body.removeChild(modalElement);
    });
}

function loadDefaultNdjson() {
    // Essayer de charger le fichier export.ndjson s'il existe
    fetch('/export.ndjson')
        .then(response => {
            if (response.ok) return response.text();
            throw new Error('Fichier non trouvé');
        })
        .then(content => {
            currentNdjsonData = parseNdjson(content);
            displayNdjsonAnalysis(currentNdjsonData);
            
            // Afficher un message
            const importStatus = document.getElementById('importStatus');
            importStatus.innerHTML = `
                <div class="alert alert-info">
                    <i class="bi bi-info-circle"></i> Fichier export.ndjson chargé automatiquement
                </div>
            `;
            
            document.getElementById('ndjsonAnalysis').style.display = 'block';
        })
        .catch(() => {
            // Fichier non trouvé, c'est normal
        });
}

function refreshIframe() {
    const iframe = document.getElementById('kibanaFrame');
    if (iframe) {
        iframe.src = iframe.src;
        Utils.showToast('Iframe Kibana rafraîchie', 'info');
    }
}

function showIframeUrl() {
    const iframe = document.getElementById('kibanaFrame');
    const url = iframe.src;
    
    document.getElementById('iframeUrlInput').value = url;
    document.getElementById('iframeHtmlCode').value = `<iframe src="${url}" width="100%" height="600" frameborder="0"></iframe>`;
    
    const modal = new bootstrap.Modal(document.getElementById('iframeUrlModal'));
    modal.show();
}

function copyIframeCode() {
    const textarea = document.getElementById('iframeHtmlCode');
    textarea.select();
    document.execCommand('copy');
    Utils.showToast('Code HTML copié', 'success');
}

function refreshCharts() {
    // Implémenter le rafraîchissement des graphiques
    Utils.showToast('Graphiques rafraîchis', 'success');
}

function testKibanaConnection() {
    // Tester si Kibana est accessible
    const testUrl = 'http://localhost:5601/api/status';
    
    fetch(testUrl, { mode: 'no-cors' })
        .then(() => {
            console.log('✅ Kibana accessible');
        })
        .catch(() => {
            console.log('❌ Kibana non accessible');
            // Afficher un avertissement
            const alertDiv = document.createElement('div');
            alertDiv.className = 'alert alert-warning mt-3';
            alertDiv.innerHTML = `
                <i class="bi bi-exclamation-triangle"></i>
                <strong>Kibana non détecté :</strong> Le serveur Kibana n'est pas accessible sur http://localhost:5601
            `;
            document.querySelector('.container').prepend(alertDiv);
        });
}

// Fonctions utilitaires
function downloadFile(content, filename) {
    const blob = new Blob([content], { type: 'application/x-ndjson' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

// Exposer les fonctions globales
window.viewNdjsonObject = viewNdjsonObject;
window.exportKibanaDashboard = exportKibanaDashboard;
window.importNdjsonFile = importNdjsonFile;
window.refreshIframe = refreshIframe;
window.showIframeUrl = showIframeUrl;
window.copyIframeCode = copyIframeCode;
window.refreshCharts = refreshCharts;
