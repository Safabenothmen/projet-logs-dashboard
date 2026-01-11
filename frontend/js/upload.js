// frontend/js/upload.js
document.addEventListener('DOMContentLoaded', function() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const progressContainer = document.getElementById('progressContainer');
    const progressBar = document.getElementById('progressBar');
    const progressPercent = document.getElementById('progressPercent');
    const fileName = document.getElementById('fileName');
    const progressMessage = document.getElementById('progressMessage');
    const uploadMessages = document.getElementById('uploadMessages');
    const recentFiles = document.getElementById('recentFiles');

    // Charger les fichiers récents
    loadRecentFiles();

    // Gestion du clic sur la zone de drop
    dropZone.addEventListener('click', () => {
        fileInput.click();
    });

    // Gestion de la sélection de fichier
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });

    // Gestion du drag & drop
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('dragover');
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;

        if (files.length > 0) {
            uploadFile(files[0]);
        }
    });

    async function uploadFile(file) {
        // Validation
        const maxSize = 100 * 1024 * 1024; // 100MB
        const allowedTypes = ['.csv', '.json', '.jsonl', '.txt'];
        const fileExt = '.' + file.name.split('.').pop().toLowerCase();

        if (!allowedTypes.includes(fileExt)) {
            showMessage('Type de fichier non supporté. Formats acceptés: CSV, JSON, JSONL, TXT', 'danger');
            return;
        }

        if (file.size > maxSize) {
            showMessage('Fichier trop volumineux. Taille max: 100 MB', 'danger');
            return;
        }

        // Préparation UI
        progressContainer.classList.remove('d-none');
        fileName.textContent = file.name;
        progressBar.style.width = '0%';
        progressPercent.textContent = '0%';
        progressMessage.innerHTML = 'Préparation...';

        try {
            // Upload via API
            progressMessage.innerHTML = 'Upload en cours...';
            
            const result = await API.uploadFile(file);
            
            if (result.success) {
                progressBar.style.width = '100%';
                progressPercent.textContent = '100%';
                progressMessage.innerHTML = '<i class="bi bi-check-circle text-success"></i> Upload terminé';
                
                showMessage(result.message, 'success');
                loadRecentFiles();
                
                // Réinitialiser après 3 secondes
                setTimeout(() => {
                    progressContainer.classList.add('d-none');
                    fileInput.value = '';
                }, 3000);
            } else {
                showMessage(result.error || 'Erreur lors de l\'upload', 'danger');
                progressMessage.innerHTML = '<i class="bi bi-x-circle text-danger"></i> Échec';
            }
            
        } catch (error) {
            showMessage('Erreur de connexion au serveur', 'danger');
            console.error('Upload error:', error);
        }
    }

    async function loadRecentFiles() {
        try {
            const files = await API.getFiles();
            
            if (files.length === 0) {
                recentFiles.innerHTML = `
                    <div class="text-center text-muted py-3">
                        <i class="bi bi-folder-x"></i><br>
                        Aucun fichier uploadé
                    </div>
                `;
                return;
            }

            let html = '';
            files.slice(0, 5).forEach(file => {
                const date = new Date(file.upload_date);
                const formattedDate = date.toLocaleDateString('fr-FR', {
                    day: '2-digit',
                    month: 'short',
                    hour: '2-digit',
                    minute: '2-digit'
                });

                html += `
                    <a href="#" class="list-group-item list-group-item-action">
                        <div class="d-flex w-100 justify-content-between">
                            <h6 class="mb-1">
                                <i class="bi bi-filetype-${file.type}"></i>
                                ${file.name}
                            </h6>
                            <small class="text-muted">${formattedDate}</small>
                        </div>
                        <p class="mb-1 small text-muted">
                            ${Utils.formatBytes(file.size)}
                        </p>
                    </a>
                `;
            });

            recentFiles.innerHTML = html;

        } catch (error) {
            console.error('Erreur chargement fichiers:', error);
        }
    }

    function showMessage(message, type) {
        const alertHTML = `
            <div class="alert alert-${type} alert-dismissible fade show" role="alert">
                <i class="bi bi-${type === 'success' ? 'check-circle' : 'exclamation-triangle'}"></i>
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        uploadMessages.innerHTML = alertHTML;
    }
}); 
