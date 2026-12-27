import os
import datetime
from urllib.parse import quote_plus
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

import pymysql
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import create_access_token

# ---------------------------------------------------
# App setup
# ---------------------------------------------------
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# ---------------------------------------------------
# TiDB Cloud database configuration (TLS required)
# ---------------------------------------------------
DB_USER = os.environ.get("DB_USER")
DB_PASS = os.environ.get("DB_PASS")
DB_HOST = os.environ.get("DB_HOST")
DB_PORT = os.environ.get("DB_PORT", "4000")
DB_NAME = os.environ.get("DB_NAME", "blood_locator")

if not all([DB_USER, DB_PASS, DB_HOST, DB_NAME]):
    raise RuntimeError("Missing database environment variables. Check DB_USER, DB_PASS, DB_HOST, and DB_NAME in .env.")

# Keep the database name safe before using it in CREATE DATABASE.
if not DB_NAME.replace("_", "").isalnum():
    raise RuntimeError("DB_NAME may contain only letters, numbers, and underscores.")

CA_CERT_PATH = os.path.join(BASE_DIR, "certificates", "ca.pem")
if not os.path.isfile(CA_CERT_PATH):
    raise FileNotFoundError("TiDB CA certificate not found at backend/certificates/ca.pem.")

DB_PASS_QUOTED = quote_plus(DB_PASS)
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{DB_USER}:{DB_PASS_QUOTED}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "connect_args": {"ssl": {"ca": CA_CERT_PATH}},
}

# ---------------------------------------------------
# JWT config
# ---------------------------------------------------
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise RuntimeError("Missing JWT_SECRET_KEY in the backend .env file.")
app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = datetime.timedelta(hours=24)

# ---------------------------------------------------
# Extensions
# ---------------------------------------------------
from extensions import db, bcrypt, jwt
db.init_app(app)
bcrypt.init_app(app)
jwt.init_app(app)

# ---------------------------------------------------
# Models (Imported to ensure registration)
# ---------------------------------------------------
from models import User, Donor, Recipient, BloodBank, BloodStock

# ---------------------------------------------------
# Blueprints
# ---------------------------------------------------
from routes.donor_routes import donor_bp
from routes.recipient_routes import recipient_bp
from routes.blood_bank_routes import blood_bank_bp
from routes.blood_stock_routes import blood_stock_bp

app.register_blueprint(donor_bp, url_prefix='/api/donors')
app.register_blueprint(recipient_bp, url_prefix='/api/recipients')
app.register_blueprint(blood_bank_bp, url_prefix='/api/bloodbanks')
app.register_blueprint(blood_stock_bp, url_prefix='/api/blood-stock')

# ---------------------------------------------------
# Ensure database exists
# ---------------------------------------------------
def ensure_database_exists():
    """Create the configured schema if the TiDB user has permission.

    This does not drop, recreate, or delete any existing tables or records.
    """
    conn = None
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASS,
            port=int(DB_PORT),
            ssl={"ca": CA_CERT_PATH},
            connect_timeout=15,
            autocommit=True,
        )
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        print(f"Database '{DB_NAME}' is available.")
    except Exception as exc:
        # Do not print connection strings or credentials.
        print(f"Database initialization failed: {type(exc).__name__}: {exc}")
        raise
    finally:
        if conn is not None:
            conn.close()

# ---------------------------------------------------
# Error handlers
# ---------------------------------------------------
@app.errorhandler(400)
def bad_request(error):
    return jsonify({"msg": "Bad request", "error": str(error)}), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify({"msg": "Resource not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({"msg": "Internal server error"}), 500

# ---------------------------------------------------
# Routes
# ---------------------------------------------------

@app.route("/api/ping", methods=["GET"])
def ping():
    return jsonify({
        "msg": "pong",
        "status": "healthy",
        "timestamp": datetime.datetime.utcnow().isoformat()
    }), 200

# ---------------------------------------------------
# Auth Routes
# ---------------------------------------------------
@app.route("/api/register", methods=["POST"])
def register():
    try:
        data = request.get_json()
        if not data: 
            return jsonify({"msg": "No data provided"}), 400

        # Extract and clean data
        username = (data.get("username") or "").strip()
        email = (data.get("email") or "").strip().lower()
        phone = (data.get("phone") or "").strip()
        blood_group = (data.get("bloodGroup") or "").strip().upper()
        city = (data.get("city") or "").strip()
        role = (data.get("userType") or "donor").strip().lower()
        password = data.get("password") or ""
        latitude = data.get("latitude")
        longitude = data.get("longitude")

        print(f"📝 Registration attempt:")
        print(f"   Username: {username}")
        print(f"   Email: {email}")
        print(f"   Role: {role}")
        print(f"   Blood Group: {blood_group}")
        print(f"   City: {city}")
        print(f"   Location: ({latitude}, {longitude})")

        # Validation
        if not username or not email or not password:
            return jsonify({"msg": "Username, email, and password required"}), 400

        # Blood group validation for donor and recipient
        if role in ['donor', 'recipient'] and not blood_group:
            return jsonify({"msg": f"Blood group is required for {role}s"}), 400

        # Check for existing user
        existing_user = User.query.filter(
            (User.username == username.lower()) | (User.email == email)
        ).first()
        
        if existing_user:
            print(f"⚠️ User already exists: {username}")
            return jsonify({"msg": "User already exists"}), 409

        # Create user
        user = User(
            username=username.lower(),
            email=email,
            phone=phone,
            role=role
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.flush()  # Get user.id without committing
        
        print(f"✅ User created with ID: {user.id}")

        # Create role-specific profile
        if role == 'donor':
            if not blood_group:
                db.session.rollback()
                return jsonify({"msg": "Blood group required for donors"}), 400
                
            donor = Donor(
                user_id=user.id,
                name=username,
                blood_group=blood_group,
                phone=phone,
                city=city,
                availability_status=True,
                latitude=float(latitude) if latitude else None,
                longitude=float(longitude) if longitude else None
            )
            db.session.add(donor)
            print(f"✅ Donor profile created for user {user.id}")

        elif role == 'recipient':
            if not blood_group:
                db.session.rollback()
                return jsonify({"msg": "Blood group required for recipients"}), 400
            
            print(f"🔍 Creating recipient profile:")
            print(f"   user_id: {user.id}")
            print(f"   name: {username}")
            print(f"   required_blood_group: {blood_group}")
            print(f"   phone: {phone}")
            print(f"   city: {city}")
            print(f"   latitude: {latitude}")
            print(f"   longitude: {longitude}")
                
            recipient = Recipient(
                user_id=user.id,
                name=username,
                required_blood_group=blood_group,
                phone=phone,
                city=city,
                urgency_level='Medium',
                latitude=float(latitude) if latitude else None,
                longitude=float(longitude) if longitude else None
            )
            db.session.add(recipient)
            print(f"✅ Recipient profile created for user {user.id}")

        elif role == 'bank':
            bank = BloodBank(
                name=username,
                city=city,
                contact_number=phone,
                created_by=user.id,
                latitude=float(latitude) if latitude else None,
                longitude=float(longitude) if longitude else None
            )
            db.session.add(bank)
            print(f"✅ Blood bank profile created for user {user.id}")

        # Commit everything
        db.session.commit()
        print(f"🎉 Registration successful for {username} (ID: {user.id}, Role: {role})")

        return jsonify({
            "msg": "Registration successful",
            "user": user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"❌ REGISTRATION ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return detailed error for debugging
        return jsonify({
            "msg": "Registration failed",
            "error": str(e),
            "type": type(e).__name__
        }), 500

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data: 
        return jsonify({"msg": "No data provided"}), 400

    identifier = (
        data.get("username") or 
        data.get("identifier") or 
        data.get("email") or ""
    ).strip().lower()
    password = data.get("password") or ""

    user = User.query.filter(
        (User.username == identifier) | (User.email == identifier)
    ).first()
    
    if not user or not user.check_password(password):
        return jsonify({"msg": "Invalid credentials"}), 401

    access_token = create_access_token(
        identity=str(user.id), 
        additional_claims={
            "username": user.username, 
            "email": user.email,
            "role": user.role
        }
    )
    
    return jsonify({
        "msg": "Login successful", 
        "access_token": access_token, 
        "user": user.to_dict()
    }), 200

# ---------------------------------------------------
# Run
# ---------------------------------------------------
if __name__ == "__main__":
    ensure_database_exists()
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
    )
