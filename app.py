from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///seats.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
CORS(app)

class Seat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    seat_id = db.Column(db.String(10), unique=True, nullable=False)   # e.g., "A1"
    is_booked = db.Column(db.Boolean, default=False, nullable=False)
    booked_by = db.Column(db.String(100), nullable=True)
    booked_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            "seat_id": self.seat_id,
            "is_booked": self.is_booked,
            "booked_by": self.booked_by,
            "booked_at": self.booked_at.isoformat() if self.booked_at else None
        }


def create_tables_and_seed():
    db.create_all()

with app.app_context():
    db.create_all()
    # If empty, seed a small theatre A-D x 6 seats
    if Seat.query.count() == 0:
        for r in ['A','B','C','D']:
            for n in range(1,7):
                s = Seat(seat_id=f"{r}{n}")
                db.session.add(s)
        db.session.commit()


# Serve simple frontends
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin_page():
    return render_template('admin.html')

# API: get all seats
@app.route('/api/seats', methods=['GET'])
def api_get_seats():
    seats = Seat.query.order_by(Seat.seat_id).all()
    return jsonify([s.to_dict() for s in seats])

# API: book a seat
@app.route('/api/book', methods=['POST'])
def api_book_seat():
    data = request.get_json() or {}
    seat_id = (data.get('seat_id') or "").upper()
    user_name = data.get('user_name') or "anonymous"
    if not seat_id:
        return jsonify({"error": "seat_id required"}), 400

    seat = Seat.query.filter_by(seat_id=seat_id).first()
    if not seat:
        return jsonify({"error": "seat not found"}), 404

    if seat.is_booked:
        return jsonify({"error": "seat already booked"}), 409

    seat.is_booked = True
    seat.booked_by = user_name
    seat.booked_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"success": True, "seat": seat.to_dict()})

# Admin: add a new seat
@app.route('/api/admin/add-seat', methods=['POST'])
def api_admin_add_seat():
    data = request.get_json() or {}
    seat_id = (data.get('seat_id') or "").upper().strip()
    if not seat_id:
        return jsonify({"error": "seat_id required"}), 400
    if Seat.query.filter_by(seat_id=seat_id).first():
        return jsonify({"error": "seat already exists"}), 409
    s = Seat(seat_id=seat_id)
    db.session.add(s)
    db.session.commit()
    return jsonify({"success": True, "seat": s.to_dict()})

# Admin: booked count & totals
@app.route('/api/admin/booked-count', methods=['GET'])
def api_admin_booked_count():
    total = Seat.query.count()
    booked = Seat.query.filter_by(is_booked=True).count()
    return jsonify({"total": total, "booked": booked, "available": total - booked})

if __name__ == '__main__':
    # debug True for development
    app.run(host='0.0.0.0', port=5000, debug=True)
