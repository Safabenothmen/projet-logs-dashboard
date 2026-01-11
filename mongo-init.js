// mongo-init.js
db = db.getSiblingDB('logs_dashboard');

// Créer les collections
db.createCollection('uploaded_files');
db.createCollection('users');
db.createCollection('system_logs');

// Créer des index
db.uploaded_files.createIndex({ "upload_date": -1 });
db.uploaded_files.createIndex({ "status": 1 });
db.uploaded_files.createIndex({ "type": 1 });

db.system_logs.createIndex({ "timestamp": -1 });
db.system_logs.createIndex({ "event_type": 1 });

db.users.createIndex({ "email": 1 }, { unique: true });

// Créer un utilisateur application
db.createUser({
  user: "app_user",
  pwd: "app_password123",
  roles: [
    {
      role: "readWrite",
      db: "logs_dashboard"
    }
  ]
});

print("✅ Base de données 'logs_dashboard' initialisée avec succès");
