from flask import Blueprint, request, jsonify, session
from app import db
from app.models import Project, Task, User
from datetime import datetime

tasks_bp = Blueprint('tasks', __name__)

def check_auth():
    if 'user_id' not in session:
        return None
    return User.query.get(session['user_id'])


def check_role(user, allowed_roles):
    return user and user.role in allowed_roles

@tasks_bp.route('/projects', methods=['POST'])
def create_project():
    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    if not check_role(user, ['manager', 'admin']):
        return jsonify({'message': 'Доступ запрещен. Только менеджеры и админы могут создавать проекты.'}), 403

    data = request.get_json()
    if not data or not data.get('title'):
        return jsonify({'message': 'Название проекта обязательно'}), 400

    new_project = Project(
        title=data['title'],
        description=data.get('description', ''),
        manager_id=user.id
    )
    db.session.add(new_project)
    db.session.commit()

    return jsonify({'message': 'Проект создан', 'id': new_project.id}), 201

@tasks_bp.route('/projects', methods=['GET'])
def get_projects():

    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    projects = Project.query.all()
    return jsonify([{'id': p.id, 'title': p.title, 'description': p.description} for p in projects]), 200

@tasks_bp.route('/tasks', methods=['POST'])
def create_task():
    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    if not check_role(user, ['manager', 'admin']):
        return jsonify({'message': 'Доступ запрещен. Только менеджеры и админы могут ставить задачи.'}), 403

    data = request.get_json()
    if not data or not data.get('title') or not data.get('project_id'):
        return jsonify({'message': 'Название задачи и ID проекта обязательны'}), 400

    deadline = None
    if data.get('deadline'):
        try:
            deadline = datetime.fromisoformat(data['deadline'])
        except ValueError:
            return jsonify({'message': 'Неверный формат даты. Используйте ISO 8601.'}), 400

    new_task = Task(
        title=data['title'],
        description=data.get('description', ''),
        project_id=data['project_id'],
        assignee_id=data.get('assignee_id'),
        deadline=deadline
    )
    db.session.add(new_task)
    db.session.commit()

    return jsonify({'message': 'Задача создана', 'id': new_task.id}), 201


@tasks_bp.route('/tasks', methods=['GET'])
def get_tasks():

    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    if user.role == 'worker':
        tasks = Task.query.filter_by(assignee_id=user.id).all()
    else:
        tasks = Task.query.all()

    return jsonify([{
        'id': t.id,
        'title': t.title,
        'description': t.description,
        'status': t.status,
        'project_id': t.project_id,
        'assignee_id': t.assignee_id,
        'deadline': t.deadline.isoformat() if t.deadline else None
    } for t in tasks]), 200


@tasks_bp.route('/tasks/<int:task_id>/status', methods=['PATCH'])
def update_task_status(task_id):
    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    task = Task.query.get_or_404(task_id)

    if user.role == 'worker' and task.assignee_id != user.id:
        return jsonify({'message': 'Вы можете менять статус только своих задач'}), 403

    data = request.get_json()
    new_status = data.get('status')

    if new_status in ['todo', 'in_progress', 'done']:
        task.status = new_status
        db.session.commit()
        return jsonify({'message': 'Статус обновлен', 'new_status': task.status}), 200

    return jsonify({'message': 'Неверный статус. Допустимо: todo, in_progress, done'}), 400


@tasks_bp.route('/ai/advice', methods=['GET'])
def get_ai_advice():

    user = check_auth()
    if not user:
        return jsonify({'message': 'Необходима авторизация'}), 401

    tasks = Task.query.filter(Task.assignee_id == user.id, Task.status != 'done').all()
    task_titles = [t.title for t in tasks]

    if not task_titles:
        advice = "У вас нет активных задач! Отличная работа, можно отдохнуть."
    else:
        advice = (f"Проанализировал ваши задачи ({len(task_titles)} шт.). "
                  f"Рекомендую начать с задачи «{task_titles[0]}», так как она требует внимания. "
                  f"Не забудьте делать перерывы каждые 45 минут!")

    return jsonify({'advice': advice, 'active_tasks_count': len(task_titles)}), 200