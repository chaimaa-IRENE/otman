from . import db
from datetime import datetime

class Container(db.Model):
    __tablename__ = 'containers'
    
    id = db.Column(db.Integer, primary_key=True)
    container_number = db.Column(db.String(50), unique=True, nullable=False)
    container_type = db.Column(db.String(20), nullable=False)  # 20ft, 40ft, reefer, etc.
    status = db.Column(db.String(20), nullable=False)  # in_stock, out, maintenance
    entry_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    exit_date = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=True)
    client = db.relationship('Client', back_populates='containers')
    
    def __repr__(self):
        return f'<Container {self.container_number}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'container_number': self.container_number,
            'container_type': self.container_type,
            'status': self.status,
            'entry_date': self.entry_date.isoformat() if self.entry_date else None,
            'exit_date': self.exit_date.isoformat() if self.exit_date else None,
            'client_id': self.client_id,
            'client_name': self.client.name if self.client else None
        }
