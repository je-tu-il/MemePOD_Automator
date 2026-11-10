# Architecture Technique & Spécifications — MemePOD Automator

## 1. Vue d'Ensemble
MemePOD Automator est une suite logicielle autonome dédiée à l'industrialisation de boutiques Print-On-Demand (POD) virales (TikTok Shop, Etsy, Shopify). Elle intègre l'analyse de signaux faibles et de mèmes viraux, un studio de mockup interactif, un simulateur économique prédictif de marges et de ROAS, ainsi qu'une bibliothèque de pipelines n8n prêts pour la production.

---

## 2. Architecture des Composants

```
┌────────────────────────────────────────────────────────┐
│                   MemePOD Automator                    │
├─────────────────────┬──────────────────┬───────────────┤
│    Frontend Web     │  Serveur Python  │ Pipelines n8n │
│  (index.html / Canvas)│  (server.py:8084)│ (workflows/)  │
└──────────┬──────────┴────────┬─────────┴───────┬───────┘
           │                   │                 │
           ▼                   ▼                 ▼
  ┌─────────────────┐ ┌─────────────────┐ ┌───────────────┐
  │ Mockup Studio   │ │ Gemini API /    │ │ Bright Data   │
  │ - T-shirt       │ │ Fallback Heur.  │ │ Google Sheets │
  │ - Hoodie        │ │ Slogans + Midj. │ │ Twilio Alert  │
  │ - Mug Céramique │ │ Margin Engine   │ │ LangChain B2B │
  └─────────────────┘ └─────────────────┘ └───────────────┘
```

### 2.1 Moteur Serveur (`server.py`)
- **Port d'écoute** : `8084`
- **Endpoints REST** :
  - `GET /health` : Monitoring de santé de l'application.
  - `GET /api/workflows` : Découverte et métadonnées des workflows n8n.
  - `GET /api/workflows/download/<filename>` : Téléchargement unitaire des fichiers JSON n8n.
  - `POST /api/generate_slogan` : Génération de 3 concepts POD avec slogans percutants, prompt Midjourney, produit cible et ROAS estimé.
  - `POST /api/calc_margin` : Moteur de calcul financier (revenu net, CPA max toléré, frais Stripe/Shopify, seuil de rentabilité).

### 2.2 Studio Interactif Canvas (`index.html`)
- Moteur de rendu HTML5 Canvas vectoriel avec dessin géométrique des textiles (T-shirt oversize, Hoodie avec poche kangourou, Mug céramique).
- Text-wrapping dynamique multi-lignes avec sélection de typographies (Impact mème, Sans-Serif moderne, Monospace tech, Serif).
- Export direct de mockup PNG pour fiches produits.

### 2.3 Pipelines n8n Inclus (`workflows/`)
1. **TikTok Meme POD Hunter** (`workflow_meme_tiktok.json`) :
   - Connecteurs : Bright Data Discover API + Google Sheets.
   - Fonction : Extraction automatisée des tendances émergentes et stockage structuré.
2. **Vision AI & WhatsApp Alert** (`workflow_modifie.json`) :
   - Connecteurs : Gemini Vision API + Twilio WhatsApp.
   - Fonction : Audit visuel automatique des créations et notification mobile push.
3. **LangChain B2B Lead Engine** (`workflow_a_envoyer.json`) :
   - Connecteurs : LangChain Agent + Crunchbase + LinkedIn + Scraper.
   - Fonction : Prospection automatique de marques partenaires et influenceurs.

---

## 3. Déploiement et Utilisation

### Lancement Rapide (Windows)
Double-cliquer sur `Lancer_Projet.bat`. Le script vérifie l'environnement Python et ouvre le tableau de bord sur `http://localhost:8084`.

### Tests Unitaires et Intégration
Exécuter `run_tests.bat` ou la commande :
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Déploiement Conteneurisé (Docker)
```bash
docker build -t memepod-automator .
docker run -d -p 8084:8084 --name memepod memepod-automator
```
