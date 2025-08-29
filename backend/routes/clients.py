from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from ..models import db, Client, Container
from . import api_bp

@api_bp.route('/clients', methods=['GET'])
@jwt_required()
def get_clients():
    clients = Client.query.all()
    return jsonify([client.to_dict() for client in clients])

@api_bp.route('/clients/<int:client_id>', methods=['GET'])
@jwt_required()
def get_client(client_id):
    client = Client.query.get_or_404(client_id)
    return jsonify(client.to_dict())

@api_bp.route('/clients', methods=['POST'])
@jwt_required()
def create_client():
    if not get_jwt().get('is_admin'):
        return jsonify({"msg": "Admin access required"}), 403
    
    data = request.get_json()
    
    # Validate required fields
    if 'name' not in data:
        return jsonify({"msg": "Name is required"}), 400
    
    # Check if client with same name already exists
    if Client.query.filter_by(name=data['name']).first():
        return jsonify({"msg": "Client with this name already exists"}), 400
    
    # Create client
    client = Client(
        name=data['name'],
        company=data.get('company'),
        address=data.get('address'),
        phone=data.get('phone'),
        email=data.get('email')
    )
    
    db.session.add(client)
    db.session.commit()
    
    return jsonify(client.to_dict()), 201

@api_bp.route('/clients/<int:client_id>', methods=['PUT'])
@jwt_required()
def update_client(client_id):
    if not get_jwt().get('is_admin'):
        return jsonify({"msg": "Admin access required"}), 403
    
    client = Client.query.get_or_404(client_id)
    data = request.get_json()
    
    # Update fields if provided
    if 'name' in data and data['name'] != client.name:
        if Client.query.filter(Client.name == data['name']).first():
            return jsonify({"msg": "Client with this name already exists"}), 400
        client.name = data['name']
    
    if 'company' in data:
        client.company = data['company']
    if 'address' in data:
        client.address = data['address']
    if 'phone' in data:
        client.phone = data['phone']
    if 'email' in data:
        client.email = data['email']
    
    db.session.commit()
    return jsonify(client.to_dict())

@api_bp.route('/clients/<int:client_id>', methods=['DELETE'])
@jwt_required()
def delete_client(client_id):
    if not get_jwt().get('is_admin'):
        return jsonify({"msg": "Admin access required"}), 403
    
    client = Client.query.get_or_404(client_id)
    
    # Check if client has containers
    if Container.query.filter_by(client_id=client_id).count() > 0:
        return jsonify({
            "msg": "Cannot delete client with associated containers. Please reassign or delete the containers first."
        }), 400
    
    db.session.delete(client)
    db.session.commit()
    
    return jsonify({"msg": "Client deleted successfully"}), 200

@api_bp.route('/clients/<int:client_id>/containers', methods=['GET'])
@jwt_required()
def get_client_containers(client_id):
    # Verify client exists
    Client.query.get_or_404(client_id)
    
    containers = Container.query.filter_by(client_id=client_id).all()
    return jsonify([container.to_dict() for container in containers])
