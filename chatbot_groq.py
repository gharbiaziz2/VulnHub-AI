from dotenv import load_dotenv
import os
load_dotenv()

# 🔑 Mets ta clé API Groq ici
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)

def get_data_from_db():
    """Récupère toutes les données de la base de données"""
    conn = sqlite3.connect("vulnhub.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    all_data = ""
    for table in tables:
        table_name = table[0]
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 30")
        rows = cursor.fetchall()
        cursor.execute(f"PRAGMA table_info({table_name})")
        cols = [col[1] for col in cursor.fetchall()]
        
        if rows:
            all_data += f"\n\n=== {table_name} ===\n"
            all_data += " | ".join(cols) + "\n"
            for row in rows:
                all_data += " | ".join([str(r) for r in row]) + "\n"
    
    conn.close()
    return all_data

def chat_with_groq(question, history=[]):
    """Envoie une question à Groq avec le contexte des données"""
    
    data = get_data_from_db()
    
    system_prompt = f"""Tu es un expert en cybersécurité et vulnerability management.
Tu as accès aux données suivantes extraites d'un dashboard CISO de gestion des vulnérabilités :

{data}

Réponds aux questions de l'utilisateur en te basant sur ces données.
Sois précis, professionnel et donne des recommandations concrètes.
Réponds en français."""

    messages = [{"role": "system", "content": system_prompt}]
    
    # Ajouter l'historique
    for h in history:
        messages.append(h)
    
    messages.append({"role": "user", "content": question})
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=1024,
        temperature=0.7
    )
    
    return response.choices[0].message.content

def main():
    print("=" * 50)
    print("🛡️  VulnHub AI Chatbot - Powered by Groq")
    print("=" * 50)
    print("Posez vos questions sur les vulnérabilités.")
    print("Tapez 'quit' pour quitter.\n")
    
    history = []
    
    while True:
        question = input("Vous: ").strip()
        
        if question.lower() in ['quit', 'exit', 'q']:
            print("Au revoir ! 👋")
            break
        
        if not question:
            continue
        
        print("\n🤖 Groq AI: ", end="", flush=True)
        response = chat_with_groq(question, history)
        print(response)
        print()
        
        # Garder l'historique
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": response})
        
        # Max 10 messages dans l'historique
        if len(history) > 10:
            history = history[-10:]

if __name__ == "__main__":
    main()
