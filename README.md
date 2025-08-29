# Application de Gestion de Conteneurs

Une application simple pour gérer des conteneurs et leurs clients, avec une interface web intuitive.

## Fonctionnalités

- Gestion des conteneurs (ajout, modification, suppression)
- Gestion des clients
- Suivi de l'état des conteneurs (en stock, sorti, en maintenance)
- Interface web responsive
- API RESTful

## Installation

1. Assurez-vous d'avoir Python 3.8+ installé
2. Clonez ce dépôt
3. Installez les dépendances :
   ```
   pip install -r requirements.txt
   ```

## Lancement de l'application

1. Exécutez l'application :
   ```
   python app.py
   ```
2. Ouvrez votre navigateur à l'adresse : http://localhost:5000

## Utilisation

### Interface Web
- Accédez à l'application via http://localhost:5000
- Utilisez les boutons pour ajouter des conteneurs et des clients
- Consultez la liste des conteneurs et leur statut

### API Endpoints
- `GET /api/conteneurs` - Liste tous les conteneurs
- `POST /api/conteneurs` - Ajoute un nouveau conteneur
- `GET /api/clients` - Liste tous les clients
- `POST /api/clients` - Ajoute un nouveau client

## Structure du projet

- `app.py` - Application principale
- `templates/` - Fichiers HTML
- `instance/` - Base de données SQLite (créée automatiquement)
- `requirements.txt` - Dépendances Python

## Licence

Ce projet est sous licence MIT.
