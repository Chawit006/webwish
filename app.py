from flask import Flask, render_template, jsonify, request, abort
from database import init_db, get_db
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "primestore-secret-2025")

# ──────────────────────────────────────────────
#  INIT DB ON STARTUP
# ──────────────────────────────────────────────
init_db()


# ──────────────────────────────────────────────
#  PAGES
# ──────────────────────────────────────────────

@app.route("/")
def index():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products ORDER BY id"
    ).fetchall()
    # แนบ plans ให้แต่ละ product
    result = []
    for p in products:
        plans = db.execute(
            "SELECT * FROM plans WHERE product_id=? AND is_active=1 ORDER BY price",
            (p["id"],)
        ).fetchall()
        result.append({"product": dict(p), "plans": [dict(pl) for pl in plans]})
    db.close()
    return render_template("index.html", data=result)


@app.route("/admin")
def admin():
    return render_template("admin.html")


# ──────────────────────────────────────────────
#  API — PRODUCTS
# ──────────────────────────────────────────────

@app.route("/api/products", methods=["GET"])
def api_products():
    db = get_db()
    products = db.execute("SELECT * FROM products ORDER BY id").fetchall()
    result = []
    for p in products:
        plans = db.execute(
            "SELECT * FROM plans WHERE product_id=? AND is_active=1",
            (p["id"],)
        ).fetchall()
        stock = db.execute(
            """SELECT COUNT(*) as cnt FROM accounts a
               JOIN plans pl ON pl.id=a.plan_id
               WHERE pl.product_id=? AND a.is_used=0""",
            (p["id"],)
        ).fetchone()
        result.append({
            **dict(p),
            "plans": [dict(pl) for pl in plans],
            "stock": stock["cnt"]
        })
    db.close()
    return jsonify(result)


@app.route("/api/products", methods=["POST"])
def api_add_product():
    data = request.get_json()
    required = ["name", "category", "color_class"]
    if not all(k in data for k in required):
        return jsonify({"error": "ข้อมูลไม่ครบ"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO products (name,category,description,badge,color_class) VALUES (?,?,?,?,?)",
        (data["name"], data["category"], data.get("description",""),
         data.get("badge"), data["color_class"])
    )
    db.commit()
    db.close()
    return jsonify({"success": True}), 201


@app.route("/api/products/<int:pid>", methods=["DELETE"])
def api_delete_product(pid):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    db.commit()
    db.close()
    return jsonify({"success": True})


# ──────────────────────────────────────────────
#  API — PLANS
# ──────────────────────────────────────────────

@app.route("/api/plans", methods=["POST"])
def api_add_plan():
    data = request.get_json()
    required = ["product_id", "name", "price", "duration"]
    if not all(k in data for k in required):
        return jsonify({"error": "ข้อมูลไม่ครบ"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO plans (product_id,name,detail,price,duration) VALUES (?,?,?,?,?)",
        (data["product_id"], data["name"], data.get("detail",""),
         data["price"], data["duration"])
    )
    db.commit()
    db.close()
    return jsonify({"success": True}), 201


@app.route("/api/plans/<int:plan_id>", methods=["DELETE"])
def api_delete_plan(plan_id):
    db = get_db()
    db.execute("UPDATE plans SET is_active=0 WHERE id=?", (plan_id,))
    db.commit()
    db.close()
    return jsonify({"success": True})


# ──────────────────────────────────────────────
#  API — ACCOUNTS (Stock)
# ──────────────────────────────────────────────

@app.route("/api/accounts", methods=["GET"])
def api_accounts():
    plan_id = request.args.get("plan_id")
    db = get_db()
    if plan_id:
        rows = db.execute(
            "SELECT * FROM accounts WHERE plan_id=? ORDER BY created_at DESC", (plan_id,)
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT a.*, pl.name as plan_name, p.name as product_name
               FROM accounts a
               JOIN plans pl ON pl.id=a.plan_id
               JOIN products p ON p.id=pl.product_id
               ORDER BY a.created_at DESC"""
        ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/accounts", methods=["POST"])
def api_add_account():
    data = request.get_json()
    if not all(k in data for k in ["plan_id", "email", "password"]):
        return jsonify({"error": "ข้อมูลไม่ครบ"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO accounts (plan_id,email,password) VALUES (?,?,?)",
        (data["plan_id"], data["email"], data["password"])
    )
    db.commit()
    db.close()
    return jsonify({"success": True}), 201


@app.route("/api/accounts/<int:acc_id>", methods=["DELETE"])
def api_delete_account(acc_id):
    db = get_db()
    db.execute("DELETE FROM accounts WHERE id=?", (acc_id,))
    db.commit()
    db.close()
    return jsonify({"success": True})


# ──────────────────────────────────────────────
#  API — ORDERS
# ──────────────────────────────────────────────

@app.route("/api/orders", methods=["GET"])
def api_orders():
    status = request.args.get("status")
    db = get_db()
    if status:
        rows = db.execute(
            """SELECT o.*, pl.name as plan_name, p.name as product_name,
                      a.email as account_email, a.password as account_password
               FROM orders o
               JOIN plans pl ON pl.id=o.plan_id
               JOIN products p ON p.id=pl.product_id
               LEFT JOIN accounts a ON a.id=o.account_id
               WHERE o.status=?
               ORDER BY o.created_at DESC""", (status,)
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT o.*, pl.name as plan_name, p.name as product_name,
                      a.email as account_email, a.password as account_password
               FROM orders o
               JOIN plans pl ON pl.id=o.plan_id
               JOIN products p ON p.id=pl.product_id
               LEFT JOIN accounts a ON a.id=o.account_id
               ORDER BY o.created_at DESC"""
        ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/orders", methods=["POST"])
def api_create_order():
    data = request.get_json()
    if not all(k in data for k in ["plan_id", "buyer_name", "amount"]):
        return jsonify({"error": "ข้อมูลไม่ครบ"}), 400
    db = get_db()
    db.execute(
        """INSERT INTO orders (plan_id,buyer_name,buyer_line,amount,note)
           VALUES (?,?,?,?,?)""",
        (data["plan_id"], data["buyer_name"], data.get("buyer_line",""),
         data["amount"], data.get("note",""))
    )
    db.commit()
    db.close()
    return jsonify({"success": True, "message": "สร้างออเดอร์สำเร็จ"}), 201


@app.route("/api/orders/<int:oid>/approve", methods=["POST"])
def api_approve_order(oid):
    """อนุมัติออเดอร์ — หยิบบัญชีที่ว่างอยู่แจกให้อัตโนมัติ"""
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        db.close()
        return jsonify({"error": "ไม่พบออเดอร์"}), 404
    if order["status"] != "pending":
        db.close()
        return jsonify({"error": f"ออเดอร์นี้มีสถานะ {order['status']} แล้ว"}), 400

    # หาบัญชีว่าง
    acc = db.execute(
        "SELECT * FROM accounts WHERE plan_id=? AND is_used=0 LIMIT 1",
        (order["plan_id"],)
    ).fetchone()

    if not acc:
        db.execute("UPDATE orders SET status='no_stock' WHERE id=?", (oid,))
        db.commit()
        db.close()
        return jsonify({"error": "สต็อกบัญชีหมด"}), 409

    now = datetime.now().isoformat()
    db.execute(
        "UPDATE accounts SET is_used=1, used_at=?, order_id=? WHERE id=?",
        (now, oid, acc["id"])
    )
    db.execute(
        "UPDATE orders SET status='completed', account_id=? WHERE id=?",
        (acc["id"], oid)
    )
    db.commit()
    result = {"email": acc["email"], "password": acc["password"]}
    db.close()
    return jsonify({"success": True, "account": result})


@app.route("/api/orders/<int:oid>/cancel", methods=["POST"])
def api_cancel_order(oid):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        db.close()
        return jsonify({"error": "ไม่พบออเดอร์"}), 404

    # คืนสต็อกถ้ามีการแจกบัญชีไปแล้ว
    if order["account_id"]:
        db.execute(
            "UPDATE accounts SET is_used=0, used_at=NULL, order_id=NULL WHERE id=?",
            (order["account_id"],)
        )
    db.execute("UPDATE orders SET status='cancelled', account_id=NULL WHERE id=?", (oid,))
    db.commit()
    db.close()
    return jsonify({"success": True})


# ──────────────────────────────────────────────
#  API — DASHBOARD STATS
# ──────────────────────────────────────────────

@app.route("/api/stats", methods=["GET"])
def api_stats():
    db = get_db()
    total_orders    = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    completed       = db.execute("SELECT COUNT(*) FROM orders WHERE status='completed'").fetchone()[0]
    pending         = db.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    revenue         = db.execute(
        "SELECT COALESCE(SUM(amount),0) FROM orders WHERE status='completed'"
    ).fetchone()[0]
    stock_available = db.execute("SELECT COUNT(*) FROM accounts WHERE is_used=0").fetchone()[0]
    db.close()
    return jsonify({
        "total_orders":    total_orders,
        "completed":       completed,
        "pending":         pending,
        "revenue":         revenue,
        "stock_available": stock_available,
    })


# ──────────────────────────────────────────────
#  RUN
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  🔴 Prime Store Server")
    print("  📦 http://localhost:5000")
    print("  🛠  Admin: http://localhost:5000/admin")
    print("=" * 50)
    app.run(debug=True, host="0.0.0.0", port=5000)