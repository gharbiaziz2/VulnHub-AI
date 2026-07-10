import asyncio
from playwright.async_api import async_playwright
import json
import sqlite3
import re

URL = "https://innocapcisodash001.z9.web.core.windows.net/"

async def scrape():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print("🔍 Ouverture du dashboard...")
        await page.goto(URL, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(3000)
        
        print("✅ Page chargée ! Extraction des données...")
        
        # Extraire tout le texte visible
        full_text = await page.evaluate("""() => document.body.innerText""")
        
        # Extraire toutes les tables
        tables_data = await page.evaluate("""() => {
            const tables = [];
            document.querySelectorAll('table').forEach(t => {
                const rows = [];
                t.querySelectorAll('tr').forEach(tr => {
                    const cells = [];
                    tr.querySelectorAll('th,td').forEach(td => cells.push(td.innerText.trim()));
                    if(cells.length) rows.push(cells);
                });
                if(rows.length) tables.push(rows);
            });
            return tables;
        }""")
        
        # Extraire les cards/metrics
        cards_data = await page.evaluate("""() => {
            const cards = [];
            document.querySelectorAll('.card, .metric, .stat, .kpi, [class*="card"], [class*="metric"]').forEach(el => {
                const text = el.innerText.trim();
                if(text && text.length > 2 && text.length < 500) cards.push(text);
            });
            return cards;
        }""")

        # Extraire les variables JS (données du dashboard)
        js_data = await page.evaluate("""() => {
            const results = {};
            // Chercher les données dans window
            for(let key in window) {
                try {
                    const val = window[key];
                    if(val && typeof val === 'object' && !['document','window','navigator'].includes(key)) {
                        const str = JSON.stringify(val);
                        if(str && str.length > 100 && str.length < 100000) {
                            results[key] = val;
                        }
                    }
                } catch(e) {}
            }
            return results;
        }""")
        
        await browser.close()
        
        print(f"✅ {len(tables_data)} tables extraites")
        print(f"✅ {len(cards_data)} cards extraites")
        print(f"✅ {len(js_data)} variables JS trouvées")
        
        # Sauvegarder
        with open("full_text.txt", "w", encoding="utf-8") as f:
            f.write(full_text)
        print("✅ Texte complet sauvegardé: full_text.txt")
        
        with open("js_data.json", "w", encoding="utf-8") as f:
            json.dump(js_data, f, ensure_ascii=False, indent=2, default=str)
        print("✅ Données JS sauvegardées: js_data.json")
        
        # Sauvegarder dans SQLite
        conn = sqlite3.connect("vulnhub.db")
        cursor = conn.cursor()
        
        cursor.execute("""CREATE TABLE IF NOT EXISTS full_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT
        )""")
        cursor.execute("DELETE FROM full_content")
        cursor.execute("INSERT INTO full_content (content) VALUES (?)", (full_text,))
        
        for i, table in enumerate(tables_data):
            if table:
                cursor.execute(f"""CREATE TABLE IF NOT EXISTS js_table_{i} (
                    data TEXT
                )""")
                cursor.execute(f"DELETE FROM js_table_{i}")
                for row in table:
                    cursor.execute(f"INSERT INTO js_table_{i} (data) VALUES (?)", (str(row),))
        
        conn.commit()
        conn.close()
        print("✅ Données sauvegardées dans vulnhub.db")
        
        print("\n🎉 Scraping JS terminé !")
        print("\n📋 Aperçu des données:")
        print(full_text[:2000])

asyncio.run(scrape())
