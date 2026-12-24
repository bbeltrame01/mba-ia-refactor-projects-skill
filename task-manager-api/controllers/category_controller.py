from flask import jsonify, request

from database import db
from models.category import Category
from models.task import Task
from utils.constants import DEFAULT_COLOR


def get_categories():
    task_counts = dict(db.session.query(Task.category_id, db.func.count(Task.id)).group_by(Task.category_id).all())
    result = []
    for category in Category.query.all():
        data = category.to_dict()
        data['task_count'] = task_counts.get(category.id, 0)
        result.append(data)
    return jsonify(result), 200


def create_category():
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({'error': 'Dados inválidos'}), 400

    name = data.get('name')
    if not name:
        return jsonify({'error': 'Nome é obrigatório'}), 400

    category = Category(name=name, description=data.get('description', ''),
                        color=data.get('color', DEFAULT_COLOR))
    db.session.add(category)
    db.session.commit()
    return jsonify(category.to_dict()), 201


def update_category(cat_id):
    category = db.session.get(Category, cat_id)
    if not category:
        return jsonify({'error': 'Categoria não encontrada'}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Dados inválidos'}), 400

    for field in ('name', 'description', 'color'):
        if field in data:
            setattr(category, field, data[field])
    db.session.commit()
    return jsonify(category.to_dict()), 200


def delete_category(cat_id):
    category = db.session.get(Category, cat_id)
    if not category:
        return jsonify({'error': 'Categoria não encontrada'}), 404
    db.session.delete(category)
    db.session.commit()
    return jsonify({'message': 'Categoria deletada'}), 200
