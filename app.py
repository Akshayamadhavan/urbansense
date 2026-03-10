"""
UrbanSense - Flask Backend
Run with:  python app.py
"""

import os, sys, re, sqlite3, hashlib, uuid, json
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, g

# ── ensure ml_model is importable ─────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from ml_model.predictor import predict as ml_predict

# ── Flask app ─────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder='frontend', static_url_path='')

app.config.update(
    SECRET_KEY        = 'urbansense-secret-2024',
    DATABASE          = os.path.join(os.path.dirname(__file__), 'database', 'urbansense.db'),
    UPLOAD_FOLDER     = os.path.join(os.path.dirname(__file__), 'backend', 'uploads'),
    MAX_CONTENT_LENGTH= 5 * 1024 * 1024,   # 5 MB
    ALLOWED_EXTENSIONS= {'png', 'jpg', 'jpeg', 'gif', 'webp'},
)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ────────────────────────────────────────────────────────────────────────────
#  CORS (allow browser requests during development)
# ────────────────────────────────────────────────────────────────────────────
@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin']  = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
    return response

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    if path and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')

# ────────────────────────────────────────────────────────────────────────────
#  DATABASE helpers
# ────────────────────────────────────────────────────────────────────────────
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db: db.close()

def query(sql, args=(), one=False, commit=False):
    db = get_db()
    cur = db.execute(sql, args)
    if commit:
        db.commit()
        return cur.lastrowid
    rv = cur.fetchone() if one else cur.fetchall()
    return (dict(rv) if rv else None) if one else [dict(r) for r in rv]

def init_db():
    """Create tables and seed data."""
    db = sqlite3.connect(app.config['DATABASE'])
    with open(os.path.join(os.path.dirname(__file__), 'database', 'schema.sql')) as f:
        db.executescript(f.read())
    # Set real admin password
    pwd = _hash('admin123')
    db.execute("UPDATE admins SET password=? WHERE email='admin@urbansense.com'", (pwd,))
    db.commit()
    db.close()
    print("✅ Database initialised")

# ────────────────────────────────────────────────────────────────────────────
#  AUTH helpers
# ────────────────────────────────────────────────────────────────────────────
def _hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

def _gen_token(user_id, role='user'):
    # Simple token: role|id|secret_hash
    raw = f"{role}|{user_id}|{app.config['SECRET_KEY']}"
    token_hash = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return f"{role}.{user_id}.{token_hash}"

def _verify_token(token):
    try:
        role, uid, tok_hash = token.split('.')
        expected = _gen_token(int(uid), role)
        if expected == token:
            return {'role': role, 'id': int(uid)}
    except Exception:
        pass
    return None

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            auth = request.headers.get('Authorization', '')
            token = auth.replace('Bearer ', '')
            user = _verify_token(token)
            if not user:
                return jsonify({'error': 'Unauthorised'}), 401
            if role and user['role'] != role:
                return jsonify({'error': 'Forbidden'}), 403
            g.current_user = user
            return f(*args, **kwargs)
        return wrapped
    return decorator

# ────────────────────────────────────────────────────────────────────────────
#  COMPLAINT NO generator
# ────────────────────────────────────────────────────────────────────────────
def _complaint_no():
    count = query("SELECT COUNT(*) as c FROM complaints", one=True)['c'] + 1
    year  = datetime.now().year
    return f"US-{year}-{count:05d}"

# ────────────────────────────────────────────────────────────────────────────
#  FILE upload helper
# ────────────────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# ══════════════════════════════════════════════════════════════════════════════
#  API ROUTES
# ══════════════════════════════════════════════════════════════════════════════

# ── Health check ─────────────────────────────────────────────────────────────
@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'service': 'UrbanSense API'})

# ────────────────────────────────────────────────────────────────────────────
#  USER AUTH
# ────────────────────────────────────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    d = request.json or {}
    name  = (d.get('name') or '').strip()
    email = (d.get('email') or '').strip().lower()
    pwd   = d.get('password', '')
    phone = d.get('phone', '')

    if not all([name, email, pwd]):
        return jsonify({'error': 'Name, email and password are required'}), 400
    if len(pwd) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    if query("SELECT id FROM users WHERE email=?", (email,), one=True):
        return jsonify({'error': 'Email already registered'}), 409

    uid = query(
        "INSERT INTO users(name,email,password,phone) VALUES(?,?,?,?)",
        (name, email, _hash(pwd), phone), commit=True
    )
    return jsonify({'message': 'Registered successfully', 'token': _gen_token(uid, 'user')}), 201


@app.route('/api/login', methods=['POST'])
def login():
    d = request.json or {}
    email = (d.get('email') or '').strip().lower()
    pwd   = d.get('password', '')

    user = query("SELECT * FROM users WHERE email=? AND is_active=1", (email,), one=True)
    if not user or user['password'] != _hash(pwd):
        return jsonify({'error': 'Invalid email or password'}), 401

    return jsonify({
        'message': 'Login successful',
        'token':   _gen_token(user['id'], 'user'),
        'user':    {'id': user['id'], 'name': user['name'], 'email': user['email']}
    })


@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    d = request.json or {}
    email = (d.get('email') or '').strip().lower()
    pwd   = d.get('password', '')

    admin = query("SELECT * FROM admins WHERE email=?", (email,), one=True)
    if not admin or admin['password'] != _hash(pwd):
        return jsonify({'error': 'Invalid credentials'}), 401

    return jsonify({
        'message': 'Admin login successful',
        'token':   _gen_token(admin['id'], 'admin'),
        'admin':   {'id': admin['id'], 'name': admin['name'], 'role': admin['role']}
    })

# ────────────────────────────────────────────────────────────────────────────
#  ML CLASSIFICATION
# ────────────────────────────────────────────────────────────────────────────
@app.route('/api/classify', methods=['POST'])
def classify():
    d = request.json or {}
    text = (d.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'text field is required'}), 400
    try:
        result = ml_predict(text)
        return jsonify(result)
    except FileNotFoundError as e:
        return jsonify({'error': str(e)}), 503


# ────────────────────────────────────────────────────────────────────────────
#  COMPLAINTS  (user)
# ────────────────────────────────────────────────────────────────────────────
@app.route('/api/complaints', methods=['POST'])
@login_required('user')
def submit_complaint():
    d = request.json or {}
    title       = (d.get('title') or '').strip()
    description = (d.get('description') or '').strip()
    lat         = d.get('latitude')
    lng         = d.get('longitude')
    address     = d.get('address', '')

    if not title or not description:
        return jsonify({'error': 'Title and description are required'}), 400

    # ML classification
    try:
        ml = ml_predict(f"{title}. {description}")
    except FileNotFoundError:
        ml = {'category': 'general', 'department': 'General Administration',
              'priority': 'medium', 'confidence': 0}

    # Save location
    loc_id = None
    if lat and lng:
        loc_id = query(
            "INSERT INTO locations(latitude,longitude,address) VALUES(?,?,?)",
            (lat, lng, address), commit=True
        )

    # Get department id
    dept = query("SELECT id FROM departments WHERE category=?", (ml['category'],), one=True)
    dept_id = dept['id'] if dept else None

    comp_no = _complaint_no()
    cid = query(
        """INSERT INTO complaints
           (complaint_no,user_id,title,description,category,priority,
            department_id,location_id,ml_confidence,assigned_at)
           VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (comp_no, g.current_user['id'], title, description,
         ml['category'], ml['priority'], dept_id, loc_id,
         ml['confidence'], datetime.now()),
        commit=True
    )

    # Status log
    query("INSERT INTO complaint_status_log(complaint_id,new_status,changed_by,remarks) VALUES(?,?,?,?)",
          (cid, 'assigned', 'system', f"Auto-assigned to {ml['department']}"), commit=True)

    return jsonify({
        'message':       'Complaint submitted successfully',
        'complaint_no':  comp_no,
        'complaint_id':  cid,
        'category':      ml['category'],
        'department':    ml['department'],
        'priority':      ml['priority'],
        'confidence':    ml['confidence'],
    }), 201


@app.route('/api/complaints/upload-image/<int:complaint_id>', methods=['POST'])
@login_required('user')
def upload_image(complaint_id):
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    file = request.files['image']
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    query("UPDATE complaints SET image_path=? WHERE id=? AND user_id=?",
          (filename, complaint_id, g.current_user['id']), commit=True)

    return jsonify({'message': 'Image uploaded', 'filename': filename})


@app.route('/api/complaints/my', methods=['GET'])
@login_required('user')
def my_complaints():
    rows = query(
        """SELECT c.*, d.name as department_name, l.address, l.latitude, l.longitude
           FROM complaints c
           LEFT JOIN departments d ON c.department_id = d.id
           LEFT JOIN locations l ON c.location_id = l.id
           WHERE c.user_id = ?
           ORDER BY c.submitted_at DESC""",
        (g.current_user['id'],)
    )
    return jsonify({'complaints': rows})


@app.route('/api/complaints/<int:cid>/status', methods=['GET'])
def complaint_status(cid):
    c = query(
        """SELECT c.*, d.name as department_name, d.phone as dept_phone
           FROM complaints c
           LEFT JOIN departments d ON c.department_id=d.id
           WHERE c.id=?""",
        (cid,), one=True
    )
    if not c:
        return jsonify({'error': 'Complaint not found'}), 404
    logs = query(
        "SELECT * FROM complaint_status_log WHERE complaint_id=? ORDER BY changed_at",
        (cid,)
    )
    return jsonify({'complaint': c, 'history': logs})

# ────────────────────────────────────────────────────────────────────────────
#  ADMIN APIs
# ────────────────────────────────────────────────────────────────────────────
@app.route('/api/admin/complaints', methods=['GET'])
@login_required('admin')
def admin_complaints():
    status   = request.args.get('status')
    category = request.args.get('category')
    sql = """SELECT c.*, u.name as user_name, u.phone as user_phone,
                    d.name as department_name, l.address, l.latitude, l.longitude
             FROM complaints c
             LEFT JOIN users u ON c.user_id=u.id
             LEFT JOIN departments d ON c.department_id=d.id
             LEFT JOIN locations l ON c.location_id=l.id
             WHERE 1=1"""
    args = []
    if status:   sql += " AND c.status=?";   args.append(status)
    if category: sql += " AND c.category=?"; args.append(category)
    sql += " ORDER BY c.submitted_at DESC"
    return jsonify({'complaints': query(sql, args)})


@app.route('/api/admin/complaints/<int:cid>/status', methods=['PUT'])
@login_required('admin')
def update_status(cid):
    d = request.json or {}
    new_status = d.get('status', '')
    remarks    = d.get('remarks', '')

    valid = ['pending','assigned','in_progress','resolved','closed']
    if new_status not in valid:
        return jsonify({'error': f'status must be one of {valid}'}), 400

    c = query("SELECT status FROM complaints WHERE id=?", (cid,), one=True)
    if not c:
        return jsonify({'error': 'Not found'}), 404

    update_fields = "status=?"
    args = [new_status]
    if new_status == 'resolved':
        update_fields += ", resolved_at=?"
        args.append(datetime.now())
    args.append(cid)

    query(f"UPDATE complaints SET {update_fields} WHERE id=?", args, commit=True)
    query("INSERT INTO complaint_status_log(complaint_id,old_status,new_status,changed_by,remarks) VALUES(?,?,?,?,?)",
          (cid, c['status'], new_status, 'admin', remarks), commit=True)

    return jsonify({'message': 'Status updated'})


@app.route('/api/admin/dashboard', methods=['GET'])
@login_required('admin')
def dashboard():
    total      = query("SELECT COUNT(*) as c FROM complaints", one=True)['c']
    pending    = query("SELECT COUNT(*) as c FROM complaints WHERE status='pending'", one=True)['c']
    resolved   = query("SELECT COUNT(*) as c FROM complaints WHERE status='resolved'", one=True)['c']
    in_prog    = query("SELECT COUNT(*) as c FROM complaints WHERE status='in_progress'", one=True)['c']
    by_cat     = query("SELECT category, COUNT(*) as count FROM complaints GROUP BY category")
    by_pri     = query("SELECT priority, COUNT(*) as count FROM complaints GROUP BY priority")
    by_dept    = query("""SELECT d.name, COUNT(c.id) as count
                          FROM departments d LEFT JOIN complaints c ON c.department_id=d.id
                          GROUP BY d.id""")
    recent     = query("""SELECT c.complaint_no,c.title,c.category,c.status,c.submitted_at,
                                 u.name as user_name
                          FROM complaints c JOIN users u ON c.user_id=u.id
                          ORDER BY c.submitted_at DESC LIMIT 10""")

    return jsonify({
        'stats': {
            'total': total, 'pending': pending,
            'resolved': resolved, 'in_progress': in_prog
        },
        'by_category':   by_cat,
        'by_priority':   by_pri,
        'by_department': by_dept,
        'recent':        recent,
    })


@app.route('/api/admin/analytics', methods=['GET'])
@login_required('admin')
def analytics():
    # Complaints per day (last 30 days)
    daily = query("""
        SELECT DATE(submitted_at) as date, COUNT(*) as count
        FROM complaints
        WHERE submitted_at >= DATE('now','-30 days')
        GROUP BY DATE(submitted_at)
        ORDER BY date""")

    # Heatmap data (lat/lng for map)
    heatmap = query("""
        SELECT l.latitude, l.longitude, c.category, c.priority
        FROM complaints c JOIN locations l ON c.location_id=l.id
        WHERE l.latitude IS NOT NULL""")

    return jsonify({'daily_trend': daily, 'heatmap': heatmap})


@app.route('/api/departments', methods=['GET'])
def get_departments():
    return jsonify({'departments': query("SELECT * FROM departments")})


@app.route('/api/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ════════════════════════════════════════════════════════════════════════════
#  STARTUP
# ════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    if not os.path.exists(app.config['DATABASE']):
        init_db()
    else:
        print("✅ Using existing database")

    print("\n" + "="*50)
    print("  🌆  UrbanSense Server Starting")
    print("="*50)
    print("  Open your browser and go to:")
    print("  👉  http://127.0.0.1:5000")
    print("="*50 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
