// upload-enhanced.js - JavaScript pour page d'upload avec toutes les fonctionnalités

const API_BASE = 'http://localhost:5000/api';
const MAX_FILE_SIZE = 100 * 1024 * 1024; // 100 MB
const ALLOWED_EXTENSIONS = ['.csv', '.json', '.jsonl', '.txt'];
const FILES_PER_PAGE = 10;

let currentFile = null;
let currentPage = 1;
let allFiles = [];
let filteredFiles = [];

// ==================== INITIALISATION ====================
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initialisation de la page upload...');
    
    // Tester la connexion API
    fetch(`${API_BASE}/health`)
        .then(res => res.json())
        .then(data => {
            console.log('API Health:', data);
            if (data.mongodb_connected !== undefined) {
                console.log('MongoDB connecté:', data.mongodb_connected);
            }
        })
        .catch(err => {
            console.warn('Impossible de vérifier la santé de l\'API:', err);
        });
    
    initDragDrop();
    initFileInput();
    initButtons();
    loadFiles();
    
    // Initialiser les dates par défaut dans les filtres
    const today = new Date();
    const lastWeek = new Date(today);
    lastWeek.setDate(today.getDate() - 7);
    
    document.getElementById('filterDateFrom').valueAsDate = lastWeek;
    document.getElementById('filterDateTo').valueAsDate = today;
});

// ==================== DRAG & DROP ====================
function initDragDrop() {
    const dropArea = document.getElementById('dropArea');
    
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        dropArea.addEventListener(eventName, () => {
            dropArea.classList.add('drag-over');
        }, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, () => {
            dropArea.classList.remove('drag-over');
        }, false);
    });
    
    dropArea.addEventListener('drop', handleDrop, false);
    dropArea.addEventListener('click', () => {
        document.getElementById('fileInput').click();
    });
}

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    
    if (files.length > 0) {
        handleFileSelect(files[0]);
    }
}

// ==================== SÉLECTION DE FICHIER ====================
function initFileInput() {
    const fileInput = document.getElementById('fileInput');
    const selectBtn = document.getElementById('selectFileBtn');
    
    selectBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
    });
    
    fileInput.addEventListener('change', function() {
        if (this.files.length > 0) {
            handleFileSelect(this.files[0]);
        }
    });
}

function handleFileSelect(file) {
    console.log('Fichier sélectionné:', file.name);
    
    // Validation de l'extension
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
        showMessage('error', `Extension non autorisée. Utilisez: ${ALLOWED_EXTENSIONS.join(', ')}`);
        return;
    }
    
    // Validation de la taille
    if (file.size > MAX_FILE_SIZE) {
        showMessage('error', `Fichier trop volumineux (max ${MAX_FILE_SIZE / 1024 / 1024} MB)`);
        return;
    }
    
    currentFile = file;
    displayFileInfo(file);
    previewFile(file);
}

// ==================== AFFICHAGE INFO FICHIER ====================
function displayFileInfo(file) {
    document.getElementById('fileInfo').style.display = 'block';
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileSize').textContent = formatFileSize(file.size);
    document.getElementById('fileType').textContent = file.type || 'text/plain';
    
    // Compter les lignes (approximatif)
    const reader = new FileReader();
    reader.onload = function(e) {
        const text = e.target.result;
        const lines = text.split('\n').length;
        document.getElementById('fileLines').textContent = lines.toLocaleString();
    };
    reader.readAsText(file.slice(0, 1024 * 100)); // Lire les premiers 100KB
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// ==================== PRÉVISUALISATION ====================
function previewFile(file) {
    const previewSection = document.getElementById('previewSection');
    const previewBox = document.getElementById('previewBox');
    const actionButtons = document.getElementById('actionButtons');
    
    previewSection.style.display = 'block';
    previewBox.innerHTML = `
        <div class="text-center">
            <div class="spinner-border text-primary" role="status"></div>
            <p class="mt-2">Analyse du fichier...</p>
        </div>
    `;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const content = e.target.result;
        const ext = file.name.split('.').pop().toLowerCase();
        
        try {
            if (ext === 'csv') {
                previewCSV(content);
            } else if (ext === 'json' || ext === 'jsonl') {
                previewJSON(content, ext);
            } else {
                previewText(content);
            }
            
            // Activer le bouton d'upload
            document.getElementById('uploadBtn').disabled = false;
            actionButtons.style.display = 'flex';
            
        } catch (error) {
            previewBox.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle"></i>
                    Erreur lors de la prévisualisation: ${error.message}
                </div>
            `;
            document.getElementById('uploadBtn').disabled = true;
        }
    };
    
    reader.onerror = function() {
        previewBox.innerHTML = `
            <div class="alert alert-danger">
                <i class="bi bi-exclamation-triangle"></i>
                Impossible de lire le fichier
            </div>
        `;
    };
    
    // Lire les premiers 50KB pour prévisualisation
    reader.readAsText(file.slice(0, 1024 * 50));
}

function previewCSV(content) {
    const lines = content.split('\n').filter(line => line.trim());
    const preview = lines.slice(0, 11); // En-tête + 10 lignes
    
    if (preview.length === 0) {
        throw new Error('Fichier CSV vide');
    }
    
    const rows = preview.map(line => line.split(','));
    
    let html = '<table class="table table-sm table-bordered preview-table">';
    rows.forEach((row, index) => {
        html += '<tr>';
        row.forEach(cell => {
            const tag = index === 0 ? 'th' : 'td';
            html += `<${tag}>${cell.trim()}</${tag}>`;
        });
        html += '</tr>';
    });
    html += '</table>';
    
    if (lines.length > 11) {
        html += `<p class="text-muted small text-center">... et ${lines.length - 11} lignes supplémentaires</p>`;
    }
    
    document.getElementById('previewBox').innerHTML = html;
}

function previewJSON(content, ext) {
    const lines = content.split('\n').filter(line => line.trim());
    const preview = lines.slice(0, 10);
    
    if (preview.length === 0) {
        throw new Error('Fichier vide');
    }
    
    let html = '<div class="bg-dark text-light p-3 rounded" style="font-family: monospace; font-size: 0.8rem;">';
    
    preview.forEach(line => {
        try {
            const obj = JSON.parse(line);
            html += '<pre class="mb-2">' + JSON.stringify(obj, null, 2) + '</pre>';
        } catch (e) {
            html += '<div class="text-danger">Ligne invalide: ' + line.substring(0, 50) + '...</div>';
        }
    });
    
    html += '</div>';
    
    if (lines.length > 10) {
        html += `<p class="text-muted small text-center mt-2">... et ${lines.length - 10} objets supplémentaires</p>`;
    }
    
    document.getElementById('previewBox').innerHTML = html;
}

function previewText(content) {
    const lines = content.split('\n').slice(0, 10);
    let html = '<pre class="bg-light p-3 rounded" style="font-size: 0.8rem;">';
    html += lines.join('\n');
    html += '</pre>';
    document.getElementById('previewBox').innerHTML = html;
}

// ==================== UPLOAD ====================
function initButtons() {
    document.getElementById('uploadBtn').addEventListener('click', uploadFile);
    document.getElementById('cancelBtn').addEventListener('click', resetForm);
    document.getElementById('refreshFilesBtn').addEventListener('click', loadFiles);
    document.getElementById('applyFiltersBtn').addEventListener('click', applyFilters);
}

async function uploadFile() {
    if (!currentFile) {
        showMessage('error', 'Aucun fichier sélectionné');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', currentFile);
    
    // Ajouter les options d'upload
    formData.append('log_type', 'auto');
    formData.append('index_name', 'ecommerce-logs');
    formData.append('delete_after', 'false');
    
    const progressContainer = document.getElementById('progressContainer');
    const uploadBtn = document.getElementById('uploadBtn');
    const progressBar = document.getElementById('uploadProgress');
    const uploadPercent = document.getElementById('uploadPercent');
    const uploadStatus = document.getElementById('uploadStatus');
    
    progressContainer.style.display = 'block';
    uploadBtn.disabled = true;
    progressBar.style.width = '0%';
    uploadPercent.textContent = '0%';
    uploadStatus.textContent = 'Préparation...';
    
    try {
        // Simulation de progression
        let progress = 0;
        const interval = setInterval(() => {
            if (progress < 90) {
                progress += 10;
                progressBar.style.width = progress + '%';
                uploadPercent.textContent = progress + '%';
            }
        }, 200);
        
        uploadStatus.textContent = 'Upload en cours...';
        
        // Essayer d'abord avec la nouvelle API, puis avec l'ancienne en fallback
        let response;
        try {
            response = await fetch(`${API_BASE}/upload`, {
                method: 'POST',
                body: formData
            });
        } catch (e) {
            // Fallback à l'ancienne API
            console.log('Nouvelle API échouée, tentative avec ancienne API...');
            response = await fetch(`${API_BASE}/v1/upload`, {
                method: 'POST',
                body: formData
            });
        }
        
        clearInterval(interval);
        progressBar.style.width = '100%';
        uploadPercent.textContent = '100%';
        
        const result = await response.json();
        
        if (response.ok) {
            uploadStatus.textContent = 'Upload terminé avec succès!';
            progressBar.classList.remove('progress-bar-animated');
            progressBar.classList.add('bg-success');
            
            showMessage('success', `
                <strong>Fichier uploadé avec succès!</strong><br>
                ${result.logs_added || 0} logs ajoutés à Elasticsearch<br>
                Taille: ${formatFileSize(result.size)}
            `);
            
            // Réinitialiser après 2 secondes
            setTimeout(() => {
                resetForm();
                loadFiles(); // Recharger la liste
            }, 2000);
            
        } else {
            throw new Error(result.error || 'Erreur lors de l\'upload');
        }
        
    } catch (error) {
        uploadStatus.textContent = 'Erreur!';
        progressBar.classList.remove('progress-bar-animated');
        progressBar.classList.add('bg-danger');
        showMessage('error', 'Erreur: ' + error.message);
        uploadBtn.disabled = false;
    }
}

function resetForm() {
    currentFile = null;
    document.getElementById('fileInput').value = '';
    document.getElementById('fileInfo').style.display = 'none';
    document.getElementById('previewSection').style.display = 'none';
    document.getElementById('actionButtons').style.display = 'none';
    document.getElementById('progressContainer').style.display = 'none';
    document.getElementById('messageArea').innerHTML = '';
}

// ==================== LISTE DES FICHIERS ====================
async function loadFiles() {
    const tbody = document.getElementById('filesTableBody');
    tbody.innerHTML = `
        <tr>
            <td colspan="6" class="text-center">
                <div class="spinner-border text-primary" role="status"></div>
                <p class="mt-2">Chargement des fichiers...</p>
            </td>
        </tr>
    `;
    
    try {
        // Essayer plusieurs endpoints possibles
        let response;
        try {
            // Essayer d'abord la nouvelle API
            response = await fetch(`${API_BASE}/files?page=1&per_page=100`);
        } catch (e) {
            // Fallback à l'ancienne API
            console.log('Nouvelle API échouée, tentative avec ancienne API...');
            response = await fetch(`${API_BASE}/v1/files`);
        }
        
        const result = await response.json();
        console.log('Réponse API fichiers:', result);
        
        if (response.ok) {
            // Normaliser les données dans tous les cas
            if (Array.isArray(result)) {
                allFiles = result;
            } else if (result.files && Array.isArray(result.files)) {
                allFiles = result.files;
            } else if (result.data && Array.isArray(result.data)) {
                allFiles = result.data;
            } else {
                allFiles = [];
            }
            
            // S'assurer que c'est un tableau
            if (!Array.isArray(allFiles)) {
                console.warn('Les données ne sont pas un tableau:', allFiles);
                allFiles = [];
            }
            
            filteredFiles = [...allFiles];
            currentPage = 1;
            displayFiles();
            
        } else {
            throw new Error(result.error || 'Erreur lors du chargement');
        }
        
    } catch (error) {
        console.error('Erreur loadFiles:', error);
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="text-center text-danger">
                    <i class="bi bi-exclamation-triangle"></i>
                    Erreur: ${error.message}<br>
                    <small>Vérifiez que le backend est en cours d'exécution</small>
                </td>
            </tr>
        `;
    }
}

function displayFiles() {
    const tbody = document.getElementById('filesTableBody');
    
    if (!filteredFiles || filteredFiles.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="text-center text-muted">
                    <i class="bi bi-inbox"></i>
                    Aucun fichier trouvé
                </td>
            </tr>
        `;
        
        // Masquer la pagination
        document.getElementById('paginationNav').style.display = 'none';
        
        // Mettre à jour le compteur pour 0 résultats
        updateResultsCount();
        
        return;
    }
    
    // S'assurer que filteredFiles est un tableau
    if (!Array.isArray(filteredFiles)) {
        console.error('filteredFiles n\'est pas un tableau:', filteredFiles);
        filteredFiles = [];
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="text-center text-danger">
                    <i class="bi bi-exclamation-triangle"></i>
                    Erreur: Les données ne sont pas au bon format
                </td>
            </tr>
        `;
        return;
    }
    
    // Pagination
    const start = (currentPage - 1) * FILES_PER_PAGE;
    const end = start + FILES_PER_PAGE;
    const pageFiles = filteredFiles.slice(start, end);
    
    tbody.innerHTML = '';
    pageFiles.forEach(file => {
        const row = document.createElement('tr');
        row.className = 'file-row';
        
        // Formater la date
        let uploadDate = file.upload_date || file.created_at || 'N/A';
        if (uploadDate.includes('T')) {
            try {
                uploadDate = new Date(uploadDate).toLocaleDateString('fr-FR', {
                    day: '2-digit',
                    month: '2-digit',
                    year: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit'
                });
            } catch (e) {
                console.warn('Erreur formatage date:', e);
            }
        }
        
        // Formater la taille
        const fileSize = file.size || 0;
        const sizeFormatted = formatFileSize(fileSize);
        
        // Type de fichier
        const fileType = file.type || (file.name ? file.name.split('.').pop() : 'N/A') || 'N/A';
        
        // Statut avec couleur
        const status = file.status || 'completed';
        let statusBadge = '';
        switch(status) {
            case 'completed':
                statusBadge = '<span class="badge bg-success status-badge">Terminé</span>';
                break;
            case 'processing':
                statusBadge = '<span class="badge bg-warning status-badge">Traitement</span>';
                break;
            case 'failed':
                statusBadge = '<span class="badge bg-danger status-badge">Échec</span>';
                break;
            case 'uploaded':
                statusBadge = '<span class="badge bg-info status-badge">Uploadé</span>';
                break;
            default:
                statusBadge = `<span class="badge bg-secondary status-badge">${status}</span>`;
        }
        
        // Nombre de logs
        const logsCount = file.logs_count || file.logCount || 0;
        const logsBadge = logsCount > 0 ? 
            `<span class="badge bg-primary status-badge">${logsCount}</span>` :
            `<span class="badge bg-secondary status-badge">0</span>`;
        
        // Nom du fichier (utiliser original_filename ou name)
        const fileName = file.original_filename || file.name || 'Sans nom';
        
        row.innerHTML = `
            <td style="cursor: pointer;" title="Cliquer pour les détails">
                <i class="bi bi-file-earmark-text text-primary"></i>
                ${fileName}
            </td>
            <td><small>${uploadDate}</small></td>
            <td>${sizeFormatted}</td>
            <td><span class="badge bg-info">${fileType.toUpperCase()}</span></td>
            <td>${statusBadge}</td>
            <td>${logsBadge}</td>
        `;
        
        // Ajouter un événement pour voir les détails
        row.addEventListener('click', () => {
            showFileDetails(file);
        });
        
        tbody.appendChild(row);
    });
    
    // Afficher pagination
    displayPagination();
    
    // Mettre à jour le compteur de résultats
    updateResultsCount();
}

function displayPagination() {
    const totalPages = Math.ceil(filteredFiles.length / FILES_PER_PAGE);
    const paginationNav = document.getElementById('paginationNav');
    
    if (totalPages <= 1) {
        paginationNav.style.display = 'none';
        return;
    }
    
    paginationNav.style.display = 'block';
    const paginationList = document.getElementById('paginationList');
    paginationList.innerHTML = '';
    
    // Bouton Précédent
    const prevLi = document.createElement('li');
    prevLi.className = 'page-item' + (currentPage === 1 ? ' disabled' : '');
    prevLi.innerHTML = '<a class="page-link" href="#" aria-label="Précédent">«</a>';
    prevLi.addEventListener('click', (e) => {
        e.preventDefault();
        if (currentPage > 1) {
            currentPage--;
            displayFiles();
        }
    });
    paginationList.appendChild(prevLi);
    
    // Pages
    const maxVisiblePages = 5;
    let startPage = Math.max(1, currentPage - Math.floor(maxVisiblePages / 2));
    let endPage = Math.min(totalPages, startPage + maxVisiblePages - 1);
    
    if (endPage - startPage + 1 < maxVisiblePages) {
        startPage = Math.max(1, endPage - maxVisiblePages + 1);
    }
    
    for (let i = startPage; i <= endPage; i++) {
        const li = document.createElement('li');
        li.className = 'page-item' + (i === currentPage ? ' active' : '');
        li.innerHTML = `<a class="page-link" href="#">${i}</a>`;
        li.addEventListener('click', (e) => {
            e.preventDefault();
            currentPage = i;
            displayFiles();
        });
        paginationList.appendChild(li);
    }
    
    // Bouton Suivant
    const nextLi = document.createElement('li');
    nextLi.className = 'page-item' + (currentPage === totalPages ? ' disabled' : '');
    nextLi.innerHTML = '<a class="page-link" href="#" aria-label="Suivant">»</a>';
    nextLi.addEventListener('click', (e) => {
        e.preventDefault();
        if (currentPage < totalPages) {
            currentPage++;
            displayFiles();
        }
    });
    paginationList.appendChild(nextLi);
}

function updateResultsCount() {
    // Trouver ou créer un élément pour afficher le compteur
    let resultsCountElement = document.querySelector('.results-count');
    
    if (!resultsCountElement) {
        // Créer un nouvel élément
        resultsCountElement = document.createElement('div');
        resultsCountElement.className = 'text-muted small mt-3 text-center results-count';
        
        // Insérer après le tableau mais avant la pagination
        const tableContainer = document.querySelector('.table-responsive');
        const paginationNav = document.getElementById('paginationNav');
        
        if (tableContainer && paginationNav) {
            // Insérer entre le tableau et la pagination
            tableContainer.parentNode.insertBefore(resultsCountElement, paginationNav);
        } else if (tableContainer) {
            // Si pas de pagination, insérer après le tableau
            tableContainer.parentNode.appendChild(resultsCountElement);
        }
    }
    
    if (filteredFiles.length === 0) {
        resultsCountElement.textContent = 'Aucun fichier trouvé';
        return;
    }
    
    const start = (currentPage - 1) * FILES_PER_PAGE + 1;
    const end = Math.min(currentPage * FILES_PER_PAGE, filteredFiles.length);
    const total = filteredFiles.length;
    
    resultsCountElement.textContent = `Affichage de ${start} à ${end} sur ${total} fichier(s)`;
}

// ==================== FILTRES ====================
function applyFilters() {
    const filterType = document.getElementById('filterType').value;
    const filterDateFrom = document.getElementById('filterDateFrom').value;
    const filterDateTo = document.getElementById('filterDateTo').value;
    
    // S'assurer que allFiles est un tableau
    if (!Array.isArray(allFiles)) {
        console.error('allFiles n\'est pas un tableau:', allFiles);
        showMessage('error', 'Erreur: données invalides pour le filtrage');
        return;
    }
    
    filteredFiles = allFiles.filter(file => {
        let match = true;
        
        // Filtre type
        if (filterType) {
            const fileType = file.type || (file.name ? file.name.split('.').pop() : '') || '';
            if (fileType.toLowerCase() !== filterType.toLowerCase()) {
                match = false;
            }
        }
        
        // Filtre date
        if (filterDateFrom || filterDateTo) {
            const fileDateStr = file.upload_date || file.created_at;
            
            if (fileDateStr) {
                try {
                    const fileDate = new Date(fileDateStr);
                    
                    if (filterDateFrom) {
                        const fromDate = new Date(filterDateFrom);
                        fromDate.setHours(0, 0, 0, 0);
                        if (fileDate < fromDate) {
                            match = false;
                        }
                    }
                    
                    if (filterDateTo) {
                        const toDate = new Date(filterDateTo);
                        toDate.setHours(23, 59, 59, 999);
                        if (fileDate > toDate) {
                            match = false;
                        }
                    }
                } catch (e) {
                    console.error('Erreur parsing date:', e);
                }
            } else {
                // Si pas de date, on filtre si un filtre date est appliqué
                if (filterDateFrom || filterDateTo) {
                    match = false;
                }
            }
        }
        
        return match;
    });
    
    currentPage = 1;
    displayFiles();
}

// ==================== FONCTIONS UTILITAIRES ====================
function showFileDetails(file) {
    const modalId = 'fileDetailsModal';
    
    // Supprimer l'ancien modal s'il existe
    const oldModal = document.getElementById(modalId);
    if (oldModal) {
        oldModal.remove();
    }
    
    // Formater les données
    const fileName = file.original_filename || file.name || 'Sans nom';
    const fileSize = formatFileSize(file.size || 0);
    const fileType = file.type || (file.name ? file.name.split('.').pop() : 'N/A');
    let uploadDate = file.upload_date || file.created_at || 'N/A';
    
    // Formater la date si elle est au format ISO
    if (uploadDate.includes('T')) {
        try {
            uploadDate = new Date(uploadDate).toLocaleString('fr-FR');
        } catch (e) {
            // Garder la date originale en cas d'erreur
        }
    }
    
    const status = file.status || 'completed';
    const logsCount = file.logs_count || file.logCount || 0;
    const lineCount = file.line_count || 'N/A';
    const fileId = file._id || file.id || '';
    const filePath = file.filepath || file.safe_filename || 'Non disponible';
    
    const modalHTML = `
        <div class="modal fade" id="${modalId}" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header bg-primary text-white">
                        <h5 class="modal-title">
                            <i class="bi bi-file-earmark-text"></i> Détails du fichier
                        </h5>
                        <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="row">
                            <div class="col-md-6">
                                <h6><i class="bi bi-info-circle"></i> Informations</h6>
                                <table class="table table-sm table-bordered">
                                    <tr><th>Nom:</th><td>${fileName}</td></tr>
                                    <tr><th>Taille:</th><td>${fileSize}</td></tr>
                                    <tr><th>Type:</th><td>${fileType}</td></tr>
                                    <tr><th>Statut:</th><td>${status}</td></tr>
                                </table>
                            </div>
                            <div class="col-md-6">
                                <h6><i class="bi bi-calendar"></i> Upload</h6>
                                <table class="table table-sm table-bordered">
                                    <tr><th>Date:</th><td>${uploadDate}</td></tr>
                                    <tr><th>Logs injectés:</th><td>${logsCount}</td></tr>
                                    <tr><th>Lignes:</th><td>${lineCount}</td></tr>
                                    <tr><th>ID:</th><td><small class="text-muted">${fileId}</small></td></tr>
                                </table>
                            </div>
                        </div>
                        
                        <div class="mt-3">
                            <h6><i class="bi bi-folder"></i> Chemin du fichier</h6>
                            <div class="alert alert-light border">
                                <code>${filePath}</code>
                            </div>
                        </div>
                        
                        <div class="mt-4">
                            <h6><i class="bi bi-gear"></i> Actions</h6>
                            <div class="d-flex gap-2">
                                ${file.safe_filename || file.name ? 
                                    `<button class="btn btn-primary btn-sm" onclick="downloadFile('${file.safe_filename || file.name}')">
                                        <i class="bi bi-download"></i> Télécharger
                                    </button>` : ''
                                }
                                ${fileId ? 
                                    `<button class="btn btn-danger btn-sm" onclick="deleteFile('${fileId}', '${fileName.replace(/'/g, "\\'")}')">
                                        <i class="bi bi-trash"></i> Supprimer
                                    </button>` : ''
                                }
                                <button class="btn btn-secondary btn-sm" data-bs-dismiss="modal">
                                    <i class="bi bi-x-circle"></i> Fermer
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Ajouter le modal au body
    document.body.insertAdjacentHTML('beforeend', modalHTML);
    
    // Afficher le modal
    const modalElement = new bootstrap.Modal(document.getElementById(modalId));
    modalElement.show();
}

function downloadFile(filename) {
    if (!filename) {
        showMessage('error', 'Nom de fichier non disponible');
        return;
    }
    
    // Créer un lien de téléchargement
    const link = document.createElement('a');
    link.href = `${API_BASE}/v1/files/${encodeURIComponent(filename)}/download`;
    link.download = filename;
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showMessage('info', `Téléchargement de ${filename} démarré`);
}

function deleteFile(fileId, fileName) {
    if (!confirm(`Êtes-vous sûr de vouloir supprimer le fichier "${fileName}" ? Cette action est irréversible.`)) {
        return;
    }
    
    if (!fileId) {
        showMessage('error', 'ID du fichier non disponible');
        return;
    }
    
    fetch(`${API_BASE}/v1/files/${fileId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            showMessage('success', `Fichier "${fileName}" supprimé avec succès`);
            loadFiles(); // Recharger la liste
            
            // Fermer le modal
            const modalElement = document.getElementById('fileDetailsModal');
            if (modalElement) {
                const modal = bootstrap.Modal.getInstance(modalElement);
                if (modal) {
                    modal.hide();
                }
            }
        } else {
            throw new Error(result.error || 'Erreur lors de la suppression');
        }
    })
    .catch(error => {
        showMessage('error', 'Erreur: ' + error.message);
    });
}

// ==================== MESSAGES ====================
function showMessage(type, message) {
    const messageArea = document.getElementById('messageArea');
    const alertClass = type === 'success' ? 'alert-success' : 
                      type === 'error' ? 'alert-danger' : 
                      type === 'info' ? 'alert-info' : 'alert-warning';
    const icon = type === 'success' ? 'check-circle' : 
                type === 'error' ? 'exclamation-triangle' : 
                type === 'info' ? 'info-circle' : 'exclamation-circle';
    
    messageArea.innerHTML = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            <i class="bi bi-${icon}"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    // Auto-dismiss après 5 secondes (sauf pour les erreurs)
    if (type !== 'error') {
        setTimeout(() => {
            const alert = messageArea.querySelector('.alert');
            if (alert && alert.parentNode === messageArea) {
                alert.remove();
            }
        }, 5000);
    }
}

// ==================== EXPOSER LES FONCTIONS GLOBALEMENT ====================
window.downloadFile = downloadFile;
window.deleteFile = deleteFile;
window.showFileDetails = showFileDetails;
