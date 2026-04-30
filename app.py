from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import os
import uuid
from datetime import datetime

app = Flask(__name__, static_folder='static')
CORS(app)

DATA_FILE = os.environ.get('DATA_FILE', '/data/todos.json')


def load_todos():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        return []


def save_todos(todos):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(todos, f, indent=2)
    except OSError as exc:
        raise RuntimeError(f"Failed to save todos: {exc}") from exc


def now_iso():
    return datetime.utcnow().isoformat()


def today_iso():
    return datetime.utcnow().date().isoformat()


VALID_PRIORITIES = {'low', 'medium', 'high'}


@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


# Must be defined BEFORE /<todo_id> routes to avoid Flask matching
# "clear-completed" and "reorder" as a todo_id value
@app.route('/api/todos/clear-completed', methods=['DELETE'])
def clear_completed():
    todos = load_todos()
    todos = [t for t in todos if not t['completed']]
    save_todos(todos)
    return jsonify({'success': True})


@app.route('/api/todos/reorder', methods=['POST'])
def reorder_todos():
    data = request.get_json(silent=True) or {}
    ordered_ids = data.get('ids', [])
    todos = load_todos()
    id_to_todo = {t['id']: t for t in todos}
    seen = set(ordered_ids)
    new_todos = [id_to_todo[i] for i in ordered_ids if i in id_to_todo]
    new_todos += [t for t in todos if t['id'] not in seen]  # don't lose unlisted todos
    save_todos(new_todos)
    return jsonify({'success': True})


@app.route('/api/todos', methods=['GET'])
def get_todos():
    return jsonify(load_todos())


@app.route('/api/todos', methods=['POST'])
def create_todo():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    text = data.get('text', '').strip()
    if not text:
        return jsonify({'error': 'Todo text is required and cannot be blank'}), 400

    priority = data.get('priority', 'medium')
    if priority not in VALID_PRIORITIES:
        return jsonify({'error': f'Priority must be one of {sorted(VALID_PRIORITIES)}'}), 400

    todo = {
        'id': str(uuid.uuid4()),
        'text': text,
        'priority': priority,
        'completed': False,
        'created_at': now_iso(),
        'due_date': data.get('due_date') or None,
        'tags': data.get('tags', []),
        'notes': data.get('notes', ''),
    }
    todos = load_todos()
    todos.insert(0, todo)
    save_todos(todos)
    return jsonify(todo), 201


@app.route('/api/todos/<todo_id>', methods=['PUT'])
def update_todo(todo_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    if 'priority' in data and data['priority'] not in VALID_PRIORITIES:
        return jsonify({'error': f'Priority must be one of {sorted(VALID_PRIORITIES)}'}), 400

    if 'text' in data:
        data['text'] = data['text'].strip()
        if not data['text']:
            return jsonify({'error': 'Todo text cannot be blank'}), 400

    todos = load_todos()
    for todo in todos:
        if todo['id'] == todo_id:
            for key in ('text', 'priority', 'completed', 'due_date', 'tags', 'notes'):
                if key in data:
                    todo[key] = data[key]
            if data.get('completed'):
                todo['completed_at'] = now_iso()
            elif 'completed' in data and not data['completed']:
                todo.pop('completed_at', None)
            save_todos(todos)
            return jsonify(todo)

    return jsonify({'error': 'Todo not found'}), 404


@app.route('/api/todos/<todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    todos = load_todos()
    original_count = len(todos)
    todos = [t for t in todos if t['id'] != todo_id]
    if len(todos) == original_count:
        return jsonify({'error': 'Todo not found'}), 404
    save_todos(todos)
    return jsonify({'success': True})


@app.route('/api/stats', methods=['GET'])
def get_stats():
    todos = load_todos()
    today = today_iso()
    total = len(todos)
    done = sum(1 for t in todos if t['completed'])
    return jsonify({
        'total': total,
        'done': done,
        'active': total - done,
        'high_priority_active': sum(1 for t in todos if t['priority'] == 'high' and not t['completed']),
        'overdue': sum(1 for t in todos if t.get('due_date') and not t['completed'] and t['due_date'] < today),
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)