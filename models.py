from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    mot_de_passe = db.Column(db.String(200), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class Chantier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    adresse = db.Column(db.String(200), nullable=False)
    budget_total = db.Column(db.Float, nullable=False)
    date_debut = db.Column(db.Date, nullable=False)
    date_fin_prevue = db.Column(db.Date, nullable=False)
    statut = db.Column(db.String(50), default='En cours')
    description = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    phases = db.relationship('Phase', backref='chantier', lazy=True, cascade='all, delete-orphan')
    depenses = db.relationship('Depense', backref='chantier', lazy=True, cascade='all, delete-orphan')
    ouvriers = db.relationship('Ouvrier', backref='chantier', lazy=True, cascade='all, delete-orphan')
    photos = db.relationship('Photo', backref='chantier', lazy=True, cascade='all, delete-orphan')

    def avancement_global(self):
        if not self.phases:
            return 0
        total = sum(p.avancement for p in self.phases)
        return round(total / len(self.phases))

    def total_depenses(self):
        return sum(d.montant for d in self.depenses)

    def reste_budget(self):
        return self.budget_total - self.total_depenses()

    def pourcentage_budget(self):
        if self.budget_total == 0:
            return 0
        return round((self.total_depenses() / self.budget_total) * 100)

class Phase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    avancement = db.Column(db.Integer, default=0)  # 0 à 100
    ordre = db.Column(db.Integer, default=0)
    chantier_id = db.Column(db.Integer, db.ForeignKey('chantier.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    taches = db.relationship('Tache', backref='phase', lazy=True, cascade='all, delete-orphan')

class Tache(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    statut = db.Column(db.String(50), default='À faire')  # À faire, En cours, Terminée
    responsable = db.Column(db.String(100), nullable=True)
    date_limite = db.Column(db.Date, nullable=True)
    phase_id = db.Column(db.Integer, db.ForeignKey('phase.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class Depense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    montant = db.Column(db.Float, nullable=False)
    categorie = db.Column(db.String(100), nullable=False)
    date_depense = db.Column(db.Date, nullable=False)
    fournisseur = db.Column(db.String(100), nullable=True)
    note = db.Column(db.Text, nullable=True)
    chantier_id = db.Column(db.Integer, db.ForeignKey('chantier.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class Ouvrier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    metier = db.Column(db.String(100), nullable=False)  # Maçon, Électricien, Plombier...
    telephone = db.Column(db.String(20), nullable=True)
    salaire_journalier = db.Column(db.Float, nullable=False)
    chantier_id = db.Column(db.Integer, db.ForeignKey('chantier.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    presences = db.relationship('Presence', backref='ouvrier', lazy=True, cascade='all, delete-orphan')

    def total_jours(self):
        return len(self.presences)

    def total_salaire(self):
        return self.total_jours() * self.salaire_journalier

class Presence(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date_presence = db.Column(db.Date, nullable=False)
    demi_journee = db.Column(db.Boolean, default=False)
    note = db.Column(db.String(200), nullable=True)
    ouvrier_id = db.Column(db.Integer, db.ForeignKey('ouvrier.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class Photo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom_fichier = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(200), nullable=True)
    phase = db.Column(db.String(100), nullable=True)
    date_photo = db.Column(db.Date, nullable=False)
    chantier_id = db.Column(db.Integer, db.ForeignKey('chantier.id'), nullable=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
