from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
import os

app = Flask(__name__)
CORS(app)

# ===================== NEON DATABASE CONFIG =====================
# OPTION A (simple): paste your Neon URL directly (ok for learning)
DATABASE_URL = "postgresql://neondb_owner:npg_dLqc7mSyxP5e@ep-raspy-dawn-aedc08wo-pooler.c-2.us-east-2.aws.neon.tech/neondb?sslmode=require"

# OPTION B (recommended): use environment variable (better for production)
# DATABASE_URL = os.environ.get("DATABASE_URL")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

# ===================== HOME TEST =====================
@app.route("/", methods=["GET"])
def home():
    return "Backend is running"

# ===================== SIGNUP =====================
@app.route("/signup", methods=["POST"])
def signup():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "All fields required"}), 400

    hashed_password = generate_password_hash(password)

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )
        conn.commit()
        return jsonify({"message": "Signup successful"}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Email already exists"}), 400
    finally:
        cur.close()
        conn.close()

# ===================== LOGIN =====================
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, name, password FROM users WHERE email = %s", (email,))
    user = cur.fetchone()

    cur.close()
    conn.close()

    if user and check_password_hash(user[2], password):
        return jsonify({"user_id": user[0], "name": user[1]}), 200
    else:
        return jsonify({"error": "Invalid credentials"}), 401

# ===================== PRODUCTS =====================
@app.route("/products", methods=["GET"])
def get_products():
    category = request.args.get("category")

    conn = get_db_connection()
    cur = conn.cursor()

    if category:
        cur.execute(
            "SELECT id, name, price, image FROM products WHERE category = %s ORDER BY id",
            (category,)
        )
    else:
        cur.execute("SELECT id, name, price, image FROM products ORDER BY id")

    rows = cur.fetchall()
    cur.close()
    conn.close()

    products = []
    for r in rows:
        products.append({
            "id": r[0],
            "name": r[1],
            "price": float(r[2]),
            "image": r[3]
        })

    return jsonify(products), 200

# ===================== ADD TO CART =====================
@app.route("/add-to-cart", methods=["POST"])
def add_to_cart():
    data = request.get_json()
    user_id = data.get("user_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)

    if not user_id or not product_id:
        return jsonify({"error": "user_id and product_id required"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)",
        (user_id, product_id, quantity)
    )
    conn.commit()

    cur.close()
    conn.close()

    return jsonify({"message": "Added to cart"}), 200

# ===================== GET CART =====================
@app.route("/cart", methods=["GET"])
def get_cart():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id required"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT c.id, p.name, p.price, p.image, c.quantity
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = %s
        ORDER BY c.id
    """, (user_id,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    cart_items = []
    for r in rows:
        cart_items.append({
            "id": r[0],
            "name": r[1],
            "price": float(r[2]),
            "image": r[3],
            "quantity": r[4]
        })

    return jsonify(cart_items), 200

# ===================== PLACE ORDER =====================
@app.route("/place-order", methods=["POST"])
def place_order():
    data = request.get_json()
    user_id = data.get("user_id")
    total_amount = data.get("total_amount")

    if not user_id or total_amount is None:
        return jsonify({"error": "user_id and total_amount required"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO orders (user_id, total_amount) VALUES (%s, %s)",
        (user_id, total_amount)
    )
    conn.commit()

    # Optional: clear cart after order
    cur.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
    conn.commit()

    cur.close()
    conn.close()

    return jsonify({"message": "Order placed successfully"}), 201

# ===================== RUN SERVER =====================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
