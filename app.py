import os
import traceback
import requests
from flask import Flask, request, jsonify, session, render_template, send_file
from dotenv import load_dotenv
import yfinance as yf
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

# ---------------- LOAD ENV ----------------
from dotenv import load_dotenv
from pathlib import Path

env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)
OPENROUTER_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENROUTER_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in .env file")

print("Loaded API Key:", OPENROUTER_API_KEY[:10] + "...")

# ---------------- INIT APP ----------------
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "super_secret_key")


@app.route("/")
def home():
    return render_template("index.html")


# ---------------- CHAT ----------------
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        user_message = data.get("message", "").strip()

        if not user_message:
            return jsonify({"reply": "Please enter a message."})

        if "history" not in session:
            session["history"] = []

        session["history"].append({"role": "user", "content": user_message})

        # ---------- STOCK ----------
        if user_message.lower().startswith("stock "):
            ticker = user_message.split(" ")[1].upper()
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d")

            if not hist.empty:
                price = round(hist["Close"].iloc[-1], 2)
                reply = f"{ticker} current price: ${price}"
            else:
                reply = "Stock not found."

        # ---------- PORTFOLIO ----------
        elif user_message.lower().startswith("portfolio "):
            tickers = user_message.replace("portfolio ", "").split(",")

            total = 0
            details = []

            for t in tickers:
                symbol = t.strip().upper()
                stock = yf.Ticker(symbol)
                hist = stock.history(period="1d")

                if not hist.empty:
                    price = round(hist["Close"].iloc[-1], 2)
                    total += price
                    details.append(f"{symbol}: ${price}")

            if details:
                reply = "\n".join(details) + f"\nTotal: ${round(total,2)}"
            else:
                reply = "No valid stocks found."

        # ---------- AI ----------
        else:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost:5000",
                    "X-Title": "Financial Advisor Bot"
                },
                json={
                    "model": "meta-llama/llama-3-8b-instruct",
                    "messages": session["history"]
                },
                timeout=30
            )

            result = response.json()

            if response.status_code != 200:
                return jsonify({"reply": f"OpenRouter Error: {result}"})

            if "choices" not in result:
                return jsonify({"reply": f"Unexpected response: {result}"})

            reply = result["choices"][0]["message"]["content"]

        session["history"].append({"role": "assistant", "content": reply})
        session.modified = True

        return jsonify({"reply": reply})

    except Exception as e:
        print("Chat Error:", traceback.format_exc())
        return jsonify({"reply": str(e)}), 500


# ---------------- CLEAR ----------------
@app.route("/clear", methods=["POST"])
def clear_chat():
    session.pop("history", None)
    return jsonify({"status": "Chat cleared"})


# ---------------- EXPORT PDF ----------------
@app.route("/export")
def export_chat():
    if "history" not in session or not session["history"]:
        return "No chat history to export.", 400

    filepath = "chat_history.pdf"

    doc = SimpleDocTemplate(filepath, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    for msg in session["history"]:
        role = msg["role"].capitalize()
        content = msg["content"]
        elements.append(Paragraph(f"<b>{role}:</b> {content}", styles["Normal"]))
        elements.append(Spacer(1, 0.2 * inch))

    doc.build(elements)

    return send_file(filepath, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
