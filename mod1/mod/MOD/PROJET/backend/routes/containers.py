from flask import request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt
import os
from datetime import datetime
from ..models import db, Container, Client
from . import api_bp

# Ensure upload directory exists
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'qrcodes')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@api_bp.route('/containers', methods=['GET'])
@jwt_required()
def get_containers():
    # Get query parameters
    status = request.args.get('status')
    client_id = request.args.get('client_id')
    container_type = request.args.get('type')
    
    # Build query
    query = Container.query
    
    if status:
        query = query.filter(Container.status == status)
    if client_id:
        query = query.filter(Container.client_id == client_id)
    if container_type:
        query = query.filter(Container.container_type == container_type)
    
    containers = query.all()
    return jsonify([container.to_dict() for container in containers])

@api_bp.route('/containers/<int:container_id>', methods=['GET'])
@jwt_required()
def get_container(container_id):
    container = Container.query.get_or_404(container_id)
    return jsonify(container.to_dict())

@api_bp.route('/containers', methods=['POST'])
@jwt_required()
def create_container():
    if not get_jwt().get('is_admin'):
        return jsonify({"msg": "Admin access required"}), 403
    
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['container_number', 'container_type', 'status']
    if not all(field in data for field in required_fields):
        return jsonify({"msg": "Missing required fields"}), 400
    
    # Check if container number already exists
    if Container.query.filter_by(container_number=data['container_number']).first():
        return jsonify({"msg": "Container number already exists"}), 400
    
    # Create new container
    container = Container(
        container_number=data['container_number'],
        container_type=data['container_type'],
        status=data['status']
    )
    
    # Set client if provided
    if 'client_id' in data and data['client_id']:
        client = Client.query.get(data['client_id'])
        if not client:
            return jsonify({"msg": "Client not found"}), 404
        container.client = client
    
    db.session.add(container)
    db.session.commit()
    
    return jsonify({"msg": "Container created successfully", "container": container.to_dict()}), 201

@api_bp.route('/containers/<int:container_id>', methods=['PUT'])
@jwt_required()
def update_container(container_id):
    if not get_jwt().get('is_admin'):
        return jsonify({"msg": "Admin access required"}), 403
    
    container = Container.query.get_or_404(container_id)
    data = request.get_json()
    
    # Update fields if provided
    if 'container_number' in data:
        if container.container_number != data['container_number'] and \
           Container.query.filter_by(container_number=data['container_number']).first():
            return jsonify({"msg": "Container number already exists"}), 400
        container.container_number = data['container_number']
    
    if 'container_type' in data:
        container.container_type = data['container_type']
    
    if 'status' in data:
        container.status = data['status']
    
    if 'client_id' in data:
        if data['client_id']:
            client = Client.query.get(data['client_id'])
            if not client:
                return jsonify({"msg": "Client not found"}), 404
            container.client = client
        else:
            container.client = None
    
    db.session.commit()
    return jsonify({"msg": "Container updated successfully", "container": container.to_dict()})

@api_bp.route('/containers/<int:container_id>', methods=['DELETE'])
@jwt_required()
def delete_container(container_id):
    if not get_jwt().get('is_admin'):
        return jsonify({"error": "Accès refusé"}), 403
    
    container = Container.query.get(container_id)
    if not container:
        return jsonify({"error": "Conteneur non trouvé"}), 404
    
    try:
        db.session.delete(container)
        db.session.commit()
        return jsonify({"message": "Conteneur supprimé avec succès"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Erreur lors de la suppression"}), 500
