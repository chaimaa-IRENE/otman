from app import app, db
from backend.models import Message

def migrate():
    with app.app_context():
        # Créer la table des messages si elle n'existe pas
        if not hasattr(Message, '__table__') or not Message.__table__.exists(db.engine):
            print("Création de la table 'messages'...")
            db.create_all()
            print("Table 'messages' créée avec succès!")
        else:
            print("La table 'messages' existe déjà.")

if __name__ == '__main__':
    migrate()
