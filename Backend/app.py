from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
import os
import json
from datetime import datetime, timedelta
import csv
import io
# Import Redis
from redis_manager import redis_manager
from bson.objectid import ObjectId

# Import du gestionnaire MongoDB
from database import db_manager

# ==================== CONFIGURATION DES CHEMINS ====================
if os.environ.get('DOCKER_ENV') == 'true' or os.path.exists('/.dockerenv'):
    # Environnement Docker
    BACKEND_DIR = '/app/Backend'
    PROJECT_DIR = '/app'
    FRONTEND_DIR = '/app/frontend'
    UPLOAD_FOLDER = '/app/uploads'
    
    # Créer le dossier uploads s'il n'existe pas
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    # Fichiers de logs dans Docker
    LOG_FILES = {
        'transactions': '/app/logs_transactions.csv',
        'user_behavior': '/app/logs_user_behavior.csv',
        'errors': '/app/logs_errors.jsonl',
        'fraud': '/app/logs_fraud.jsonl',
        'performance': '/app/logs_performance.jsonl'
    }
else:
    # Environnement local (développement)
    BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_DIR = os.path.dirname(BACKEND_DIR)
    FRONTEND_DIR = os.path.join(PROJECT_DIR, 'frontend')
    UPLOAD_FOLDER = os.path.join(PROJECT_DIR, 'uploads')
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    LOG_FILES = {
        'transactions': os.path.join(PROJECT_DIR, 'logs_transactions.csv'),
        'user_behavior': os.path.join(PROJECT_DIR, 'logs_user_behavior.csv'),
        'errors': os.path.join(PROJECT_DIR, 'logs_errors.jsonl'),
        'fraud': os.path.join(PROJECT_DIR, 'logs_fraud.jsonl'),
        'performance': os.path.join(PROJECT_DIR, 'logs_performance.jsonl')
    }

# ==================== APPLICATION FLASK ====================
app = Flask(__name__)
CORS(app)

# ==================== FICHIERS DE LOGS ====================
LOG_FILES = {
    'transactions': os.path.join(PROJECT_DIR, 'logs_transactions.csv'),
    'user_behavior': os.path.join(PROJECT_DIR, 'logs_user_behavior.csv'),
    'errors': os.path.join(PROJECT_DIR, 'logs_errors.jsonl'),
    'fraud': os.path.join(PROJECT_DIR, 'logs_fraud.jsonl'),
    'performance': os.path.join(PROJECT_DIR, 'logs_performance.jsonl')
}

# ==================== SIMULATION ELASTICSEARCH ====================
class MockElasticsearch:
    def __init__(self):
        self.logs = []
        self.load_real_data()
    
    def load_real_data(self):
        print("\n" + "="*60)
        print("CHARGEMENT DES DONNÉES DEPUIS TES FICHIERS")
        print("="*60)
        
        total_loaded = 0
        
        # 1. Charger les transactions CSV
        if os.path.exists(LOG_FILES['transactions']):
            count = 0
            with open(LOG_FILES['transactions'], 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    self.logs.append({
                        '_id': f'transaction_{i}',
                        '_source': {
                            '@timestamp': f"{row['timestamp']}:00",
                            'timestamp': row['timestamp'],
                            'log_category': 'transaction',
                            'transaction_id': row['transaction_id'],
                            'user_id': row['user_id'],
                            'product_id': row['product_id'],
                            'product_name': row['product_name'],
                            'quantity': int(row['quantity']),
                            'amount': float(row['amount']),
                            'payment_method': row['payment_method'],
                            'status': row['status'],
                            'error_message': row['error_message'],
                            'country': row['country'],
                            'level': 'INFO' if row['status'] == 'success' else 'ERROR',
                            'message': f"Transaction {row['transaction_id']} - {row['product_name']} - {row['amount']}€ - {row['status']}"
                        }
                    })
                    count += 1
            print(f"✓ Transactions: {count} logs chargés")
            total_loaded += count
        
        # 2. Charger les erreurs JSONL
        if os.path.exists(LOG_FILES['errors']):
            count = 0
            with open(LOG_FILES['errors'], 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            self.logs.append({
                                '_id': f'error_{i}',
                                '_source': {
                                    **data,
                                    'log_category': 'error',
                                    '@timestamp': data.get('timestamp', ''),
                                    'timestamp': data.get('timestamp', ''),
                                    'message': f"{data.get('level', 'ERROR')}: {data.get('error_message', '')} on {data.get('endpoint', '')}"
                                }
                            })
                            count += 1
                        except json.JSONDecodeError:
                            continue
            print(f"✓ Erreurs: {count} logs chargés")
            total_loaded += count
        
        # 3. Charger le comportement utilisateur CSV
        if os.path.exists(LOG_FILES['user_behavior']):
            count = 0
            with open(LOG_FILES['user_behavior'], 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    self.logs.append({
                        '_id': f'behavior_{i}',
                        '_source': {
                            '@timestamp': f"{row['timestamp']}:00",
                            'timestamp': row['timestamp'],
                            'log_category': 'user_behavior',
                            'user_id': row['user_id'],
                            'session_id': row['session_id'],
                            'action': row['action'],
                            'page': row['page'],
                            'product_id': row['product_id'] if row['product_id'] else None,
                            'quantity': int(row['quantity']) if row['quantity'] else None,
                            'duration_seconds': int(row['duration_seconds']) if row['duration_seconds'] else None,
                            'level': 'INFO',
                            'message': f"User {row['user_id']} - {row['action']} on {row['page']}"
                        }
                    })
                    count += 1
            print(f"✓ Comportement utilisateur: {count} logs chargés")
            total_loaded += count
        
        # 4. Charger les logs de performance JSONL
        if os.path.exists(LOG_FILES['performance']):
            count = 0
            with open(LOG_FILES['performance'], 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            self.logs.append({
                                '_id': f'performance_{i}',
                                '_source': {
                                    **data,
                                    'log_category': 'performance',
                                    '@timestamp': data.get('timestamp', ''),
                                    'timestamp': data.get('timestamp', ''),
                                    'message': f"Performance: {data.get('endpoint', '')} - {data.get('response_time_ms', 0)}ms"
                                }
                            })
                            count += 1
                        except json.JSONDecodeError:
                            continue
            print(f"✓ Performance: {count} logs chargés")
            total_loaded += count
        
        # 5. Charger les logs de fraude JSONL
        if os.path.exists(LOG_FILES['fraud']):
            count = 0
            with open(LOG_FILES['fraud'], 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            self.logs.append({
                                '_id': f'fraud_{i}',
                                '_source': {
                                    **data,
                                    'log_category': 'fraud',
                                    '@timestamp': data.get('timestamp', ''),
                                    'timestamp': data.get('timestamp', ''),
                                    'message': f"Fraude détectée: {data.get('suspicious_activity', '')} - Score: {data.get('risk_score', 0)}"
                                }
                            })
                            count += 1
                        except json.JSONDecodeError:
                            continue
            print(f"✓ Fraude: {count} logs chargés")
            total_loaded += count
        
        print(f"\n✅ TOTAL: {total_loaded} logs chargés depuis tes fichiers")
        print("="*60 + "\n")
    
    def search(self, index="*", body=None):
        filtered_logs = self.logs
        
        # Pagination
        from_idx = body.get('from', 0) if body else 0
        size = body.get('size', 10) if body else 10
        
        # Tri par défaut par timestamp
        if not body or 'sort' not in body:
            filtered_logs.sort(key=lambda x: x['_source'].get('@timestamp', ''), reverse=True)
        
        total = len(filtered_logs)
        hits = filtered_logs[from_idx:from_idx + size]
        
        return {
            'hits': {
                'total': {'value': total},
                'hits': hits
            }
        }

es = MockElasticsearch()

# ==================== FONCTIONS HELPER ====================

def validate_file_content(filepath, file_ext):
    """
    Valide le contenu d'un fichier
    Retourne: {'valid': bool, 'error': str, 'line_count': int}
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
            if file_ext == '.csv':
                # IMPORT CSV ICI, pas dans le bloc try interne
                import csv
                import io
                
                # Détecter le délimiteur (virgule ou tabulation)
                lines = content.strip().split('\n')
                if not lines:
                    return {
                        'valid': False,
                        'error': 'Fichier CSV vide',
                        'line_count': 0
                    }
                
                # Détecter le délimiteur
                first_line = lines[0]
                if '\t' in first_line:
                    delimiter = '\t'
                    print("⚠️ Détecté CSV avec tabulations, conversion en virgules")
                else:
                    delimiter = ','
                
                # Validation CSV
                try:
                    # Lire à nouveau avec le bon délimiteur
                    if delimiter == '\t':
                        # Convertir les tabulations en virgules pour le parsing
                        content_converted = content.replace('\t', ',')
                        reader = csv.reader(io.StringIO(content_converted))
                    else:
                        f.seek(0)  # Retourner au début du fichier
                        reader = csv.reader(f)
                    
                    header = next(reader, None)
                    
                    if not header:
                        return {
                            'valid': False,
                            'error': 'Fichier CSV vide ou sans en-tête',
                            'line_count': 0
                        }
                    
                    num_columns = len(header)
                    line_count = 1  # On compte déjà la ligne d'en-tête
                    
                    for i, row in enumerate(reader):
                        if len(row) != num_columns:
                            return {
                                'valid': False,
                                'error': f'Ligne {i+2}: nombre de colonnes incorrect ({len(row)} au lieu de {num_columns})',
                                'line_count': 0
                            }
                        line_count += 1
                        
                        if i >= 100:  # Vérifier seulement les 100 premières lignes
                            break
                    
                    # Compter toutes les lignes (en-tête + données)
                    total_lines = len(lines)
                    
                    return {
                        'valid': True,
                        'error': None,
                        'line_count': total_lines,
                        'delimiter': delimiter
                    }
                    
                except csv.Error as e:
                    return {
                        'valid': False,
                        'error': f'Erreur CSV: {str(e)}',
                        'line_count': 0
                    }
            
            elif file_ext in ['.json', '.jsonl']:
                # Validation JSON/JSONL
                line_count = 0
                for line_num, line in enumerate(content.split('\n'), 1):
                    if line.strip():
                        try:
                            json.loads(line)
                            line_count += 1
                        except json.JSONDecodeError as e:
                            return {
                                'valid': False,
                                'error': f'Ligne {line_num}: JSON invalide - {str(e)}',
                                'line_count': 0
                            }
                
                if line_count == 0:
                    return {
                        'valid': False,
                        'error': 'Fichier JSON vide',
                        'line_count': 0
                    }
                
                return {
                    'valid': True,
                    'error': None,
                    'line_count': line_count
                }
            
            else:
                # Fichier texte simple
                line_count = len(content.split('\n'))
                
                return {
                    'valid': True,
                    'error': None,
                    'line_count': line_count
                }
    
    except Exception as e:
        return {
            'valid': False,
            'error': f'Erreur de lecture: {str(e)}',
            'line_count': 0
        }

        
def inject_file_to_elasticsearch(filepath, file_ext, original_filename):
    new_logs_count = 0
    timestamp_base = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    try:
        if file_ext == '.csv':
            import csv
            import io
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # Détecter le délimiteur
                first_line = content.split('\n')[0] if '\n' in content else content
                if '\t' in first_line:
                    delimiter = '\t'
                    print("📝 CSV avec tabulations détecté, conversion en cours...")
                    # Convertir en mémoire
                    content_converted = content.replace('\t', ',')
                    f_io = io.StringIO(content_converted)
                    reader = csv.DictReader(f_io)
                else:
                    # Retourner au début pour lire avec DictReader
                    f.seek(0)
                    reader = csv.DictReader(f)
                
                for i, row in enumerate(reader):
                    # Nettoyer les valeurs
                    cleaned_row = {}
                    for key, value in row.items():
                        if value is not None:
                            cleaned_row[key.strip()] = value.strip()
                        else:
                            cleaned_row[key.strip()] = ''
                    
                    # Déterminer le niveau de log basé sur le statut
                    status = cleaned_row.get('status', '').lower()
                    level = 'INFO' if status == 'success' else 'ERROR'
                    
                    es.logs.append({
                        '_id': f'upload_{timestamp_base}_{i}',
                        '_source': {
                            '@timestamp': datetime.now().isoformat(),
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'log_category': 'transaction',
                            'level': level,
                            'message': f"Transaction {cleaned_row.get('transaction_id', 'N/A')} - {cleaned_row.get('product_name', 'N/A')} - {cleaned_row.get('amount', 'N/A')}€ - {status}",
                            'upload_filename': original_filename,
                            'upload_source': 'web_interface',
                            **cleaned_row
                        }
                    })
                    new_logs_count += 1
        
        elif file_ext in ['.json', '.jsonl']:
            with open(filepath, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            es.logs.append({
                                '_id': f'upload_{timestamp_base}_{i}',
                                '_source': {
                                    '@timestamp': datetime.now().isoformat(),
                                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                    'log_category': 'upload',
                                    'level': data.get('level', 'INFO'),
                                    'message': data.get('message', f"Upload JSON: {original_filename} - ligne {i+1}"),
                                    'upload_filename': original_filename,
                                    'upload_source': 'web_interface',
                                    **data
                                }
                            })
                            new_logs_count += 1
                        except json.JSONDecodeError:
                            continue
        
        else:
            with open(filepath, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.strip():
                        es.logs.append({
                            '_id': f'upload_{timestamp_base}_{i}',
                            '_source': {
                                '@timestamp': datetime.now().isoformat(),
                                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                'log_category': 'upload',
                                'level': 'INFO',
                                'message': line.strip(),
                                'upload_filename': original_filename,
                                'upload_source': 'web_interface'
                            }
                        })
                        new_logs_count += 1
        
        print(f"✅ {new_logs_count} logs injectés avec succès")
        return new_logs_count
    
    except Exception as e:
        print(f"❌ Erreur injection: {e}")
        import traceback
        traceback.print_exc()
        return 0                  
                    
               

                           
                              
        
       

# ==================== ROUTES STATIQUES ====================
@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/upload')
def serve_upload():
    return send_from_directory(FRONTEND_DIR, 'upload.html')

@app.route('/search')
def serve_search():
    return send_from_directory(FRONTEND_DIR, 'search.html')

@app.route('/results')
def serve_results():
    return send_from_directory(FRONTEND_DIR, 'results.html')

@app.route('/kibana')
def serve_kibana():
    return send_from_directory(FRONTEND_DIR, 'kibana.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(FRONTEND_DIR, filename)

# ==================== API DASHBOARD ====================
@app.route('/api/v1/stats', methods=['GET'])
def get_stats_v1():
    return get_dashboard_stats()


@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    # Essayer de récupérer depuis le cache Redis
    cached_stats = redis_manager.get_cached_dashboard_stats()
    if cached_stats:
        print("📊 Statistiques récupérées depuis Redis cache")
        return jsonify(cached_stats)
    
    try:
        total_logs = len(es.logs)
        today = datetime.now().strftime('%Y-%m-%d')
        
        logs_today = sum(1 for log in es.logs 
                        if today in log['_source'].get('timestamp', '') or 
                           today in log['_source'].get('@timestamp', ''))
        
        logs_errors = sum(1 for log in es.logs 
                         if log['_source'].get('level') in ['ERROR', 'CRITICAL'])
        
        successful_transactions = sum(1 for log in es.logs 
                                     if log['_source'].get('log_category') == 'transaction' 
                                     and log['_source'].get('status') == 'success')
        
        # Récupérer depuis MongoDB
        mongo_stats = db_manager.get_files_stats()
        
        stats_data = {
            'total_logs': total_logs,
            'today_logs': logs_today,
            'error_logs': logs_errors,
            'files_uploaded': mongo_stats.get('total_files', 0),
            'total_logs_uploaded': mongo_stats.get('total_logs', 0),
            'es_connected': True,
            'mongodb_connected': db_manager.is_connected(),
            'redis_connected': redis_manager.is_connected(),
            'successful_transactions': successful_transactions,
            'transactions_count': sum(1 for log in es.logs if log['_source'].get('log_category') == 'transaction'),
            'files_stats': mongo_stats,
            'timestamp': datetime.now().isoformat()
        }
        
        # Mettre en cache Redis (60 secondes)
        redis_manager.cache_dashboard_stats(stats_data, ttl=60)
        
        return jsonify(stats_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/charts', methods=['GET'])
def get_dashboard_charts():
    try:
        transactions_over_time = []
        for i in range(24):
            hour = (datetime.now() - timedelta(hours=23-i)).strftime('%H:00')
            count = sum(1 for log in es.logs 
                       if log['_source'].get('log_category') == 'transaction' and 
                          hour[:2] in log['_source'].get('timestamp', '')[:16])
            transactions_over_time.append({
                'hour': hour,
                'count': count
            })
        
        payment_counts = {}
        for log in es.logs:
            if log['_source'].get('log_category') == 'transaction':
                method = log['_source'].get('payment_method')
                if method:
                    payment_counts[method] = payment_counts.get(method, 0) + 1
        
        payment_methods = [
            {'method': method, 'count': count}
            for method, count in payment_counts.items()
        ]
        
        level_counts = {}
        for log in es.logs:
            level = log['_source'].get('level')
            if level:
                level_counts[level] = level_counts.get(level, 0) + 1
        
        error_levels = [
            {'level': level, 'count': count}
            for level, count in level_counts.items()
        ]
        
        product_counts = {}
        for log in es.logs:
            if log['_source'].get('log_category') == 'transaction':
                product = log['_source'].get('product_name')
                if product:
                    product_counts[product] = product_counts.get(product, 0) + 1
        
        top_products = sorted([
            {'name': product, 'count': count}
            for product, count in product_counts.items()
        ], key=lambda x: x['count'], reverse=True)[:5]
        
        return jsonify({
            'transactions_over_time': transactions_over_time,
            'payment_methods': payment_methods,
            'error_levels': error_levels,
            'top_products': top_products
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== API RECHERCHE ====================
@app.route('/api/v1/search', methods=['GET'])
def search_logs_v1():
    try:
        query = request.args.get('q', '')
        level = request.args.get('level', '')
        service = request.args.get('service', '')
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 50))
        
        print(f"\n🔍 Recherche avec paramètres:")
        print(f"   Query: {query}")
        print(f"   Level: {level}")
        print(f"   Service/Catégorie: {service}")
        print(f"   Page: {page}, Size: {page_size}")
        
        filtered = []
        for log in es.logs:
            source = log['_source']
            include = True
            
            if query:
                query_lower = query.lower()
                found = False
                search_fields = ['message', 'error_message', 'product_name', 
                               'transaction_id', 'user_id', 'endpoint',
                               'suspicious_activity']
                for field in search_fields:
                    value = source.get(field)
                    if value and query_lower in str(value).lower():
                        found = True
                        break
                if not found:
                    for key, value in source.items():
                        if isinstance(value, str) and query_lower in value.lower():
                            found = True
                            break
                if not found:
                    include = False
            
            if level and source.get('level') != level:
                include = False
            
            if service and source.get('log_category') != service:
                include = False
            
            if include:
                filtered.append(log)
        
        print(f"   Résultats: {len(filtered)} logs trouvés")
        
        filtered.sort(key=lambda x: x['_source'].get('@timestamp', '') or 
                                   x['_source'].get('timestamp', ''), 
                      reverse=True)
        
        total = len(filtered)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_logs = filtered[start_idx:end_idx]
        
        logs = []
        for log in paginated_logs:
            source = log['_source']
            logs.append({
                'id': log['_id'],
                'timestamp': source.get('@timestamp') or source.get('timestamp', ''),
                'level': source.get('level', 'INFO'),
                'service': source.get('service', source.get('log_category', '')),
                'message': source.get('message', ''),
                'source': 'Elasticsearch'
            })
        
        return jsonify({
            'logs': logs,
            'total': total,
            'page': page,
            'page_size': page_size,
            'source': 'elasticsearch'
        })
    
    except Exception as e:
        print(f"❌ Erreur recherche: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v1/logs/<log_id>', methods=['GET'])
def get_log_detail_v1(log_id):
    return get_log_detail(log_id)

@app.route('/api/log/<log_id>', methods=['GET'])
def get_log_detail(log_id):
    try:
        for log in es.logs:
            if log['_id'] == log_id:
                return jsonify(log['_source'])
        return jsonify({'error': 'Log not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== API UPLOAD AVEC MONGODB ====================
@app.route('/api/v1/upload', methods=['POST'])
def upload_file_v1():
    return upload_file()
@app.route('/api/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'Aucun fichier fourni'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Nom de fichier vide'
            }), 400
        
        allowed_extensions = {'.csv', '.json', '.jsonl', '.txt'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'error': f'Extension non autorisée. Formats acceptés: {", ".join(allowed_extensions)}'
            }), 400
        
        MAX_SIZE = 100 * 1024 * 1024
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > MAX_SIZE:
            return jsonify({
                'success': False,
                'error': f'Fichier trop volumineux ({file_size / 1024 / 1024:.2f} MB). Maximum: 100 MB'
            }), 400
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = f"{timestamp}_{file.filename}"
        filepath = os.path.join(UPLOAD_FOLDER, safe_filename)
        
        # Sauvegarder le fichier
        file.save(filepath)
        print(f"✅ Fichier sauvegardé: {filepath}")
        
        # Journaliser l'événement
        db_manager.log_system_event(
            event_type="UPLOAD_START",
            message=f"Début de l'upload: {file.filename}",
            metadata={"filename": file.filename, "size": file_size}
        )
        
        # Valider le contenu (NOTE: votre fichier CSV utilise des tabulations, pas des virgules!)
        validation_result = validate_file_content(filepath, file_ext)
        
        if not validation_result['valid']:
            os.remove(filepath)
            db_manager.log_system_event(
                event_type="UPLOAD_FAILED",
                message=f"Échec validation: {validation_result['error']}",
                metadata={"filename": file.filename, "error": validation_result['error']}
            )
            return jsonify({
                'success': False,
                'error': validation_result['error']
            }), 400
        
        print(f"✅ Validation OK: {validation_result['line_count']} lignes")
        
        # Préparer les métadonnées
        file_metadata = {
            'original_filename': file.filename,
            'safe_filename': safe_filename,
            'filepath': filepath,
            'size': file_size,
            'type': file_ext[1:],
            'upload_date': datetime.now(),
            'status': 'uploaded',
            'validation_status': 'valid',
            'line_count': validation_result['line_count'],
            'processing_start': datetime.now(),
            'log_type': request.form.get('log_type', 'auto') if request.form else 'auto',
            'index_name': request.form.get('index_name', 'ecommerce-logs') if request.form else 'ecommerce-logs'
        }
        
        # Sauvegarder dans MongoDB
        file_id = db_manager.save_file_metadata(file_metadata)
        
        if file_id:
            # Mettre à jour le statut
            db_manager.update_file_status(file_id, 'processing')
            
            # VOTRE FICHIER CSV UTILISE DES TABULATIONS, PAS DES VIRGULES!
            # Nous devons adapter l'injection
            new_logs_count = inject_file_to_elasticsearch(filepath, file_ext, file.filename)
            print(f"✅ {new_logs_count} logs injectés dans Elasticsearch")
            
            # Mettre à jour avec le nombre de logs
            db_manager.update_file_status(file_id, 'completed', logs_count=new_logs_count)
            
            # Journaliser la réussite
            db_manager.log_system_event(
                event_type="UPLOAD_SUCCESS",
                message=f"Upload réussi: {file.filename} - {new_logs_count} logs",
                metadata={"filename": file.filename, "logs_count": new_logs_count, "file_id": file_id}
            )
            
            # Récupérer les métadonnées pour la réponse
            saved_metadata = db_manager.get_file_by_id(file_id)
            
            return jsonify({
                'success': True,
                'message': f'Fichier uploadé avec succès! {new_logs_count} logs injectés.',
                'file_id': file_id,
                'filename': safe_filename,
                'filepath': filepath,
                'size': file_size,
                'logs_added': new_logs_count,
                'metadata': saved_metadata  # Déjà converti par db_manager.get_file_by_id()
            }), 200
        else:
            # Fallback si MongoDB n'est pas disponible
            new_logs_count = inject_file_to_elasticsearch(filepath, file_ext, file.filename)
            print(f"⚠️ MongoDB non disponible - logs injectés: {new_logs_count}")
            
            return jsonify({
                'success': True,
                'message': f'Fichier uploadé (mode dégradé)! {new_logs_count} logs injectés.',
                'filename': safe_filename,
                'filepath': filepath,
                'size': file_size,
                'logs_added': new_logs_count,
                'warning': 'MongoDB non disponible - métadonnées non sauvegardées'
            }), 200
    
    except Exception as e:
        print(f"❌ Erreur upload: {e}")
        import traceback
        traceback.print_exc()
        
        db_manager.log_system_event(
            event_type="UPLOAD_ERROR",
            message=f"Erreur upload: {str(e)}",
            metadata={"error": str(e)}
        )
        
        return jsonify({
            'success': False,
            'error': f'Erreur serveur: {str(e)}'
        }), 500    


        
        
        
        
        
       
            
            
   
# ==================== API FICHIERS AVEC MONGODB ====================
@app.route('/api/v1/files', methods=['GET'])
def get_files_v1():
    return get_files()



@app.route('/api/files/<file_id>', methods=['GET'])
def get_file_by_id(file_id):
    try:
        file_data = db_manager.get_file_by_id(file_id)
        
        if file_data:
            file_data['_id'] = str(file_data['_id'])
            return jsonify(file_data), 200
        else:
            return jsonify({'error': 'Fichier non trouvé'}), 404
    
    except Exception as e:
        print(f"❌ Erreur get_file_by_id: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/<file_id>/status', methods=['PUT'])
def update_file_status(file_id):
    try:
        data = request.get_json()
        status = data.get('status')
        logs_count = data.get('logs_count')
        error_message = data.get('error_message')
        
        if not status:
            return jsonify({'error': 'Le statut est requis'}), 400
        
        success = db_manager.update_file_status(
            file_id, 
            status, 
            logs_count=logs_count, 
            error_message=error_message
        )
        
        if success:
            return jsonify({'success': True, 'message': 'Statut mis à jour'}), 200
        else:
            return jsonify({'error': 'Échec de la mise à jour'}), 400
    
    except Exception as e:
        print(f"❌ Erreur update_file_status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v1/files/<filename>/download', methods=['GET'])
def download_file(filename):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'Fichier introuvable'}), 404
        
        # Journaliser le téléchargement
        db_manager.log_system_event(
            event_type="FILE_DOWNLOAD",
            message=f"Téléchargement du fichier: {filename}"
        )
        
        return send_file(filepath, as_attachment=True, download_name=filename)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    try:
        # Récupérer les infos du fichier avant suppression
        file_data = db_manager.get_file_by_id(file_id)
        
        if not file_data:
            return jsonify({'error': 'Fichier non trouvé'}), 404
        
        # Supprimer le fichier physique
        filepath = file_data.get('filepath')
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
            print(f"🗑️ Fichier supprimé: {filepath}")
        
        # Supprimer de MongoDB
        success = db_manager.delete_file(file_id)
        
        if success:
            # Journaliser la suppression
            db_manager.log_system_event(
                event_type="FILE_DELETED",
                message=f"Fichier supprimé: {file_data.get('original_filename')}",
                metadata={"file_id": file_id, "filename": file_data.get('original_filename')}
            )
            
            return jsonify({
                'success': True,
                'message': f'Fichier {file_data.get("original_filename")} supprimé'
            }), 200
        else:
            return jsonify({'error': 'Échec de la suppression'}), 400
    
    except Exception as e:
        print(f"❌ Erreur suppression: {e}")
        db_manager.log_system_event(
            event_type="DELETE_ERROR",
            message=f"Erreur lors de la suppression: {str(e)}"
        )
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/stats', methods=['GET'])
def get_files_statistics():
    try:
        stats = db_manager.get_files_stats()
        return jsonify(stats), 200
    
    except Exception as e:
        print(f"❌ Erreur statistiques: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== API UTILISATEURS ====================
@app.route('/api/users/register', methods=['POST'])
def register_user():
    try:
        data = request.get_json()
        
        required_fields = ['email', 'password', 'name']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Le champ {field} est requis'}), 400
        
        user_data = {
            'email': data['email'],
            'password': data['password'],  # À crypter en production
            'name': data['name'],
            'role': data.get('role', 'user')
        }
        
        user_id = db_manager.create_user(user_data)
        
        if user_id:
            db_manager.log_system_event(
                event_type="USER_REGISTERED",
                message=f"Nouvel utilisateur: {data['email']}",
                user_id=user_id
            )
            
            return jsonify({
                'success': True,
                'message': 'Utilisateur créé avec succès',
                'user_id': user_id
            }), 201
        else:
            return jsonify({'error': 'L\'utilisateur existe déjà'}), 400
    
    except Exception as e:
        print(f"❌ Erreur inscription: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/users/login', methods=['POST'])
def login_user():
    try:
        data = request.get_json()
        
        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email et mot de passe requis'}), 400
        
        user = db_manager.authenticate_user(data['email'], data['password'])
        
        if user:
            db_manager.log_system_event(
                event_type="USER_LOGIN",
                message=f"Connexion utilisateur: {data['email']}",
                user_id=user['_id']
            )
            
            return jsonify({
                'success': True,
                'message': 'Connexion réussie',
                'user': {
                    'id': user['_id'],
                    'email': user['email'],
                    'name': user['name'],
                    'role': user.get('role', 'user')
                }
            }), 200
        else:
            return jsonify({'error': 'Identifiants invalides'}), 401
    
    except Exception as e:
        print(f"❌ Erreur connexion: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== API EXPORT ====================
@app.route('/api/v1/export', methods=['GET'])
def export_csv_v1():
    return export_csv()

@app.route('/api/export/csv', methods=['GET'])
def export_csv():
    try:
        query = request.args.get('q', '')
        level = request.args.get('level', '')
        service = request.args.get('service', '')
        
        filtered_logs = []
        for log in es.logs:
            source = log['_source']
            include = True
            
            if query and query.lower() not in str(source.get('message', '')).lower():
                include = False
            if level and source.get('level') != level:
                include = False
            if service and source.get('log_category') != service:
                include = False
            
            if include:
                filtered_logs.append(source)
        
        if not filtered_logs:
            return jsonify({'error': 'Aucun log à exporter'}), 404
        
        all_fields = set()
        for log in filtered_logs:
            all_fields.update(log.keys())
        
        fieldnames = sorted(all_fields)
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        
        for log in filtered_logs:
            row = {}
            for field in fieldnames:
                value = log.get(field)
                if value is None:
                    row[field] = ''
                elif isinstance(value, (dict, list)):
                    row[field] = json.dumps(value, ensure_ascii=False)
                else:
                    row[field] = str(value)
            writer.writerow(row)
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'logs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        )
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/redis/info', methods=['GET'])
def get_redis_info():
    """Récupère les informations Redis"""
    if not redis_manager.is_connected():
        return jsonify({'error': 'Redis non connecté'}), 500
    
    info = redis_manager.get_info()
    return jsonify(info)

@app.route('/api/redis/stats', methods=['GET'])
def get_redis_stats():
    """Récupère les statistiques Redis"""
    if not redis_manager.is_connected():
        return jsonify({'error': 'Redis non connecté'}), 500
    
    upload_stats = redis_manager.get_upload_stats(days=7)
    queue_length = redis_manager.get_queue_length()
    
    return jsonify({
        'upload_stats': upload_stats,
        'queue_length': queue_length,
        'connected': True
    })

@app.route('/api/redis/flush', methods=['POST'])
def flush_redis():
    """Vide Redis (pour les tests seulement)"""
    if not redis_manager.is_connected():
        return jsonify({'error': 'Redis non connecté'}), 500
    
    success = redis_manager.flush_all()
    return jsonify({'success': success})

@app.route('/api/redis/test', methods=['GET'])
def test_redis():
    """Test de connexion Redis"""
    return jsonify({
        'connected': redis_manager.is_connected(),
        'host': redis_manager.host,
        'port': redis_manager.port
    })
# ==================== API HEALTH ====================
@app.route('/api/health', methods=['GET'])
def health_check():
    mongo_connected = db_manager.is_connected()
    redis_connected = redis_manager.is_connected()
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.1.0',
        'logs_count': len(es.logs),
        'mode': 'simulation',
        'files_loaded': len(LOG_FILES),
        'mongodb_connected': mongo_connected,
        'redis_connected': redis_connected,
        'frontend_path': FRONTEND_DIR,
        'upload_path': UPLOAD_FOLDER,
        'services': {
            'elasticsearch': True,
            'mongodb': mongo_connected,
            'redis': redis_connected,
            'filesystem': True
        }
    })

# ==================== LANCEMENT ====================
if __name__ == '__main__':
    print("=" * 60)
    print("DASHBOARD LOGS E-COMMERCE - FLASK API AVEC MONGODB")
    print("=" * 60)
    print(f"Dossier projet: {PROJECT_DIR}")
    print(f"Dossier backend: {BACKEND_DIR}")
    print(f"Dossier frontend: {FRONTEND_DIR}")
    print(f"Dossier uploads: {UPLOAD_FOLDER}")
    print(f"MongoDB connecté: {db_manager.is_connected()}")
    print("\nURLs disponibles:")
    print(f"  Dashboard:    http://localhost:5000/")
    print(f"  Upload:       http://localhost:5000/upload")
    print(f"  Recherche:    http://localhost:5000/search")
    print(f"  Résultats:    http://localhost:5000/results")
    print(f"  Kibana:       http://localhost:5000/kibana")
    print(f"  API Health:   http://localhost:5000/api/health")
    print(f"  API Stats:    http://localhost:5000/api/dashboard/stats")
    print(f"  API Search:   http://localhost:5000/api/v1/search")
    print(f"  API Upload:   http://localhost:5000/api/upload")
    print(f"  API Files:    http://localhost:5000/api/files")
    print("\nFichiers chargés:")
    for name, path in LOG_FILES.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"  ✓ {name}: {size:,} octets")
        else:
            print(f"  ✗ {name}: NON TROUVÉ")
    print("=" * 60)
    print("\nServeur démarré. Appuyez sur Ctrl+C pour arrêter.\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
