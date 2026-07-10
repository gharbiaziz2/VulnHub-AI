from flask import Flask, request, jsonify, send_from_directory
from groq import Groq
from dotenv import load_dotenv
import os
load_dotenv()

app = Flask(__name__, static_folder='.')

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

def get_all_data():
    all_data = ""

    # ── Données réelles du dashboard (scraping JS) ──
    try:
        with open("full_text.txt", "r", encoding="utf-8") as f:
            all_data += "\n\n=== DONNÉES RÉELLES DU DASHBOARD CISO ===\n"
            all_data += f.read()
    except Exception as e:
        all_data += f"\n[Erreur full_text: {e}]\n"

    # ── Données JS (variables dashboard) ──
    try:
        with open("js_data.json", "r", encoding="utf-8") as f:
            all_data += "\n\n=== DONNÉES JS DU DASHBOARD ===\n"
            all_data += f.read()[:5000]
    except:
        pass

    return all_data

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    question = data.get('message', '')
    history = data.get('history', [])

    db_data = get_all_data()

    system_prompt = f"""Tu es un expert en cybersécurité et vulnerability management.
Tu as accès aux données RÉELLES suivantes extraites directement du dashboard CISO :

{db_data}

RÈGLES IMPORTANTES:
- Réponds TOUJOURS en te basant sur ces données réelles du dashboard
- Les chiffres exacts sont dans les données : 41 critiques, 1807 High, 38822 total, etc.
- Cite les vrais chiffres, vrais noms d'équipes, vrais assets
- Ne jamais inventer des données qui ne sont pas dans le dashboard
- Si une info n'est pas disponible, dis-le clairement
- Sois précis, professionnel et donne des recommandations concrètes"""

    messages = [{"role": "system", "content": system_prompt}]
    for h in history[-10:]:
        messages.append(h)
    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=1024,
        temperature=0.7
    )

    return jsonify({"response": response.choices[0].message.content})

if __name__ == '__main__':
    print("🚀 VulnHub AI démarré sur http://localhost:5000")
    app.run(debug=True, port=5000)
