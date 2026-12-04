from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': 'Не хватает данных (username, password)'}), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message': 'Пользователь с таким именем уже существует'}), 400

    hashed_password = generate_password_hash(data['password'])

    if User.query.count() == 0:
        role = 'admin'
    else:
        role = data.get('role', 'worker')

    new_user = User(username=data['username'], password_hash=hashed_password, role=role)

    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({
            'message': f'Пользователь {new_user.username} успешно создан!',
            'role': new_user.role
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Ошибка при создании пользователя', 'error': str(e)}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': 'Введите логин и пароль'}), 400

    user = User.query.filter_by(username=data.get('username')).first()

    if not user or not check_password_hash(user.password_hash, data.get('password')):
        return jsonify({'message': 'Неверное имя пользователя или пароль'}), 401

    session['user_id'] = user.id
    session['username'] = user.username
    session['role'] = user.role

    return jsonify({
        'message': f'Добро пожаловать, {user.username}!',
        'user': {
            'id': user.id,
            'username': user.username,
            'role': user.role
        }
    }), 200


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Вы успешно вышли из системы'}), 200


@auth_bp.route('/me', methods=['GET'])
def get_current_user():

    if 'user_id' not in session:
        return jsonify({'message': 'Вы не авторизованы'}), 401

    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'message': 'Пользователь не найден'}), 404

    return jsonify({
        'id': user.id,
        'username': user.username,
        'role': user.role
    }), 200