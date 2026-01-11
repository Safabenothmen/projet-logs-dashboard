# redis_manager.py - Gestionnaire Redis pour le projet
import redis
import json
import pickle
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import hashlib

load_dotenv()

class RedisManager:
    def __init__(self):
        """Initialise la connexion Redis"""
        self.host = os.getenv('REDIS_HOST', 'localhost')
        self.port = int(os.getenv('REDIS_PORT', 6379))
        self.password = os.getenv('REDIS_PASSWORD', None)
        self.db = int(os.getenv('REDIS_DB', 0))
        
        # Connexion avec timeout et retry
        self.client = redis.Redis(
            host=self.host,
            port=self.port,
            password=self.password,
            db=self.db,
            decode_responses=True,  # Pour les chaînes de caractères
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
            max_connections=10
        )
        
        # Tester la connexion
        self.test_connection()
    
    def test_connection(self):
        """Teste la connexion Redis"""
        try:
            if self.client.ping():
                print(f"✅ Redis connecté: {self.host}:{self.port}")
                return True
        except Exception as e:
            print(f"❌ Erreur connexion Redis: {e}")
            self.client = None
            return False
    
    def is_connected(self):
        """Vérifie si Redis est connecté"""
        try:
            return self.client is not None and self.client.ping()
        except:
            return False
    
    # ==================== GESTION DES FICHIERS ====================
    
    def cache_file_metadata(self, file_id, metadata, ttl=3600):
        """Cache les métadonnées d'un fichier (1h par défaut)"""
        try:
            if not self.is_connected():
                return False
            
            key = f"file:{file_id}"
            self.client.setex(
                key,
                timedelta(seconds=ttl),
                json.dumps(metadata, default=str)
            )
            return True
        except Exception as e:
            print(f"❌ Erreur cache metadata: {e}")
            return False
    
    def get_cached_file_metadata(self, file_id):
        """Récupère les métadonnées d'un fichier depuis le cache"""
        try:
            if not self.is_connected():
                return None
            
            key = f"file:{file_id}"
            data = self.client.get(key)
            
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            print(f"❌ Erreur get cached metadata: {e}")
            return None
    
    def cache_files_list(self, page=1, per_page=10, filters=None, files_data=None, ttl=300):
        """Cache la liste des fichiers paginée (5 minutes)"""
        try:
            if not self.is_connected():
                return False
            
            # Créer une clé unique basée sur les paramètres
            cache_key = self._generate_cache_key('files_list', page, per_page, filters)
            
            self.client.setex(
                cache_key,
                timedelta(seconds=ttl),
                json.dumps(files_data, default=str)
            )
            return True
        except Exception as e:
            print(f"❌ Erreur cache files list: {e}")
            return False
    
    def get_cached_files_list(self, page=1, per_page=10, filters=None):
        """Récupère la liste des fichiers depuis le cache"""
        try:
            if not self.is_connected():
                return None
            
            cache_key = self._generate_cache_key('files_list', page, per_page, filters)
            data = self.client.get(cache_key)
            
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            print(f"❌ Erreur get cached files list: {e}")
            return None
    
    def invalidate_file_cache(self, file_id=None):
        """Invalide le cache des fichiers"""
        try:
            if not self.is_connected():
                return False
            
            if file_id:
                # Supprimer un fichier spécifique
                self.client.delete(f"file:{file_id}")
            
            # Supprimer toutes les listes de fichiers
            keys = self.client.keys("files_list:*")
            if keys:
                self.client.delete(*keys)
            
            # Supprimer les statistiques
            self.client.delete("stats:files")
            self.client.delete("stats:dashboard")
            
            return True
        except Exception as e:
            print(f"❌ Erreur invalidate cache: {e}")
            return False
    
    # ==================== GESTION DES SESSIONS ====================
    
    def create_session(self, user_id, session_data, ttl=86400):
        """Crée une session utilisateur (24h par défaut)"""
        try:
            if not self.is_connected():
                return None
            
            session_id = hashlib.sha256(f"{user_id}{datetime.now()}".encode()).hexdigest()[:32]
            session_key = f"session:{session_id}"
            
            self.client.setex(
                session_key,
                timedelta(seconds=ttl),
                json.dumps({
                    **session_data,
                    'user_id': user_id,
                    'created_at': datetime.now().isoformat(),
                    'last_activity': datetime.now().isoformat()
                })
            )
            
            return session_id
        except Exception as e:
            print(f"❌ Erreur création session: {e}")
            return None
    
    def get_session(self, session_id):
        """Récupère une session"""
        try:
            if not self.is_connected():
                return None
            
            session_key = f"session:{session_id}"
            data = self.client.get(session_key)
            
            if data:
                session_data = json.loads(data)
                # Mettre à jour la dernière activité
                session_data['last_activity'] = datetime.now().isoformat()
                self.client.setex(
                    session_key,
                    timedelta(seconds=86400),  # Réinitialiser le TTL
                    json.dumps(session_data)
                )
                return session_data
            return None
        except Exception as e:
            print(f"❌ Erreur récupération session: {e}")
            return None
    
    def delete_session(self, session_id):
        """Supprime une session"""
        try:
            if not self.is_connected():
                return False
            
            self.client.delete(f"session:{session_id}")
            return True
        except Exception as e:
            print(f"❌ Erreur suppression session: {e}")
            return False
    
    # ==================== QUEUE POUR TRAITEMENT ASYNCHRONE ====================
    
    def enqueue_processing(self, file_id, file_data):
        """Ajoute un fichier à la queue de traitement"""
        try:
            if not self.is_connected():
                return False
            
            queue_item = {
                'file_id': file_id,
                'file_data': file_data,
                'queued_at': datetime.now().isoformat(),
                'status': 'pending'
            }
            
            self.client.rpush(
                'queue:file_processing',
                json.dumps(queue_item)
            )
            return True
        except Exception as e:
            print(f"❌ Erreur enqueue: {e}")
            return False
    
    def dequeue_processing(self):
        """Récupère le prochain fichier à traiter"""
        try:
            if not self.is_connected():
                return None
            
            item = self.client.lpop('queue:file_processing')
            if item:
                return json.loads(item)
            return None
        except Exception as e:
            print(f"❌ Erreur dequeue: {e}")
            return None
    
    def get_queue_length(self):
        """Retourne la longueur de la queue"""
        try:
            if not self.is_connected():
                return 0
            
            return self.client.llen('queue:file_processing')
        except Exception as e:
            print(f"❌ Erreur queue length: {e}")
            return 0
    
    # ==================== STATISTIQUES ET MÉTRIQUES ====================
    
    def increment_upload_counter(self):
        """Incrémente le compteur d'uploads"""
        try:
            if not self.is_connected():
                return False
            
            today = datetime.now().strftime('%Y-%m-%d')
            key = f"stats:uploads:{today}"
            self.client.incr(key)
            self.client.expire(key, 86400 * 7)  # Expire après 7 jours
            
            return True
        except Exception as e:
            print(f"❌ Erreur increment counter: {e}")
            return False
    
    def get_upload_stats(self, days=7):
        """Récupère les statistiques d'upload"""
        try:
            if not self.is_connected():
                return []
            
            stats = []
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                key = f"stats:uploads:{date}"
                count = self.client.get(key) or 0
                stats.append({
                    'date': date,
                    'count': int(count)
                })
            
            return sorted(stats, key=lambda x: x['date'])
        except Exception as e:
            print(f"❌ Erreur get upload stats: {e}")
            return []
    
    def cache_dashboard_stats(self, stats_data, ttl=60):
        """Cache les statistiques du dashboard (1 minute)"""
        try:
            if not self.is_connected():
                return False
            
            self.client.setex(
                'stats:dashboard',
                timedelta(seconds=ttl),
                json.dumps(stats_data, default=str)
            )
            return True
        except Exception as e:
            print(f"❌ Erreur cache dashboard stats: {e}")
            return False
    
    def get_cached_dashboard_stats(self):
        """Récupère les statistiques du dashboard depuis le cache"""
        try:
            if not self.is_connected():
                return None
            
            data = self.client.get('stats:dashboard')
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            print(f"❌ Erreur get cached dashboard stats: {e}")
            return None
    
    # ==================== GESTION DES LOCK (MUTEX) ====================
    
    def acquire_lock(self, lock_name, timeout=10):
        """Acquiert un lock pour éviter les opérations concurrentes"""
        try:
            if not self.is_connected():
                return False
            
            lock_key = f"lock:{lock_name}"
            # Essayer d'acquérir le lock avec un timeout
            return self.client.set(
                lock_key,
                'locked',
                nx=True,  # NX = set seulement si la clé n'existe pas
                ex=timeout  # Expiration automatique
            )
        except Exception as e:
            print(f"❌ Erreur acquire lock: {e}")
            return False
    
    def release_lock(self, lock_name):
        """Libère un lock"""
        try:
            if not self.is_connected():
                return False
            
            self.client.delete(f"lock:{lock_name}")
            return True
        except Exception as e:
            print(f"❌ Erreur release lock: {e}")
            return False
    
    def with_lock(self, lock_name, timeout=10, retry_delay=0.1, max_retries=10):
        """Décorateur pour exécuter du code avec un lock"""
        def decorator(func):
            def wrapper(*args, **kwargs):
                for attempt in range(max_retries):
                    if self.acquire_lock(lock_name, timeout):
                        try:
                            return func(*args, **kwargs)
                        finally:
                            self.release_lock(lock_name)
                    else:
                        if attempt < max_retries - 1:
                            import time
                            time.sleep(retry_delay)
                
                raise Exception(f"Impossible d'acquérir le lock '{lock_name}' après {max_retries} tentatives")
            return wrapper
        return decorator
    
    # ==================== UTILITAIRES ====================
    
    def _generate_cache_key(self, prefix, page, per_page, filters):
        """Génère une clé de cache unique"""
        if filters:
            filter_str = json.dumps(filters, sort_keys=True)
            filter_hash = hashlib.md5(filter_str.encode()).hexdigest()[:8]
            return f"{prefix}:{page}:{per_page}:{filter_hash}"
        return f"{prefix}:{page}:{per_page}"
    
    def flush_all(self):
        """Vide complètement Redis (pour les tests seulement)"""
        try:
            if self.is_connected():
                self.client.flushall()
                print("✅ Redis flushé")
                return True
        except Exception as e:
            print(f"❌ Erreur flush: {e}")
        return False
    
    def get_info(self):
        """Récupère les informations Redis"""
        try:
            if self.is_connected():
                info = self.client.info()
                return {
                    'version': info.get('redis_version'),
                    'memory_used': info.get('used_memory_human'),
                    'connected_clients': info.get('connected_clients'),
                    'total_commands': info.get('total_commands_processed'),
                    'keys_count': self.client.dbsize()
                }
        except Exception as e:
            print(f"❌ Erreur get info: {e}")
        return {}

# Instance globale
redis_manager = RedisManager()
