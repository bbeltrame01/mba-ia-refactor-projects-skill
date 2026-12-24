from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import HIGH_PRIORITY_MAX, RECENT_DAYS
from utils.time_utils import utc_now

PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
STATUSES = ('pending', 'in_progress', 'done', 'cancelled')


def _completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def summary():
    now = utc_now()
    seven_days_ago = now - timedelta(days=RECENT_DAYS)
    tasks = Task.query.all()  # carregado uma única vez; todas as métricas derivam daqui

    by_status = {status: 0 for status in STATUSES}
    by_priority = {label: 0 for label in PRIORITY_LABELS.values()}
    per_user = {}
    overdue_list = []
    recent_created = recent_done = 0

    for task in tasks:
        if task.status in by_status:
            by_status[task.status] += 1
        if task.priority in PRIORITY_LABELS:
            by_priority[PRIORITY_LABELS[task.priority]] += 1
        if task.is_overdue(now):
            overdue_list.append({
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': (now - task.due_date).days,
            })
        if task.created_at and task.created_at >= seven_days_ago:
            recent_created += 1
        if task.status == 'done' and task.updated_at and task.updated_at >= seven_days_ago:
            recent_done += 1
        stats = per_user.setdefault(task.user_id, [0, 0])
        stats[0] += 1
        stats[1] += 1 if task.status == 'done' else 0

    user_stats = []
    for user in User.query.all():
        total, completed = per_user.get(user.id, [0, 0])
        user_stats.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': _completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': len(tasks),
            'total_users': User.query.count(),
            'total_categories': Category.query.count(),
        },
        'tasks_by_status': by_status,
        'tasks_by_priority': by_priority,
        'overdue': {'count': len(overdue_list), 'tasks': overdue_list},
        'recent_activity': {
            'tasks_created_last_7_days': recent_created,
            'tasks_completed_last_7_days': recent_done,
        },
        'user_productivity': user_stats,
    }


def user_report(user):
    tasks = Task.query.filter_by(user_id=user.id).all()
    now = utc_now()
    total = len(tasks)
    counts = {status: sum(1 for t in tasks if t.status == status) for status in STATUSES}
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': counts['done'],
            'pending': counts['pending'],
            'in_progress': counts['in_progress'],
            'cancelled': counts['cancelled'],
            'overdue': sum(1 for t in tasks if t.is_overdue(now)),
            'high_priority': sum(1 for t in tasks if t.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': _completion_rate(counts['done'], total),
        },
    }
