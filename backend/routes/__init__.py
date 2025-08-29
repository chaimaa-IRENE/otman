from flask import Blueprint

# Créer le blueprint principal de l'API
api_bp = Blueprint('api', __name__)

# Importer les routes pour les enregistrer avec le blueprint
from . import containers, clients

# Cette ligne assure que les routes sont correctement enregistrées
# même si elles ne sont pas utilisées directement
__all__ = ['api_bp']
