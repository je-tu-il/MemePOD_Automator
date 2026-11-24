"""
MemePOD Automator - Backend Server
Autonomous Print-On-Demand & Viral Meme Intelligence Pipeline
Port: 8084
"""
import os
import sys
import json
import http.server
import socketserver
import urllib.parse
import urllib.request
import traceback

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

PORT = 8084
WORKFLOWS_DIR = os.path.join(BASE_DIR, "workflows")
auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

FALLBACK_SLOGANS = {
    "dev": [
        {"slogan": "Works on my machine, so ship my machine.", "visual": "Retro terminal window with a cartoon server burning peacefully in the background.", "product": "T-shirt Noir Brodé", "roas": "3.8x"},
        {"slogan": "It's not a bug, it's an undocumented feature.", "visual": "Minimalist barcode morphing into a coffee cup with binary vapor.", "product": "Mug Céramique Mat", "roas": "4.2x"},
        {"slogan": "Git commit -m 'Fixed everything (probably)'", "visual": "Vintage postal stamp with an astronaut floating towards a missing git branch.", "product": "Hoodie Oversize", "roas": "3.5x"}
    ],
    "gym": [
        {"slogan": "Everything hurts and I'm dying, let's do one more set.", "visual": "Bold typography silhouette of a deadlift with neon distress lines.", "product": "T-shirt Coupe Athlétique", "roas": "4.0x"},
        {"slogan": "My pre-workout has more caffeine than your survival instinct.", "visual": "Vintage apothecary chemical formula label for raw energy.", "product": "Gourde Inox Gravée", "roas": "3.9x"}
    ],
    "finance": [
        {"slogan": "Buy high, sell low, cry in portfolio.", "visual": "Candlestick chart crashing straight into a moon that is actually a crying face.", "product": "Hoodie Minimaliste", "roas": "4.5x"},
        {"slogan": "Trust me, I have an Excel spreadsheet.", "visual": "Sleek retro 90s spreadsheet grid with gilded gold borders.", "product": "Mug Bureau", "roas": "3.6x"}
    ]
}

def query_gemini_slogan(niche, tone):
    if not GEMINI_API_KEY:
        return local_slogans(niche)

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = f"""Tu es un directeur artistique et stratège E-commerce Print-On-Demand (POD) viral sur TikTok.
Niche cible: {niche}
Tonalité: {tone}

Génère exactement 3 concepts de produits POD viraux au format JSON strict.
Chaque concept doit contenir:
- slogan: phrase courte, percutante, drôle ou statutaire, optimisée pour vente sur t-shirt/sweat
- visual: description ultra-précise du visuel graphique pour Midjourney/Flux
- product: produit Printful recommandé (ex: T-shirt Oversize, Hoodie, Mug céramique)
- target: cible démographique précise TikTok
- hashtags: 4 hashtags viraux
- roas_est: estimation ROAS (ex: "3.9x")

Format de réponse: JSON pur uniquement, sans markdown:
[
  {{"slogan": "...", "visual": "...", "product": "...", "target": "...", "hashtags": ["...", "..."], "roas_est": "..."}}
]"""

    try:
        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1000}
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            text = res_data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            return json.loads(text.strip())
    except Exception as error:
        print(f"[Gemini API fallback] {type(error).__name__}")
        return local_slogans(niche)


def local_slogans(niche):
    key = "dev"
    for k in FALLBACK_SLOGANS:
        if k in niche.lower():
            key = k
            break
    res = []
    for item in FALLBACK_SLOGANS[key]:
        res.append({
            "slogan": item["slogan"],
            "visual": item["visual"],
            "product": item["product"],
            "target": f"Passionnés de {niche} (18-35 ans)",
            "hashtags": [f"#{niche.replace(' ', '')}", "#PrintOnDemand", "#TikTokShop", "#Trend"],
            "roas_est": item["roas"]
        })
    return res

class MemePODHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "MemePOD Automator", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return

        if path == "/api/auth/me":
            ok, user_payload = get_authenticated_user(self, auth_engine)
            if not ok:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
            return

        if path == "/api/workflows":
            workflows = []
            if os.path.exists(WORKFLOWS_DIR):
                for f in os.listdir(WORKFLOWS_DIR):
                    if f.endswith(".json"):
                        fpath = os.path.join(WORKFLOWS_DIR, f)
                        try:
                            with open(fpath, "r", encoding="utf-8") as wf_file:
                                data = json.load(wf_file)
                                nodes_count = len(data.get("nodes", []))
                                name = data.get("name", f.replace(".json", "").replace("_", " ").title())
                                workflows.append({
                                    "filename": f,
                                    "name": name,
                                    "nodes": nodes_count,
                                    "size_kb": round(os.path.getsize(fpath) / 1024, 1),
                                    "download_url": f"/api/workflows/download/{f}"
                                })
                        except Exception:
                            pass
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"workflows": workflows}).encode("utf-8"))
            return

        if path.startswith("/api/workflows/download/"):
            fname = os.path.basename(path.replace("/api/workflows/download/", ""))
            fpath = os.path.join(WORKFLOWS_DIR, fname)
            if os.path.exists(fpath):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Disposition", f"attachment; filename={fname}")
                self.end_headers()
                with open(fpath, "rb") as f_in:
                    self.wfile.write(f_in.read())
                return
            else:
                self.send_response(404)
                self.end_headers()
                return

        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}

        # 1. Routes Auth
        if handle_auth_routes(self, parsed, payload, auth_engine):
            return

        if parsed.path == "/api/generate_slogan":
            niche = payload.get("niche", "Développeur web fatigué")
            tone = payload.get("tone", "Satirique & percutant")
            concepts = query_gemini_slogan(niche, tone)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "niche": niche, "concepts": concepts}).encode("utf-8"))
            return

        if parsed.path == "/api/calc_margin":
            retail_price = float(payload.get("retail_price", 29.90))
            cost_price = float(payload.get("cost_price", 11.50))
            shipping = float(payload.get("shipping", 4.90))
            shipping_charged = float(payload.get("shipping_charged", 0.0))
            cpa = float(payload.get("cpa", 7.00))
            platform_fee_pct = float(payload.get("platform_fee_pct", 5.0)) / 100.0

            total_revenue = retail_price + shipping_charged
            platform_fee = total_revenue * platform_fee_pct
            total_cost = cost_price + shipping + cpa + platform_fee
            net_profit = total_revenue - total_cost
            net_margin_pct = (net_profit / total_revenue) * 100 if total_revenue > 0 else 0
            breakeven_roas = total_revenue / (total_revenue - (cost_price + shipping + platform_fee)) if (total_revenue - (cost_price + shipping + platform_fee)) > 0 else 99.0

            monthly_units = int(payload.get("monthly_units", 300))
            monthly_net_profit = net_profit * monthly_units
            monthly_revenue = total_revenue * monthly_units

            result = {
                "retail_price": round(retail_price, 2),
                "total_revenue": round(total_revenue, 2),
                "total_cost": round(total_cost, 2),
                "platform_fee": round(platform_fee, 2),
                "net_profit_per_unit": round(net_profit, 2),
                "net_margin_pct": round(net_margin_pct, 1),
                "breakeven_roas": round(breakeven_roas, 2),
                "monthly_units": monthly_units,
                "monthly_revenue": round(monthly_revenue, 2),
                "monthly_net_profit": round(monthly_net_profit, 2)
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "metrics": result}).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), MemePODHandler) as httpd:
        print(f"[MemePOD Automator] Serveur actif sur http://localhost:{PORT}")
        httpd.serve_forever()
