import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv
from datetime import datetime
import time
from bson import ObjectId
import json

# Charger les variables d'environnement
load_dotenv()

class JSONEncoder(json.JSONEncoder):
    """Encodeur JSON personnalisé pour gérer ObjectId et datetime"""
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

class MongoDBManager:
    def __init__(self):
        self.mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/logs_dashboard')
        self.database_name = os.getenv('DATABASE_NAME', 'logs_dashboard')
        self.files_collection = os.getenv('FILES_COLLECTION', 'uploaded_files')
        self.users_collection = os.getenv('USERS_COLLECTION', 'users')
        self.logs_collection = os.getenv('LOGS_COLLECTION', 'system_logs')
        
        self.client = None
        self.db = None
        self.max_retries = 3
        self.retry_delay = 2
        
        self.connect_with_retry()
    
    def connect_with_retry(self):
        """Établir la connexion à MongoDB avec reprise automatique"""
        for attempt in range(self.max_retries):
            try:
                print(f"🔄 Tentative de connexion MongoDB {attempt + 1}/{self.max_retries}...")
                self.client = MongoClient(
                    self.mongodb_uri,
                    serverSelectionTimeoutMS=5000,
                    connectTimeoutMS=10000
                )
                
                # Tester la connexion
                self.client.admin.command('ping')
                self.db = self.client[self.database_name]
                
                print(f"✅ Connecté à MongoDB: {self.database_name}")
                print(f"📊 URI: {self.mongodb_uri.split('@')[0]}@****:****@{self.mongodb_uri.split('@')[1] if '@' in self.mongodb_uri else self.mongodb_uri}")
                
                # Initialiser la base de données
                self.initialize_database()
                
                return True
                
            except Exception as e:
                print(f"❌ Tentative {attempt + 1} échouée: {e}")
                if attempt < self.max_retries - 1:
                    print(f"⏳ Nouvelle tentative dans {self.retry_delay} secondes...")
                    time.sleep(self.retry_delay)
                else:
                    print("⚠️ MongoDB non disponible, mode dégradé activé")
                    self.client = None
                    self.db = None
        
        return False
    
    def initialize_database(self):
        """Initialiser la base de données si nécessaire"""
        try:
            collections = self.db.list_collection_names()
            
            if self.files_collection not in collections:
                self.db.create_collection(self.files_collection)
                print(f"✅ Collection '{self.files_collection}' créée")
            
            if self.users_collection not in collections:
                self.db.create_collection(self.users_collection)
                print(f"✅ Collection '{self.users_collection}' créée")
            
            if self.logs_collection not in collections:
                self.db.create_collection(self.logs_collection)
                print(f"✅ Collection '{self.logs_collection}' créée")
            
            # Créer des index
            self.db[self.files_collection].create_index([("upload_date", -1)])
            self.db[self.files_collection].create_index([("status", 1)])
            self.db[self.files_collection].create_index([("type", 1)])
            
            print("✅ Base de données initialisée avec succès")
            
        except Exception as e:
            print(f"⚠️ Erreur initialisation base de données: {e}")
    
    def is_connected(self):
        """Vérifier si la connexion est active"""
        try:
            if self.client:
                self.client.admin.command('ping')
                return True
        except:
            return False
        return False
    
    # ==================== FONCTIONS HELPER POUR JSON ====================
    
    def convert_document(self, document):
        """Convertir un document MongoDB en dictionnaire JSON-serialisable"""
        if not document:
            return None
        
        # Faire une copie du document
        doc_dict = dict(document)
        
        # Convertir ObjectId en string
        if '_id' in doc_dict and isinstance(doc_dict['_id'], ObjectId):
            doc_dict['_id'] = str(doc_dict['_id'])
        
        # Convertir les dates en ISO format
        for key, value in doc_dict.items():
            if isinstance(value, datetime):
                doc_dict[key] = value.isoformat()
            elif isinstance(value, ObjectId):
                doc_dict[key] = str(value)
        
        return doc_dict
    
    def convert_cursor(self, cursor):
        """Convertir un curseur MongoDB en liste de dictionnaires"""
        result = []
        for doc in cursor:
            result.append(self.convert_document(doc))
        return result
    
    # ==================== OPERATIONS SUR LES FICHIERS ====================
    
    def save_file_metadata(self, file_data):
        """Sauvegarder les métadonnées d'un fichier uploadé"""
        try:
            if not self.is_connected():
                print("⚠️ MongoDB non connecté, utilisation du stockage en mémoire")
                return None
            
            # Ajouter la date de création si absente
            if 'created_at' not in file_data:
                file_data['created_at'] = datetime.now()
            if 'upload_date' not in file_data:
                file_data['upload_date'] = datetime.now()
            
            result = self.db[self.files_collection].insert_one(file_data)
            print(f"✅ Métadonnées sauvegardées avec ID: {result.inserted_id}")
            return str(result.inserted_id)
        
        except Exception as e:
            print(f"❌ Erreur sauvegarde MongoDB: {e}")
            return None
    
    def update_file_status(self, file_id, status, logs_count=None, error_message=None):
        """Mettre à jour le statut d'un fichier"""
        try:
            if not self.is_connected():
                return False
            
            update_data = {
                "status": status,
                "updated_at": datetime.now()
            }
            
            if logs_count is not None:
                update_data["logs_count"] = logs_count
            
            if error_message:
                update_data["error_message"] = error_message
                update_data["processing_end"] = datetime.now()
            
            result = self.db[self.files_collection].update_one(
                {"_id": ObjectId(file_id)},
                {"$set": update_data}
            )
            
            return result.modified_count > 0
        
        except Exception as e:
            print(f"❌ Erreur mise à jour MongoDB: {e}")
            return False
    
    def get_file_by_id(self, file_id):
        """Récupérer un fichier par son ID"""
        try:
            if not self.is_connected():
                return None
            
            return self.convert_document(
                self.db[self.files_collection].find_one({"_id": ObjectId(file_id)})
            )
        
        except Exception as e:
            print(f"❌ Erreur récupération fichier: {e}")
            return None
    
    def get_all_files(self, filters=None, sort_by="upload_date", sort_order=-1, 
                     page=1, per_page=10):
        """Récupérer tous les fichiers avec pagination et filtres"""
        try:
            if not self.is_connected():
                return {"files": [], "total": 0, "page": page, "per_page": per_page, "total_pages": 0}
            
            query = {}
            if filters:
                if "status" in filters and filters["status"]:
                    query["status"] = filters["status"]
                if "type" in filters and filters["type"]:
                    query["type"] = filters["type"]
                if "date_start" in filters and filters["date_start"]:
                    query["upload_date"] = {"$gte": datetime.fromisoformat(filters["date_start"].replace('Z', '+00:00'))}
                if "date_end" in filters and filters["date_end"]:
                    if "upload_date" in query:
                        query["upload_date"]["$lte"] = datetime.fromisoformat(filters["date_end"].replace('Z', '+00:00'))
                    else:
                        query["upload_date"] = {"$lte": datetime.fromisoformat(filters["date_end"].replace('Z', '+00:00'))}
                if "search" in filters and filters["search"]:
                    # Pour la recherche texte simple (sans index text)
                    query["$or"] = [
                        {"original_filename": {"$regex": filters["search"], "$options": "i"}},
                        {"safe_filename": {"$regex": filters["search"], "$options": "i"}}
                    ]
            
            # Compter le total
            total = self.db[self.files_collection].count_documents(query)
            
            # Récupérer avec pagination
            skip = (page - 1) * per_page
            cursor = self.db[self.files_collection].find(query)
            
            # Trier
            if sort_order == 1:
                cursor = cursor.sort(sort_by, 1)  # ASC
            else:
                cursor = cursor.sort(sort_by, -1)  # DESC
            
            # Paginer
            cursor = cursor.skip(skip).limit(per_page)
            
            # Convertir en liste
            files = self.convert_cursor(cursor)
            
            return {
                "files": files,
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": (total + per_page - 1) // per_page
            }
        
        except Exception as e:
            print(f"❌ Erreur récupération fichiers: {e}")
            return {"files": [], "total": 0, "page": page, "per_page": per_page, "total_pages": 0}
    
    def delete_file(self, file_id):
        """Supprimer un fichier de la base de données"""
        try:
            if not self.is_connected():
                return False
            
            result = self.db[self.files_collection].delete_one({"_id": ObjectId(file_id)})
            return result.deleted_count > 0
        
        except Exception as e:
            print(f"❌ Erreur suppression fichier: {e}")
            return False
    
    # ==================== STATISTIQUES ====================
    
    def get_files_stats(self):
        """Obtenir des statistiques sur les fichiers uploadés"""
        try:
            if not self.is_connected():
                return {}
            
            # Statistiques par statut
            pipeline = [
                {
                    "$group": {
                        "_id": "$status",
                        "count": {"$sum": 1},
                        "total_size": {"$sum": "$size"},
                        "total_logs": {"$sum": {"$ifNull": ["$logs_count", 0]}}
                    }
                }
            ]
            
            cursor = self.db[self.files_collection].aggregate(pipeline)
            stats = self.convert_cursor(cursor)
            
            result = {
                "total_files": 0,
                "total_size": 0,
                "total_logs": 0,
                "by_status": {}
            }
            
            for stat in stats:
                status = stat["_id"]
                result["by_status"][status] = {
                    "count": stat["count"],
                    "size": stat["total_size"],
                    "logs": stat["total_logs"]
                }
                result["total_files"] += stat["count"]
                result["total_size"] += stat["total_size"]
                result["total_logs"] += stat["total_logs"]
            
            # Statistiques par type de fichier
            pipeline_type = [
                {
                    "$group": {
                        "_id": "$type",
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            cursor_type = self.db[self.files_collection].aggregate(pipeline_type)
            types_stats = self.convert_cursor(cursor_type)
            
            result["by_type"] = {stat["_id"]: stat["count"] for stat in types_stats}
            
            # Derniers uploads
            cursor_recent = self.db[self.files_collection].find(
                {}, 
                {"original_filename": 1, "upload_date": 1, "status": 1, "size": 1}
            ).sort("upload_date", -1).limit(5)
            
            result["recent_files"] = self.convert_cursor(cursor_recent)
            
            return result
        
        except Exception as e:
            print(f"❌ Erreur statistiques: {e}")
            return {}
    
    # ==================== LOGS SYSTEME ====================
    
    def log_system_event(self, event_type, message, user_id=None, metadata=None):
        """Journaliser un événement système"""
        try:
            if not self.is_connected():
                return False
            
            log_entry = {
                "event_type": event_type,
                "message": message,
                "timestamp": datetime.now(),
                "user_id": user_id,
                "metadata": metadata or {}
            }
            
            self.db[self.logs_collection].insert_one(log_entry)
            return True
        
        except Exception as e:
            print(f"❌ Erreur journalisation: {e}")
            return False
    
    # ==================== GESTION UTILISATEURS ====================
    
    def create_user(self, user_data):
        """Créer un nouvel utilisateur"""
        try:
            if not self.is_connected():
                return None
            
            # Vérifier si l'utilisateur existe déjà
            existing = self.db[self.users_collection].find_one({"email": user_data["email"]})
            if existing:
                return None
            
            user_data["created_at"] = datetime.now()
            user_data["is_active"] = True
            
            result = self.db[self.users_collection].insert_one(user_data)
            return str(result.inserted_id)
        
        except Exception as e:
            print(f"❌ Erreur création utilisateur: {e}")
            return None
    
    def authenticate_user(self, email, password):
        """Authentifier un utilisateur"""
        try:
            if not self.is_connected():
                return None
            
            user = self.db[self.users_collection].find_one({
                "email": email,
                "password": password,
                "is_active": True
            })
            
            if user:
                return self.convert_document(user)
            
            return None
        
        except Exception as e:
            print(f"❌ Erreur authentification: {e}")
            return None

# Instance globale de MongoDBManager
db_manager = MongoDBManager()
