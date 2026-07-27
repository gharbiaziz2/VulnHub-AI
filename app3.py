from flask import Flask, request, jsonify, send_from_directory
from groq import Groq
import os
import json

app = Flask(__name__, static_folder='.')

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

def get_all_data():
    all_data = ""
    try:
        with open("full_text.txt", "r", encoding="utf-8") as f:
            all_data += "\n\n=== DONNEES REELLES DU DASHBOARD CISO ===\n"
            all_data += f.read()
    except Exception as e:
        all_data += f"\n[Erreur full_text: {e}]\n"
    try:
        with open("js_data.json", "r", encoding="utf-8") as f:
            all_data += "\n\n=== DONNEES JS DU DASHBOARD ===\n"
            all_data += f.read()[:5000]
    except:
        pass
    return all_data

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# ── 1. CHATBOT ──
@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    question = data.get('message', '')
    history = data.get('history', [])
    db_data = get_all_data()

    system_prompt = (
        "Tu es un expert en cybersecurite et vulnerability management. "
        "Tu as acces aux donnees REELLES suivantes extraites directement du dashboard CISO:\n\n"
        + db_data +
        "\n\nREGLES IMPORTANTES:\n"
        "- Reponds TOUJOURS en te basant sur ces donnees reelles du dashboard\n"
        "- Les chiffres exacts sont dans les donnees : 41 critiques, 1807 High, 38822 total\n"
        "- Cite les vrais chiffres, vrais noms d equipes, vrais assets\n"
        "- Ne jamais inventer des donnees qui ne sont pas dans le dashboard\n"
        "- Si la question n est pas liee a la cybersecurite, reponds que tu es specialise uniquement dans les vulnerabilites\n"
        "- Sois precis, professionnel et donne des recommandations concretes"
    )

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

# ── 2. AI RISK SCORING ──
@app.route('/score', methods=['POST'])
def score():
    data = request.json
    cve_id = data.get('cve_id', '')
    description = data.get('description', '')
    cvss = data.get('cvss', '')
    epss = data.get('epss', '')
    kev = data.get('kev', False)
    asset_type = data.get('asset_type', '')
    environment = data.get('environment', '')
    internet_facing = data.get('internet_facing', False)

    prompt = (
        "Tu es un expert en cybersecurite. Analyse cette vulnerabilite et genere un score de risque contextuel.\n\n"
        f"CVE: {cve_id}\n"
        f"Description: {description}\n"
        f"CVSS Score: {cvss}\n"
        f"EPSS Score: {epss}\n"
        f"KEV Listed: {kev}\n"
        f"Asset Type: {asset_type}\n"
        f"Environment: {environment}\n"
        f"Internet Facing: {internet_facing}\n\n"
        "Reponds UNIQUEMENT en JSON avec ce format exact:\n"
        '{"risk_score": <0-100>, "tier": "<Critical|High|Medium|Low>", '
        '"justification": "<2 phrases>", '
        '"sla": "<Patch within 24h|Patch within 7 days|Patch within 30 days|Next patch cycle>", '
        '"attack_vector": "<comment exploiter dans cet environnement>"}'
    )

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512,
        temperature=0.3
    )

    try:
        text = response.choices[0].message.content
        start = text.find('{')
        end = text.rfind('}') + 1
        result = json.loads(text[start:end])
    except:
        result = {
            "risk_score": 50,
            "tier": "Medium",
            "justification": "Score calcule par defaut.",
            "sla": "Patch within 30 days",
            "attack_vector": "Non disponible"
        }

    return jsonify(result)

# ── 3. AI RUNBOOK GENERATOR ──
@app.route('/runbook', methods=['POST'])
def runbook():
    data = request.json
    cve_id = data.get('cve_id', '')
    description = data.get('description', '')
    platform = data.get('platform', 'Linux')
    cvss = data.get('cvss', '')

    prompt = (
        "Tu es un expert en cybersecurite. Genere un runbook de remediation complet et professionnel.\n\n"
        f"CVE ID: {cve_id}\n"
        f"Description: {description}\n"
        f"Platform: {platform}\n"
        f"CVSS: {cvss}\n\n"
        f"Genere un runbook complet en Markdown avec ces sections:\n"
        f"# Runbook de Remediation - {cve_id}\n"
        "## 1. Resume Executif\n"
        "## 2. Versions Affectees et Detection\n"
        f"## 3. Etapes de Remediation (adapte a {platform})\n"
        "## 4. Verification\n"
        "## 5. Procedure de Rollback\n"
        "## 6. References\n\n"
        "Sois precis, technique et professionnel. Inclus des commandes shell reelles."
    )

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.3
    )

    return jsonify({"runbook": response.choices[0].message.content, "cve_id": cve_id})

if __name__ == '__main__':
    print("VulnHub AI demarre sur http://localhost:5000")
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
