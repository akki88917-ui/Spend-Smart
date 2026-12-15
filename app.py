import re
import requests
from flask import Flask, render_template, request, session, redirect, url_for, flash
from datetime import datetime
from database import get_db

# Free OCR API configuration (25,000 free scans/month)
OCR_API_KEY = "helloworld"  # Works out of the box for free!

def extract_receipt_data(image_bytes, filename):
    """Sends receipt photo to AI OCR and extracts Amount + Vendor"""
    try:
        response = requests.post(
            'https://api.ocr.space/parse/image',
            files={filename: image_bytes},
            data={'apikey': OCR_API_KEY, 'language': 'eng'},
            timeout=10
        )
        result = response.json()
        parsed = result.get("ParsedResults", [])
        if not parsed:
            return None, "No text detected on receipt"
            
        full_text = parsed[0].get("ParsedText", "")
        lines = [line.strip() for line in full_text.split('\n') if line.strip()]
        
        # 1. Search for Total Amount in receipt text
        amount = 0.0
        for line in reversed(lines):
            clean = line.lower()
            if any(k in clean for k in ['total', 'amount', 'net', 'due', 'paid', 'rs', 'inr', 'bal', 'subtotal']):
                matches = re.findall(r'(\d+[\.,]?\d*)', line)
                if matches:
                    candidate = matches[-1].replace(',', '')
                    try:
                        val = float(candidate)
                        if val > 0:
                            amount = val
                            break
                    except ValueError:
                        continue

        # 2. Extract Vendor/Store Name (first line)
        vendor = lines[0][:30] if lines else "Scanned Receipt"
        return {"amount": amount, "vendor": vendor}, None
    except Exception as e:
            except Exception as e:
        return None, str(e)

@app.route("/scan-receipt", methods=["GET", "POST"])
def scan_receipt():
    if 'user_id' not in session: return redirect(url_for("login"))
    
    if request.method == "POST" and 'file' in request.files:
        file = request.files['file']
        if file and file.filename != '':
            img_bytes = file.read()
            # 1. OCR Extract
            data, error = extract_receipt_data(img_bytes, file.filename)
            
            if data:
                # 2. Automatically save the scanned receipt to database
                conn = get_db()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO scans (user_id, disease, treatment, date) VALUES (%s, %s, %s, %s)", 
                    (session['user_id'], data['vendor'], str(data['amount']), datetime.now().strftime('%Y-%m-%d'))
                )
                conn.commit()
                cur.close(); conn.close()
                flash(f"Scanned successfully! Added ₹{data['amount']} from {data['vendor']}", "success")
                return redirect(url_for("dashboard"))
            else:
                flash(f"Scan failed: {error}", "error")
                
    return render_template("dashboard.html")
