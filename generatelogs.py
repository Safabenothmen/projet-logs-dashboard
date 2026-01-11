#!/usr/bin/env python3
"""
Générateur de logs pour plateforme e-commerce
Génère des fichiers CSV et JSON Lines (JSONL) pour Logstash
Projet Mini-Projet BigData - IT Business School
"""

import csv
import json
import random
import os
import sys
from datetime import datetime, timedelta

# ==================== FIX: ENCODING POUR LA CONSOLE ====================
# Forcer l'UTF-8 pour éviter les erreurs d'encodage
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None

# Si Faker n'est pas installé, on utilise des données simples
try:
    from faker import Faker
    fake = Faker('fr_FR')
    USE_FAKER = True
except ImportError:
    print("[INFO] Faker n'est pas installe. Installation recommandee: pip3 install faker")
    print("Generation avec donnees simplifiees...\n")
    USE_FAKER = False

# ==================== CONFIGURATION ====================
NUM_TRANSACTIONS = 100
NUM_ERRORS = 20
NUM_USER_ACTIONS = 200
NUM_PERFORMANCE_LOGS = 50
NUM_FRAUD_LOGS = 10

# ==================== DONNEES DE REFERENCE ====================
PRODUCTS = [f"PROD{i:03d}" for i in range(1, 21)]
PRODUCT_NAMES = [
    "Laptop HP", "iPhone 15", "Samsung Galaxy", "PlayStation 5",
    "Nike Air Max", "Adidas Ultraboost", "Levi's Jeans"
]

PAYMENT_METHODS = ['credit_card', 'paypal', 'bank_transfer']
PAYMENT_STATUS = ['success', 'failed', 'pending', 'refunded']

ERROR_CODES = [404, 500, 502, 503, 400, 401]
ERROR_MESSAGES = [
    "Payment gateway timeout",
    "Database connection error",
    "Product not found",
    "Invalid user session",
    "Payment declined by bank",
    "Stock unavailable"
]

USER_ACTIONS = [
    'page_view', 'add_to_cart', 'remove_from_cart',
    'checkout_start', 'checkout_abandoned', 'purchase_complete'
]

PAGES = [
    'homepage', 'product_page', 'cart_page', 'checkout_page',
    'category_page', 'search_results'
]

ENDPOINTS = [
    '/api/products/search', '/api/checkout', '/api/cart/add',
    '/api/user/login', '/api/products/details', '/api/orders'
]

SERVICES = [
    'payment-service', 'inventory-service', 'user-service',
    'order-service'
]

COUNTRIES = ['FR', 'US', 'UK', 'DE', 'ES', 'IT']

# ==================== FONCTIONS UTILITAIRES ====================

def generate_timestamp(days_back=7):
    """Genere un timestamp aleatoire dans les X derniers jours"""
    end = datetime.now()
    start = end - timedelta(days=days_back)
    random_date = start + timedelta(
        seconds=random.randint(0, int((end - start).total_seconds()))
    )
    return random_date

def generate_ip():
    """Genere une adresse IP aleatoire"""
    if USE_FAKER:
        return fake.ipv4()
    return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,255)}"

# ==================== GENERATION DES LOGS ====================

def generate_transactions(filename='logs_transactions.csv'):
    """Genere des logs de transactions e-commerce"""
    print(f"[INFO] Generation de {NUM_TRANSACTIONS} transactions...")
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # En-tetes
            writer.writerow([
                'timestamp', 'transaction_id', 'user_id', 'product_id',
                'product_name', 'quantity', 'amount', 'payment_method',
                'status', 'error_message', 'country'
            ])
            
            for i in range(NUM_TRANSACTIONS):
                timestamp = generate_timestamp().strftime('%Y-%m-%d %H:%M:%S')
                transaction_id = f"TXN{i+1:06d}"
                user_id = f"USER{random.randint(1, 100):04d}"
                product_id = random.choice(PRODUCTS)
                product_name = random.choice(PRODUCT_NAMES)
                quantity = random.randint(1, 5)
                amount = round(random.uniform(10, 500) * quantity, 2)
                payment_method = random.choice(PAYMENT_METHODS)
                country = random.choice(COUNTRIES)
                
                # 85% de succes, 15% d'echecs
                if random.random() < 0.85:
                    status = 'success'
                    error_msg = ''
                else:
                    status = random.choice(['failed', 'pending', 'refunded'])
                    error_msg = random.choice(ERROR_MESSAGES) if status == 'failed' else ''
                
                writer.writerow([
                    timestamp, transaction_id, user_id, product_id,
                    product_name, quantity, amount, payment_method,
                    status, error_msg, country
                ])
        
        print(f"   OK: Fichier cree: {filename}")
        print(f"   Taille: {os.path.getsize(filename)} octets")
        return True
        
    except Exception as e:
        print(f"   ERREUR lors de la creation de {filename}: {e}")
        return False


def generate_errors(filename='logs_errors.jsonl'):
    """
    Genere des logs d'erreurs applicatives en format JSON Lines
    CORRECTION: Chaque ligne = un objet JSON (pas de tableau [])
    """
    print(f"[INFO] Generation de {NUM_ERRORS} logs d'erreurs...")
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for i in range(NUM_ERRORS):
                timestamp = generate_timestamp().isoformat()
                
                # Distribution realiste des niveaux d'erreur
                level_choice = random.random()
                if level_choice < 0.6:
                    level = 'ERROR'
                elif level_choice < 0.9:
                    level = 'WARNING'
                else:
                    level = 'CRITICAL'
                
                error = {
                    "timestamp": timestamp,
                    "level": level,
                    "status_code": random.choice(ERROR_CODES),
                    "endpoint": random.choice(ENDPOINTS),
                    "user_id": f"USER{random.randint(1, 100):04d}",
                    "error_message": random.choice(ERROR_MESSAGES),
                    "service": random.choice(SERVICES),
                    "request_id": f"REQ{i+1:06d}",
                    "ip_address": generate_ip(),
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                }
                
                # Ecrire UNE LIGNE par objet JSON (JSON Lines format)
                f.write(json.dumps(error, ensure_ascii=False) + '\n')
        
        print(f"   OK: Fichier cree: {filename}")
        print(f"   Taille: {os.path.getsize(filename)} octets")
        return True
        
    except Exception as e:
        print(f"   ERREUR lors de la creation de {filename}: {e}")
        return False


def generate_user_behavior(filename='logs_user_behavior.csv'):
    """Genere des logs de comportement utilisateur"""
    print(f"[INFO] Generation de {NUM_USER_ACTIONS} actions utilisateur...")
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'timestamp', 'user_id', 'session_id', 'action',
                'page', 'product_id', 'quantity', 'duration_seconds'
            ])
            
            for i in range(NUM_USER_ACTIONS):
                timestamp = generate_timestamp().strftime('%Y-%m-%d %H:%M:%S')
                user_id = f"USER{random.randint(1, 100):04d}"
                session_id = f"SESS{random.randint(1, 500):06d}"
                action = random.choice(USER_ACTIONS)
                page = random.choice(PAGES)
                duration = random.randint(5, 300)  # secondes
                
                # Product_id et quantity selon l'action
                if action in ['add_to_cart', 'remove_from_cart', 'purchase_complete']:
                    product_id = random.choice(PRODUCTS)
                    quantity = random.randint(1, 5)
                else:
                    product_id = ''
                    quantity = ''
                
                writer.writerow([
                    timestamp, user_id, session_id, action,
                    page, product_id, quantity, duration
                ])
        
        print(f"   OK: Fichier cree: {filename}")
        print(f"   Taille: {os.path.getsize(filename)} octets")
        return True
        
    except Exception as e:
        print(f"   ERREUR lors de la creation de {filename}: {e}")
        return False


def generate_performance(filename='logs_performance.jsonl'):
    """
    Genere des logs de performance en format JSON Lines
    CORRECTION: Chaque ligne = un objet JSON (pas de tableau [])
    """
    print(f"[INFO] Generation de {NUM_PERFORMANCE_LOGS} logs de performance...")
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for i in range(NUM_PERFORMANCE_LOGS):
                timestamp = generate_timestamp().isoformat()
                endpoint = random.choice(ENDPOINTS)
                
                # Temps de reponse realiste selon l'endpoint
                if 'search' in endpoint:
                    response_time = random.randint(100, 2000)
                elif 'checkout' in endpoint or 'payment' in endpoint:
                    response_time = random.randint(500, 3000)
                else:
                    response_time = random.randint(50, 1000)
                
                log = {
                    "timestamp": timestamp,
                    "endpoint": endpoint,
                    "response_time_ms": response_time,
                    "cache_hit": random.choice([True, False]),
                    "status": "success" if response_time < 2000 else "slow",
                    "user_id": f"USER{random.randint(1, 100):04d}",
                    "http_method": random.choice(['GET', 'POST', 'PUT']),
                    "response_size_kb": round(random.uniform(1, 100), 2)
                }
                
                # Ecrire UNE LIGNE par objet JSON
                f.write(json.dumps(log, ensure_ascii=False) + '\n')
        
        print(f"   OK: Fichier cree: {filename}")
        print(f"   Taille: {os.path.getsize(filename)} octets")
        return True
        
    except Exception as e:
        print(f"   ERREUR lors de la creation de {filename}: {e}")
        return False


def generate_fraud_logs(filename='logs_fraud.jsonl'):
    """
    Genere des logs de detection de fraude en format JSON Lines
    CORRECTION: Chaque ligne = un objet JSON (pas de tableau [])
    """
    print(f"[INFO] Generation de {NUM_FRAUD_LOGS} logs de fraude...")
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for i in range(NUM_FRAUD_LOGS):
                timestamp = generate_timestamp().isoformat()
                
                log = {
                    "timestamp": timestamp,
                    "user_id": f"USER{random.randint(1, 100):04d}",
                    "ip_address": generate_ip(),
                    "country": random.choice(COUNTRIES),
                    "suspicious_activity": random.choice([
                        "Multiple failed payment attempts",
                        "Bot-like behavior detected",
                        "Unusual purchase pattern",
                        "VPN/Proxy detected"
                    ]),
                    "risk_score": random.randint(50, 100),
                    "action_taken": random.choice(['blocked', 'flagged', 'manual_review']),
                    "transaction_id": f"TXN{random.randint(1, NUM_TRANSACTIONS):06d}"
                }
                
                # Ecrire UNE LIGNE par objet JSON
                f.write(json.dumps(log, ensure_ascii=False) + '\n')
        
        print(f"   OK: Fichier cree: {filename}")
        print(f"   Taille: {os.path.getsize(filename)} octets")
        return True
        
    except Exception as e:
        print(f"   ERREUR lors de la creation de {filename}: {e}")
        return False


def print_summary():
    """Affiche un resume des fichiers generes"""
    print("\n" + "="*70)
    print("RESUME DES FICHIERS GENERES")
    print("="*70)
    
    files = [
        'logs_transactions.csv',
        'logs_errors.jsonl',
        'logs_user_behavior.csv',
        'logs_performance.jsonl',
        'logs_fraud.jsonl'
    ]
    
    total_size = 0
    for filename in files:
        if os.path.exists(filename):
            size = os.path.getsize(filename)
            total_size += size
            print(f"OK  {filename:30s} -> {size:>10,} octets")
        else:
            print(f"ERR {filename:30s} -> FICHIER MANQUANT")
    
    print(f"\nTaille totale: {total_size:,} octets ({total_size/1024/1024:.2f} MB)")
    print("Periode couverte: 7 derniers jours")
    print("="*70)
    
    print("\n[INFO] IMPORTANT: Les fichiers .jsonl utilisent le format JSON Lines")
    print("      (une ligne = un objet JSON) compatible avec Logstash!")
    
    print("\nPROCHAINES ETAPES:")
    print("   1. Verifier que les fichiers sont bien crees")
    print("   2. Ouvrir un fichier .jsonl pour voir le format")
    print("   3. Utiliser ces fichiers dans votre pipeline Logstash")


# ==================== FONCTION PRINCIPALE ====================

def main():
    """Genere tous les fichiers de logs"""
    print("\n" + "="*70)
    print("GENERATEUR DE LOGS E-COMMERCE")
    print("Mini-Projet BigData - IT Business School")
    print("Format: CSV + JSON Lines (compatible Logstash)")
    print("="*70)
    
    print(f"\nRepertoire: {os.getcwd()}")
    print(f"Configuration:")
    print(f"  - Transactions: {NUM_TRANSACTIONS}")
    print(f"  - Erreurs: {NUM_ERRORS}")
    print(f"  - Actions utilisateur: {NUM_USER_ACTIONS}")
    print(f"  - Performance: {NUM_PERFORMANCE_LOGS}")
    print(f"  - Fraude: {NUM_FRAUD_LOGS}")
    
    try:
        # Generer tous les fichiers
        results = []
        results.append(generate_transactions())
        results.append(generate_errors())
        results.append(generate_user_behavior())
        results.append(generate_performance())
        results.append(generate_fraud_logs())
        
        if all(results):
            print_summary()
        else:
            print("\n[ATTENTION] Certains fichiers n'ont pas pu etre crees.")
            print("Verifiez les erreurs ci-dessus.")
        
    except Exception as e:
        print(f"\nERREUR CRITIQUE: {e}")
        print("Verifiez que vous avez les permissions d'ecriture dans ce dossier.")


if __name__ == "__main__":
    # Forcer l'encodage UTF-8 pour l'environnement
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    main()
