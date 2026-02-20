# 🏗️ Suivi Chantier — Application Flask

Application web complète pour gérer vos chantiers de construction.

---

## 📁 Structure du projet

```
chantier/
│
├── app.py                  ← Application principale Flask
├── models.py               ← Modèles base de données
├── rapport_pdf.py          ← Générateur de rapports PDF
├── requirements.txt        ← Dépendances Python
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── inscription.html
│   ├── index.html
│   ├── ajouter_chantier.html
│   ├── detail_chantier.html
│   ├── depenses.html
│   ├── ouvriers.html
│   ├── detail_ouvrier.html
│   └── photos.html
│
└── static/
    └── style.css
```

---

## ⚙️ Installation

### 1. Installer Python
Télécharger Python 3.10+ sur https://python.org

### 2. Installer les dépendances
Ouvrir le terminal dans le dossier du projet et taper :

```bash
pip install flask flask-sqlalchemy flask-login flask-bcrypt pillow reportlab
```

### 3. Lancer l'application

```bash
python app.py
```

### 4. Ouvrir dans le navigateur
```
http://127.0.0.1:5000
```

---

## 🚀 Fonctionnalités

| Fonctionnalité | Description |
|---|---|
| 🔐 Login / Inscription | Compte sécurisé par utilisateur |
| 🏗️ Chantiers | Créer, gérer, suivre vos chantiers |
| 📊 Phases & Tâches | Décomposer le chantier en phases avec tâches |
| 💸 Dépenses | Suivi budget avec alertes dépassement |
| 👷 Ouvriers | Gestion main d'œuvre et présences |
| 📸 Photos | Galerie photos avec lightbox |
| 📄 Rapport PDF | Export PDF complet du chantier |

---

## ℹ️ Notes importantes

- La base de données `chantier.db` se crée automatiquement au premier lancement
- Les photos sont stockées dans `static/uploads/`
- Les rapports PDF sont générés dans le dossier `rapports/`
- Chaque utilisateur voit uniquement ses propres chantiers

---

## 🔄 Mise à jour de la base de données

Si vous ajoutez de nouvelles fonctionnalités qui modifient les modèles,
supprimez `chantier.db` et relancez `python app.py` pour recréer la base.
