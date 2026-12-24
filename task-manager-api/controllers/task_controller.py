import logging
from datetime import datetime

from flask import jsonify, request
from sqlalchemy.orm import joinedload

from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    DATE_FORMAT, MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, VALID_STATUSES,
)
from utils.time_utils import utc_now

logger = logging.getLogger(__name__)


def _is_number(value):
    return isinstance(value, (int, float))


def _parse_date(value):
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        return None


def _serialize_tags(tags):
    return ','.join(str(tag) for tag in tags) if isinstance(tags, list) else tags


def get_tasks():
    tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()
    now = utc_now()
    result = []
    for task in tasks:
        data = task.to_dict()
        data['overdue'] = task.is_overdue(now)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return jsonify(result), 200


def get_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return jsonify(data), 200


def create_task():
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({'error': 'Dados inválidos'}), 400

    title = data.get('title')
    if not title or not isinstance(title, str):
        return jsonify({'error': 'Título é obrigatório'}), 400
    if len(title) < MIN_TITLE_LENGTH:
        return jsonify({'error': 'Título muito curto'}), 400
    if len(title) > MAX_TITLE_LENGTH:
        return jsonify({'error': 'Título muito longo'}), 400

    status = data.get('status', 'pending')
    priority = data.get('priority', 3)
    user_id = data.get('user_id')
    category_id = data.get('category_id')
    due_date = data.get('due_date')
    tags = data.get('tags')

    if status not in VALID_STATUSES:
        return jsonify({'error': 'Status inválido'}), 400
    if not _is_number(priority) or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        return jsonify({'error': 'Prioridade deve ser entre 1 e 5'}), 400
    if user_id and not db.session.get(User, user_id):
        return jsonify({'error': 'Usuário não encontrado'}), 404
    if category_id and not db.session.get(Category, category_id):
        return jsonify({'error': 'Categoria não encontrada'}), 404

    task = Task(title=title, description=data.get('description', ''), status=status,
                priority=priority, user_id=user_id, category_id=category_id)
    if due_date:
        task.due_date = _parse_date(due_date)
        if task.due_date is None:
            return jsonify({'error': 'Formato de data inválido. Use YYYY-MM-DD'}), 400
    if tags:
        task.tags = _serialize_tags(tags)

    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: %s', task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404

    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({'error': 'Dados inválidos'}), 400

    if 'title' in data:
        title = data['title']
        if not isinstance(title, str) or len(title) < MIN_TITLE_LENGTH:
            return jsonify({'error': 'Título muito curto'}), 400
        if len(title) > MAX_TITLE_LENGTH:
            return jsonify({'error': 'Título muito longo'}), 400
        task.title = title
    if 'description' in data:
        task.description = data['description']
    if 'status' in data:
        if data['status'] not in VALID_STATUSES:
            return jsonify({'error': 'Status inválido'}), 400
        task.status = data['status']
    if 'priority' in data:
        if not _is_number(data['priority']) or not MIN_PRIORITY <= data['priority'] <= MAX_PRIORITY:
            return jsonify({'error': 'Prioridade deve ser entre 1 e 5'}), 400
        task.priority = data['priority']
    if 'user_id' in data:
        if data['user_id'] and not db.session.get(User, data['user_id']):
            return jsonify({'error': 'Usuário não encontrado'}), 404
        task.user_id = data['user_id']
    if 'category_id' in data:
        if data['category_id'] and not db.session.get(Category, data['category_id']):
            return jsonify({'error': 'Categoria não encontrada'}), 404
        task.category_id = data['category_id']
    if 'due_date' in data:
        if data['due_date']:
            task.due_date = _parse_date(data['due_date'])
            if task.due_date is None:
                return jsonify({'error': 'Formato de data inválido'}), 400
        else:
            task.due_date = None
    if 'tags' in data:
        task.tags = _serialize_tags(data['tags'])

    task.updated_at = utc_now()
    db.session.commit()
    logger.info('Task atualizada: %s', task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    query = request.args.get('q', '')
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    user_id = request.args.get('user_id', '')

    tasks = Task.query
    if query:
        tasks = tasks.filter(db.or_(Task.title.like(f'%{query}%'), Task.description.like(f'%{query}%')))
    if status:
        tasks = tasks.filter(Task.status == status)
    try:
        if priority:
            tasks = tasks.filter(Task.priority == int(priority))
        if user_id:
            tasks = tasks.filter(Task.user_id == int(user_id))
    except ValueError:
        return jsonify({'error': 'priority e user_id devem ser numéricos'}), 400

    return jsonify([task.to_dict() for task in tasks.all()]), 200


def task_stats():
    total = Task.query.count()
    counts = dict(db.session.query(Task.status, db.func.count(Task.id)).group_by(Task.status).all())
    now = utc_now()
    overdue = sum(1 for task in Task.query.filter(Task.due_date.isnot(None)).all() if task.is_overdue(now))
    done = counts.get('done', 0)
    return jsonify({
        'total': total,
        'pending': counts.get('pending', 0),
        'in_progress': counts.get('in_progress', 0),
        'done': done,
        'cancelled': counts.get('cancelled', 0),
        'overdue': overdue,
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
    }), 200
