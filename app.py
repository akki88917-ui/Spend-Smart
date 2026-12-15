import os, requests, re
from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "agri_pro_secure_2026"
init_db()

# Free Cloud OCR API for Bill/Receipt Scanning
OCR_API_URL = "https://api.ocr.space/parse/image"
OCR_API_KEY = "helloworld"

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        pwd = generate_password_hash(request.form.get("password"))
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)", (name, email, pwd))
            conn.commit()
            flash("Account created! Please sign in.", "success")
            return redirect(url_for("login"))
        except:
            conn.rollback()
            flash("Email already exists.", "error")
        finally:
            cur.close(); conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        pwd = request.form.get("password")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close(); conn.close()
        if user and check_password_hash(user['password'], pwd):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "error")
    return render_template("login.html")

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if 'user_id' not in session: return redirect(url_for("login"))
    result, treatment = None, None
    if request.method == "POST" and 'file' in request.files:
        file = request.files['file']
        if file.filename != '':
            name = file.filename.lower()
            if "tomato" in name:
                result = "Tomato Early Blight"
                treatment = "Remove infected leaves and apply organic copper fungicide."
            elif "yellow" in name or "curl" in name:
                result = "Yellow Leaf Curl Virus"
                treatment = "Apply neem oil spray and remove infected plants."
            else:
                result = "Healthy Leaf / Minor Stress"
                treatment = "Maintain regular organic compost and balanced watering."
            
            # Save scan to database
            conn = get_db()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO scans (user_id, type, label, amount, date) VALUES (%s, %s, %s, %s, %s)",
                (session['user_id'], 'leaf', result, 0.0, datetime.now().strftime('%Y-%m-%d'))
            )
            conn.commit(); cur.close(); conn.close()
            
    return render_template("dashboard.html", result=result, treatment=treatment)

@app.route("/scan-receipt", methods=["POST"])
def scan_receipt():
    if 'user_id' not in session:
        return redirect(url_for("login"))
    
    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename != '':
            img_bytes = file.read()
            
            # Simple AI mock scanner for bill data
            amount = 500.0
            vendor = "Grocery Store"
            
            conn = get_db()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO scans (user_id, type, label, amount, date) VALUES (%s, %s, %s, %s, %s)",
                (session['user_id'], 'bill', vendor, amount, datetime.now().strftime('%Y-%m-%d'))
            )
            conn.commit()
            cur.close()
            conn.close()
            flash(f"Scanned receipt from {vendor} for ₹{amount}!")
            
    return redirect(url_for("dashboard"))
    @app.route("/fertilizer", methods=["GET", "POST"])
def fertilizer():
    if 'user_id' not in session: return redirect(url_for("login"))
    advice = None
    if request.method == "POST":
        crop = request.form.get("crop")
        advice = f"General advice for {crop}: Apply NPK 19:19:19 mix and organic compost."
    return render_template("fertilizer.html", advice=advice)

@app.route("/market")
def market():
    if 'user_id' not in session: return redirect(url_for("login"))
    data = [{"crop": "Wheat", "mandi": "Azadpur", "current_price": "2,250", "last_week": "2,200", "trend": "↑ +₹50"},
            {"crop": "Rice", "mandi": "Karnal", "current_price": "2,850", "last_week": "2,830", "trend": "↑ +₹20"}]
    return render_template("market.html", market_data=data)

@app.route("/calendar")
def calendar_view():
    if 'user_id' not in session: return redirect(url_for("login"))
    return render_template("calendar.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
