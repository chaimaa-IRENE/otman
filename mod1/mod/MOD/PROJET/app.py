from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from datetime import datetime
import os
import io
import qrcode
from flask import send_file
from backend.models.message import Message
from sqlalchemy import text

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev_key_simple_mais_securisee_123!'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///containers.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configuration de Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

db = SQLAlchemy(app)

# Injecte la date actuelle dans tous les templates
@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}

# Modèles de données
class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    entreprise = db.Column(db.String(100))
    telephone = db.Column(db.String(20))
    email = db.Column(db.String(100))

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'entreprise': self.entreprise,
            'telephone': self.telephone,
            'email': self.email
        }

class Conteneur(db.Model):
    __tablename__ = 'conteneur'
    
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(50), unique=True, nullable=False)
    type_conteneur = db.Column(db.String(20), nullable=False)
    statut = db.Column(db.String(20), default='en_stock')
    date_entree = db.Column(db.DateTime, default=datetime.utcnow)
    date_sortie = db.Column(db.DateTime, nullable=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    
    # Relation avec le client
    client = db.relationship('Client', backref=db.backref('conteneurs', lazy=True))
    
    def to_dict(self):
        return {
            'id': self.id,
            'numero': self.numero,
            'type_conteneur': self.type_conteneur,
            'statut': self.statut,
            'date_entree': self.date_entree.isoformat() if self.date_entree else None,
            'date_sortie': self.date_sortie.isoformat() if self.date_sortie else None,
            'client_id': self.client_id,
            'client_nom': self.client.nom if self.client else None
        }

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<User {self.username}>'

# Chargement de l'utilisateur
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes d'authentification
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and user.password == password:  # En production, utilisez un hachage de mot de passe
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        
        flash('Identifiants invalides', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Protection des routes
@app.before_request
def require_login():
    allowed_routes = ['login', 'static']
    if request.endpoint not in allowed_routes and not current_user.is_authenticated:
        return redirect(url_for('login', next=request.endpoint))

# Routes principales
@app.route('/')
@login_required
def index():
    # Récupérer les statistiques pour le tableau de bord
    stats = {
        'total_conteneurs': Conteneur.query.count(),
        'conteneurs_disponibles': Conteneur.query.filter_by(statut='en_stock').count(),
        'conteneurs_maintenance': Conteneur.query.filter_by(statut='maintenance').count(),
        'total_clients': Client.query.count()
    }
    
    # Récupérer les 5 derniers conteneurs avec les informations du client
    derniers_conteneurs = Conteneur.query.\
        outerjoin(Client).\
        order_by(Conteneur.date_entree.desc()).\
        limit(5).\
        all()
    
    return render_template(
        'index.html',
        stats=stats,
        derniers_conteneurs=derniers_conteneurs
    )

@app.route('/conteneurs')
@login_required
def liste_conteneurs():
    # Récupérer les paramètres de filtrage
    statut = request.args.get('statut')
    type_conteneur = request.args.get('type')
    client_id = request.args.get('client_id')
    
    # Construire la requête avec les filtres
    query = Conteneur.query
    
    if statut:
        query = query.filter_by(statut=statut)
    if type_conteneur:
        query = query.filter_by(type_conteneur=type_conteneur)
    if client_id:
        query = query.filter_by(client_id=client_id)
    
    # Trier par date d'entrée décroissante par défaut
    conteneurs = query.order_by(Conteneur.date_entree.desc()).all()
    
    # Si c'est une requête AJAX, retourner du JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify([{
            'id': c.id,
            'numero': c.numero,
            'type_conteneur': c.type_conteneur,
            'statut': c.statut,
            'date_entree': c.date_entree.isoformat() if c.date_entree else None,
            'date_sortie': c.date_sortie.isoformat() if c.date_sortie else None,
            'client_id': c.client_id,
            'client_nom': c.client.nom if c.client else None
        } for c in conteneurs])
    
    # Récupérer les clients pour le filtre
    clients = Client.query.order_by(Client.nom).all()
    
    # Log pour débogage
    print("=== DEBUG - Données des conteneurs ===")
    for c in conteneurs:
        print(f"ID: {c.id}, Numéro: {c.numero}, Type: {c.type_conteneur}, Statut: {c.statut}")
    
    # Rendre le template avec les données
    return render_template('conteneurs_liste.html',
                         conteneurs=conteneurs,
                         clients=clients,
                         statut_courant=statut,
                         type_courant=type_conteneur,
                         client_courant=int(client_id) if client_id and client_id.isdigit() else None)

# Routes pour l'API REST
@app.route('/api/conteneurs', methods=['GET'])
@login_required
def get_conteneurs():
    conteneurs = Conteneur.query.all()
    return jsonify([{
        'id': c.id,
        'numero': c.numero,
        'type': c.type_conteneur,
        'statut': c.statut,
        'date_entree': c.date_entree.isoformat() if c.date_entree else None,
        'date_sortie': c.date_sortie.isoformat() if c.date_sortie else None,
        'client_id': c.client_id
    } for c in conteneurs])

@app.route('/api/conteneurs/<int:id>', methods=['GET'])
@login_required
def get_conteneur(id):
    conteneur = Conteneur.query.get_or_404(id)
    return jsonify({
        'id': conteneur.id,
        'numero': conteneur.numero,
        'type': conteneur.type_conteneur,
        'statut': conteneur.statut,
        'date_entree': conteneur.date_entree.isoformat() if conteneur.date_entree else None,
        'date_sortie': conteneur.date_sortie.isoformat() if conteneur.date_sortie else None,
        'client_id': conteneur.client_id
    })

# Route pour gérer la soumission du formulaire (AJAX)
@app.route('/api/conteneurs', methods=['POST'])
@login_required
def ajouter_conteneur():
    data = request.get_json()
    
    # Validation des données requises
    if not data.get('numero'):
        return jsonify({'message': 'Le numéro du conteneur est obligatoire'}), 400
        
    try:
        # Vérifier si le numéro de conteneur existe déjà
        existing = Conteneur.query.filter_by(numero=data['numero']).first()
        if existing:
            return jsonify({'message': 'Un conteneur avec ce numéro existe déjà'}), 400
            
        # Création du conteneur
        conteneur = Conteneur(
            numero=data['numero'],
            type_conteneur=data.get('type_conteneur', '20_pieds'),
            statut=data.get('statut', 'en_stock'),
            client_id=data.get('client_id'),
            date_entree=datetime.strptime(data['date_entree'], '%Y-%m-%d') if data.get('date_entree') else None,
            date_sortie=datetime.strptime(data['date_sortie'], '%Y-%m-%d') if data.get('date_sortie') else None
        )
        
        db.session.add(conteneur)
        db.session.commit()
        
        return jsonify({
            'message': 'Conteneur ajouté avec succès',
            'id': conteneur.id
        }), 201
        
    except ValueError as e:
        db.session.rollback()
        return jsonify({'message': f'Format de date invalide: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Erreur lors de l\'ajout: {str(e)}'}), 500

# Route pour la mise à jour d'un conteneur existant
@app.route('/api/conteneurs/<int:conteneur_id>', methods=['PUT'])
@login_required
def modifier_conteneur(conteneur_id):
    conteneur = Conteneur.query.get_or_404(conteneur_id)
    data = request.get_json()
    
    try:
        # Vérifier si le numéro est modifié et s'il existe déjà
        if 'numero' in data and data['numero'] != conteneur.numero:
            existing = Conteneur.query.filter_by(numero=data['numero']).first()
            if existing:
                return jsonify({'message': 'Un conteneur avec ce numéro existe déjà'}), 400
        
        # Mise à jour des champs
        if 'numero' in data:
            conteneur.numero = data['numero']
        if 'type_conteneur' in data:
            conteneur.type_conteneur = data['type_conteneur']
        if 'statut' in data:
            conteneur.statut = data['statut']
        if 'client_id' in data:
            conteneur.client_id = data['client_id']
        if 'date_entree' in data:
            conteneur.date_entree = datetime.strptime(data['date_entree'], '%Y-%m-%d') if data['date_entree'] else None
        if 'date_sortie' in data:
            conteneur.date_sortie = datetime.strptime(data['date_sortie'], '%Y-%m-%d') if data['date_sortie'] else None
        
        db.session.commit()
        
        return jsonify({
            'message': 'Conteneur mis à jour avec succès'
        }), 200
        
    except ValueError as e:
        db.session.rollback()
        return jsonify({'message': f'Format de date invalide: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Erreur lors de la mise à jour: {str(e)}'}), 500

# Route pour supprimer un conteneur
@app.route('/api/conteneurs/<int:conteneur_id>', methods=['DELETE'])
@login_required
def supprimer_conteneur(conteneur_id):
    try:
        print(f"Tentative de suppression du conteneur ID: {conteneur_id}")
        
        # Désactiver temporairement les contraintes de clé étrangère
        db.session.execute(text('PRAGMA foreign_keys = OFF'))
        db.session.commit()
        
        # Supprimer d'abord les messages associés
        try:
            db.session.execute(text('DELETE FROM message WHERE container_id = :id'), {'id': conteneur_id})
            db.session.commit()
            print("Messages associés supprimés")
        except Exception as e:
            db.session.rollback()
            print(f"Aucun message à supprimer ou erreur: {str(e)}")
        
        # Supprimer le conteneur
        conteneur = Conteneur.query.get(conteneur_id)
        if not conteneur:
            db.session.execute(text('PRAGMA foreign_keys = ON'))
            db.session.commit()
            return jsonify({"success": False, "error": "Conteneur non trouvé"}), 404
        
        db.session.delete(conteneur)
        db.session.commit()
        
        # Réactiver les contraintes
        db.session.execute(text('PRAGMA foreign_keys = ON'))
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Conteneur supprimé avec succès"
        }), 200
        
    except Exception as e:
        db.session.rollback()
        try:
            db.session.execute(text('PRAGMA foreign_keys = ON'))
            db.session.commit()
        except:
            pass
            
        error_msg = f"Erreur lors de la suppression: {str(e)}"
        print(error_msg)
        return jsonify({
            "success": False,
            "error": error_msg
        }), 500

@app.route('/api/clients', methods=['GET'])
@login_required
def get_clients():
    clients = Client.query.all()
    return jsonify([{
        'id': c.id,
        'nom': c.nom,
        'entreprise': c.entreprise,
        'email': c.email,
        'telephone': c.telephone,
        'nb_conteneurs': len(c.conteneurs)
    } for c in clients])

@app.route('/api/clients/<int:id>', methods=['GET'])
@login_required
def get_client(id):
    client = Client.query.get_or_404(id)
    return jsonify({
        'id': client.id,
        'nom': client.nom,
        'entreprise': client.entreprise,
        'email': client.email,
        'telephone': client.telephone,
        'nb_conteneurs': len(client.conteneurs)
    })

@app.route('/api/clients', methods=['POST'])
@login_required
def ajouter_client():
    data = request.json
    
    nouveau_client = Client(
        nom=data['nom'],
        entreprise=data.get('entreprise'),
        email=data.get('email'),
        telephone=data.get('telephone')
    )
    
    db.session.add(nouveau_client)
    db.session.commit()
    
    return jsonify({'message': 'Client ajouté avec succès', 'id': nouveau_client.id}), 201

@app.route('/api/clients/<int:id>', methods=['PUT'])
@login_required
def modifier_client(id):
    client = Client.query.get_or_404(id)
    data = request.json
    
    if 'nom' in data:
        client.nom = data['nom']
    if 'entreprise' in data:
        client.entreprise = data['entreprise']
    if 'email' in data:
        client.email = data['email']
    if 'telephone' in data:
        client.telephone = data['telephone']
    
    db.session.commit()
    return jsonify({'message': 'Client mis à jour avec succès'})

@app.route('/api/clients/<int:id>', methods=['DELETE'])
@login_required
def supprimer_client(id):
    client = Client.query.get_or_404(id)
    
    # Vérifier si le client a des conteneurs
    if client.conteneurs:
        return jsonify({
            'message': 'Impossible de supprimer ce car il a des conteneurs associés',
            'nb_conteneurs': len(client.conteneurs)
        }), 400
    
    db.session.delete(client)
    db.session.commit()
    return jsonify({'message': 'Client supprimé avec succès'})

# Route pour le tableau de bord
@app.route('/api/dashboard')
@login_required
def dashboard():
    # Récupérer les statistiques globales
    total_containers = Conteneur.query.count()
    available_containers = Conteneur.query.filter_by(statut='en_stock').count()
    maintenance_containers = Conteneur.query.filter_by(statut='maintenance').count()
    total_clients = Client.query.count()
    
    # Statistiques par statut
    status_stats = db.session.query(
        Conteneur.statut, 
        db.func.count(Conteneur.id)
    ).group_by(Conteneur.statut).all()
    
    # Statistiques par type de conteneur
    type_stats = db.session.query(
        Conteneur.type_conteneur, 
        db.func.count(Conteneur.id)
    ).group_by(Conteneur.type_conteneur).all()
    
    # Derniers conteneurs ajoutés (les 5 plus récents)
    recent_containers = Conteneur.query.\
        outerjoin(Client).\
        order_by(Conteneur.date_entree.desc()).\
        limit(5).\
        with_entities(
            Conteneur.id,
            Conteneur.numero,
            Conteneur.type_conteneur.label('type'),
            Conteneur.statut,
            Conteneur.date_entree,
            Client.nom.label('client_nom')
        ).all()
    
    # Préparer les données pour les graphiques
    status_labels = []
    status_data = []
    for statut, count in status_stats:
        status_labels.append(statut.replace('_', ' ').title())
        status_data.append(count)
    
    type_labels = []
    type_data = []
    for type_conteneur, count in type_stats:
        type_labels.append(type_conteneur.replace('_', ' ').title())
        type_data.append(count)
    
    return jsonify({
        'stats': {
            'totalContainers': total_containers,
            'availableContainers': available_containers,
            'maintenanceContainers': maintenance_containers,
            'totalClients': total_clients
        },
        'charts': {
            'status': {
                'labels': status_labels,
                'data': status_data
            },
            'types': {
                'labels': type_labels,
                'data': type_data
            }
        },
        'recentContainers': [
            {
                'id': c.id,
                'numero': c.numero,
                'type': c.type,
                'statut': c.statut,
                'date_entree': c.date_entree.isoformat(),
                'client_nom': c.client_nom
            } for c in recent_containers
        ]
    })

# Routes pour l'interface web des clients
@app.route('/clients')
@login_required
def liste_clients():
    # Récupérer le paramètre de recherche si présent
    search = request.args.get('q', '').lower()
    
    # Construire la requête de base
    query = Client.query
    
    # Appliquer le filtre de recherche si nécessaire
    if search:
        query = query.filter(
            db.or_(
                Client.nom.ilike(f'%{search}%'),
                Client.entreprise.ilike(f'%{search}%'),
                Client.email.ilike(f'%{search}%'),
                Client.telephone.ilike(f'%{search}%')
            )
        )
    
    # Trier par nom par défaut
    clients = query.order_by(Client.nom).all()
    
    # Si c'est une requête AJAX, retourner du JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify([{
            'id': c.id,
            'nom': c.nom,
            'entreprise': c.entreprise,
            'email': c.email,
            'telephone': c.telephone,
            'nb_conteneurs': len(c.conteneurs)
        } for c in clients])
    
    # Sinon, rendre le template HTML
    return render_template('clients_liste.html', clients=clients)

@app.route('/clients/ajouter', methods=['GET'])
@app.route('/clients/editer/<int:client_id>', methods=['GET'])
@login_required
def formulaire_client(client_id=None):
    # Récupérer le client si en mode édition
    client = None
    if client_id:
        client = Client.query.get_or_404(client_id)
    
    # Si c'est une requête AJAX, retourner les données du client en JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        if client:
            return jsonify({
                'id': client.id,
                'nom': client.nom,
                'entreprise': client.entreprise,
                'email': client.email,
                'telephone': client.telephone
            })
        return jsonify({})
    
    # Sinon, rendre le formulaire HTML
    return render_template('client_form.html', client_id=client_id if client else None)

# Route pour afficher le formulaire d'ajout/modification de conteneur
@app.route('/conteneurs/ajouter', methods=['GET'])
@app.route('/conteneurs/modifier/<int:conteneur_id>', methods=['GET'])
@login_required
def formulaire_conteneur(conteneur_id=None):
    conteneur = None
    if conteneur_id:
        conteneur = Conteneur.query.get_or_404(conteneur_id)
    
    # Récupérer la liste des clients pour le menu déroulant
    clients = Client.query.order_by(Client.nom).all()
    
    return render_template('conteneur_form.html', 
                         conteneur=conteneur,
                         clients=clients,
                         conteneur_id=conteneur_id if conteneur_id else None)

# Nouvelle route pour afficher la page des QR codes
@app.route('/qrcodes')
@login_required
def afficher_qrcodes():
    conteneurs = Conteneur.query.all()
    return render_template('qrcodes.html', containers=conteneurs)

# Route pour générer un QR code pour un conteneur spécifique
@app.route('/qrcode/<int:container_id>')
def qr_code(container_id):
    conteneur = Conteneur.query.get_or_404(container_id)
    
    # Créer un objet QRCode
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    
    # Les données à encoder dans le QR code
    data = f"Numéro: {conteneur.numero}\nType: {conteneur.type_conteneur}\nStatut: {conteneur.statut}"
    
    qr.add_data(data)
    qr.make(fit=True)
    
    # Créer une image QR code
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Sauvegarder l'image dans un buffer
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

# Route pour déboguer la structure de la base de données
@app.route('/debug/db')
@login_required
def debug_db():
    """Affiche des informations de débogage sur la base de données"""
    from sqlalchemy import inspect
    
    # Vérifier la structure des tables
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    
    db_info = {
        'tables': {},
        'conteneurs_columns': [],
        'messages_columns': [],
        'conteneurs_count': db.session.query(Conteneur).count(),
        'messages_count': db.session.execute('SELECT COUNT(*) FROM messages').scalar() if 'messages' in tables else 0,
        'foreign_keys': []
    }
    
    # Obtenir les colonnes de chaque table
    for table_name in tables:
        db_info['tables'][table_name] = [column['name'] for column in inspector.get_columns(table_name)]
    
    # Vérifier les contraintes de clé étrangère
    if 'messages' in tables:
        db_info['foreign_keys'] = [
            f"{fk['referred_table']}.{fk['referred_columns'][0]} -> {table}.{column}"
            for table in tables
            for fk in inspector.get_foreign_keys(table)
            for column in fk['constrained_columns']
        ]
    
    return jsonify(db_info)

# Route pour le chatbot
@app.route('/chat')
@login_required
def chat():
    return render_template('chat.html')

# Route pour l'API du chatbot
@app.route('/api/chat', methods=['POST'])
@login_required
def chat_api():
    data = request.json
    message = data.get('message', '').strip().upper()
    
    # Recherche du conteneur par numéro
    conteneur = Conteneur.query.filter_by(numero=message).first()
    
    if conteneur:
        response = {
            'status': 'success',
            'message': f"Conteneur trouvé :\n"
                     f"Numéro: {conteneur.numero}\n"
                     f"Type: {conteneur.type_conteneur}\n"
                     f"Statut: {conteneur.statut.replace('_', ' ').title()}\n"
                     f"Date d'entrée: {conteneur.date_entree.strftime('%d/%m/%Y')}"
        }
        if conteneur.client:
            response['message'] += f"\nClient: {conteneur.client.nom}"
    else:
        response = {
            'status': 'error',
            'message': 'Aucun conteneur trouvé avec ce numéro. Veuillez vérifier le numéro et réessayer.'
        }
    
    return jsonify(response)

# Importer le blueprint API
from backend.routes import api_bp

# Enregistrer le blueprint API
app.register_blueprint(api_bp, url_prefix='/api')

# Créer les tables de la base de données et ajouter un utilisateur admin par défaut
with app.app_context():
    db.create_all()
    # Créer un utilisateur admin par défaut (à supprimer en production)
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password='admin123', is_admin=True)
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
