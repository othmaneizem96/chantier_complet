from flask import Flask, render_template, request, redirect, url_for, send_file, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from models import db, Chantier, Phase, Tache, Depense, Ouvrier, Presence, Photo, User
from datetime import datetime
import os
import uuid
from PIL import Image
from werkzeug.utils import secure_filename
from rapport_pdf import generer_rapport

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chantier.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
app.secret_key = 'votre_cle_secrete_changez_moi'

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

os.makedirs(os.path.join('static', 'uploads'), exist_ok=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file):
    ext = file.filename.rsplit('.', 1)[1].lower()
    nom_fichier = f"{uuid.uuid4().hex}.{ext}"
    chemin = os.path.join(app.config['UPLOAD_FOLDER'], nom_fichier)
    img = Image.open(file)
    img.thumbnail((1200, 1200), Image.LANCZOS)
    img.save(chemin, optimize=True, quality=85)
    return nom_fichier

# =====================
# AUTH
# =====================

@app.route('/inscription', methods=['GET', 'POST'])
def inscription():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        mdp = request.form['mot_de_passe']
        confirm = request.form['confirmer']
        if mdp != confirm:
            flash('Les mots de passe ne correspondent pas.', 'danger')
            return redirect(url_for('inscription'))
        if User.query.filter_by(email=email).first():
            flash('Cet email est déjà utilisé.', 'danger')
            return redirect(url_for('inscription'))
        hash_mdp = bcrypt.generate_password_hash(mdp).decode('utf-8')
        user = User(nom=nom, email=email, mot_de_passe=hash_mdp)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash(f'Bienvenue {nom} ! Votre compte a été créé.', 'success')
        return redirect(url_for('index'))
    return render_template('inscription.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form['email']
        mdp = request.form['mot_de_passe']
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.mot_de_passe, mdp):
            login_user(user, remember='remember' in request.form)
            flash(f'Bienvenue {user.nom} !', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Email ou mot de passe incorrect.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Vous êtes déconnecté.', 'info')
    return redirect(url_for('login'))

# =====================
# CHANTIERS
# =====================

@app.route('/')
@login_required
def index():
    chantiers = Chantier.query.filter_by(user_id=current_user.id).order_by(Chantier.date_creation.desc()).all()
    return render_template('index.html', chantiers=chantiers)

@app.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_chantier():
    if request.method == 'POST':
        nouveau_chantier = Chantier(
            nom=request.form['nom'],
            adresse=request.form['adresse'],
            budget_total=float(request.form['budget_total']),
            date_debut=datetime.strptime(request.form['date_debut'], '%Y-%m-%d').date(),
            date_fin_prevue=datetime.strptime(request.form['date_fin_prevue'], '%Y-%m-%d').date(),
            description=request.form.get('description', ''),
            user_id=current_user.id
        )
        db.session.add(nouveau_chantier)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('ajouter_chantier.html')

@app.route('/chantier/<int:id>')
@login_required
def detail_chantier(id):
    chantier = Chantier.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    phases = Phase.query.filter_by(chantier_id=id).order_by(Phase.ordre).all()
    return render_template('detail_chantier.html', chantier=chantier, phases=phases)

@app.route('/chantier/<int:id>/statut', methods=['POST'])
@login_required
def modifier_statut(id):
    chantier = Chantier.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    chantier.statut = request.form['statut']
    db.session.commit()
    return redirect(url_for('detail_chantier', id=id))

@app.route('/chantier/<int:id>/supprimer', methods=['POST'])
@login_required
def supprimer_chantier(id):
    chantier = Chantier.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(chantier)
    db.session.commit()
    return redirect(url_for('index'))

# =====================
# PHASES
# =====================

@app.route('/chantier/<int:chantier_id>/phase/ajouter', methods=['POST'])
@login_required
def ajouter_phase(chantier_id):
    Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    nombre_phases = Phase.query.filter_by(chantier_id=chantier_id).count()
    nouvelle_phase = Phase(
        nom=request.form['nom'],
        description=request.form.get('description', ''),
        chantier_id=chantier_id,
        ordre=nombre_phases + 1
    )
    db.session.add(nouvelle_phase)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

@app.route('/phase/<int:phase_id>/avancement', methods=['POST'])
@login_required
def modifier_avancement(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    phase.avancement = int(request.form['avancement'])
    db.session.commit()
    return redirect(url_for('detail_chantier', id=phase.chantier_id))

@app.route('/phase/<int:phase_id>/supprimer', methods=['POST'])
@login_required
def supprimer_phase(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    chantier_id = phase.chantier_id
    db.session.delete(phase)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

# =====================
# TÂCHES
# =====================

@app.route('/phase/<int:phase_id>/tache/ajouter', methods=['POST'])
@login_required
def ajouter_tache(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    date_limite = None
    if request.form.get('date_limite'):
        date_limite = datetime.strptime(request.form['date_limite'], '%Y-%m-%d').date()
    nouvelle_tache = Tache(
        nom=request.form['nom'],
        responsable=request.form.get('responsable', ''),
        date_limite=date_limite,
        phase_id=phase_id
    )
    db.session.add(nouvelle_tache)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=phase.chantier_id))

@app.route('/tache/<int:tache_id>/statut', methods=['POST'])
@login_required
def modifier_statut_tache(tache_id):
    tache = Tache.query.get_or_404(tache_id)
    tache.statut = request.form['statut']
    db.session.commit()
    return redirect(url_for('detail_chantier', id=tache.phase.chantier_id))

@app.route('/tache/<int:tache_id>/supprimer', methods=['POST'])
@login_required
def supprimer_tache(tache_id):
    tache = Tache.query.get_or_404(tache_id)
    chantier_id = tache.phase.chantier_id
    db.session.delete(tache)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

# =====================
# DÉPENSES
# =====================

CATEGORIES = ['Matériaux', "Main d'œuvre", 'Transport', 'Équipement', 'Administratif', 'Autre']

@app.route('/chantier/<int:chantier_id>/depenses')
@login_required
def depenses_chantier(chantier_id):
    chantier = Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    depenses = Depense.query.filter_by(chantier_id=chantier_id).order_by(Depense.date_depense.desc()).all()
    par_categorie = {}
    for d in depenses:
        par_categorie[d.categorie] = par_categorie.get(d.categorie, 0) + d.montant
    return render_template('depenses.html', chantier=chantier, depenses=depenses,
                           par_categorie=par_categorie, categories=CATEGORIES)

@app.route('/chantier/<int:chantier_id>/depense/ajouter', methods=['POST'])
@login_required
def ajouter_depense(chantier_id):
    Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    nouvelle_depense = Depense(
        description=request.form['description'],
        montant=float(request.form['montant']),
        categorie=request.form['categorie'],
        date_depense=datetime.strptime(request.form['date_depense'], '%Y-%m-%d').date(),
        fournisseur=request.form.get('fournisseur', ''),
        note=request.form.get('note', ''),
        chantier_id=chantier_id
    )
    db.session.add(nouvelle_depense)
    db.session.commit()
    return redirect(url_for('depenses_chantier', chantier_id=chantier_id))

@app.route('/depense/<int:depense_id>/supprimer', methods=['POST'])
@login_required
def supprimer_depense(depense_id):
    depense = Depense.query.get_or_404(depense_id)
    chantier_id = depense.chantier_id
    db.session.delete(depense)
    db.session.commit()
    return redirect(url_for('depenses_chantier', chantier_id=chantier_id))

# =====================
# OUVRIERS
# =====================

METIERS = ['Maçon', 'Électricien', 'Plombier', 'Carreleur', 'Peintre', 'Menuisier', 'Ferrailleur', 'Manœuvre', 'Chef chantier', 'Autre']

@app.route('/chantier/<int:chantier_id>/ouvriers')
@login_required
def ouvriers_chantier(chantier_id):
    chantier = Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    ouvriers = Ouvrier.query.filter_by(chantier_id=chantier_id).all()
    total_salaires = sum(o.total_salaire() for o in ouvriers)
    return render_template('ouvriers.html', chantier=chantier, ouvriers=ouvriers,
                           metiers=METIERS, total_salaires=total_salaires)

@app.route('/chantier/<int:chantier_id>/ouvrier/ajouter', methods=['POST'])
@login_required
def ajouter_ouvrier(chantier_id):
    Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    nouvel_ouvrier = Ouvrier(
        nom=request.form['nom'],
        metier=request.form['metier'],
        telephone=request.form.get('telephone', ''),
        salaire_journalier=float(request.form['salaire_journalier']),
        chantier_id=chantier_id
    )
    db.session.add(nouvel_ouvrier)
    db.session.commit()
    return redirect(url_for('ouvriers_chantier', chantier_id=chantier_id))

@app.route('/ouvrier/<int:ouvrier_id>/supprimer', methods=['POST'])
@login_required
def supprimer_ouvrier(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    chantier_id = ouvrier.chantier_id
    db.session.delete(ouvrier)
    db.session.commit()
    return redirect(url_for('ouvriers_chantier', chantier_id=chantier_id))

@app.route('/ouvrier/<int:ouvrier_id>/presence/ajouter', methods=['POST'])
@login_required
def ajouter_presence(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    date_presence = datetime.strptime(request.form['date_presence'], '%Y-%m-%d').date()
    existante = Presence.query.filter_by(ouvrier_id=ouvrier_id, date_presence=date_presence).first()
    if not existante:
        presence = Presence(
            date_presence=date_presence,
            demi_journee='demi_journee' in request.form,
            note=request.form.get('note', ''),
            ouvrier_id=ouvrier_id
        )
        db.session.add(presence)
        db.session.commit()
    return redirect(url_for('detail_ouvrier', ouvrier_id=ouvrier_id))

@app.route('/ouvrier/<int:ouvrier_id>/presence/<int:presence_id>/supprimer', methods=['POST'])
@login_required
def supprimer_presence(ouvrier_id, presence_id):
    presence = Presence.query.get_or_404(presence_id)
    db.session.delete(presence)
    db.session.commit()
    return redirect(url_for('detail_ouvrier', ouvrier_id=ouvrier_id))

@app.route('/ouvrier/<int:ouvrier_id>')
@login_required
def detail_ouvrier(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    presences = Presence.query.filter_by(ouvrier_id=ouvrier_id).order_by(Presence.date_presence.desc()).all()
    return render_template('detail_ouvrier.html', ouvrier=ouvrier, presences=presences)

# =====================
# PHOTOS
# =====================

@app.route('/chantier/<int:chantier_id>/photos')
@login_required
def photos_chantier(chantier_id):
    chantier = Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    photos = Photo.query.filter_by(chantier_id=chantier_id).order_by(Photo.date_photo.desc()).all()
    phases = Phase.query.filter_by(chantier_id=chantier_id).all()
    return render_template('photos.html', chantier=chantier, photos=photos, phases=phases)

@app.route('/chantier/<int:chantier_id>/photo/ajouter', methods=['POST'])
@login_required
def ajouter_photo(chantier_id):
    Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    if 'photo' not in request.files:
        return redirect(url_for('photos_chantier', chantier_id=chantier_id))
    file = request.files['photo']
    if file and allowed_file(file.filename):
        nom_fichier = save_image(file)
        nouvelle_photo = Photo(
            nom_fichier=nom_fichier,
            description=request.form.get('description', ''),
            phase=request.form.get('phase', ''),
            date_photo=datetime.strptime(request.form['date_photo'], '%Y-%m-%d').date(),
            chantier_id=chantier_id
        )
        db.session.add(nouvelle_photo)
        db.session.commit()
    return redirect(url_for('photos_chantier', chantier_id=chantier_id))

@app.route('/photo/<int:photo_id>/supprimer', methods=['POST'])
@login_required
def supprimer_photo(photo_id):
    photo = Photo.query.get_or_404(photo_id)
    chantier_id = photo.chantier_id
    chemin = os.path.join(app.config['UPLOAD_FOLDER'], photo.nom_fichier)
    if os.path.exists(chemin):
        os.remove(chemin)
    db.session.delete(photo)
    db.session.commit()
    return redirect(url_for('photos_chantier', chantier_id=chantier_id))

# =====================
# RAPPORT PDF
# =====================

@app.route('/chantier/<int:chantier_id>/rapport')
@login_required
def generer_rapport_pdf(chantier_id):
    chantier = Chantier.query.filter_by(id=chantier_id, user_id=current_user.id).first_or_404()
    phases = Phase.query.filter_by(chantier_id=chantier_id).order_by(Phase.ordre).all()
    depenses = Depense.query.filter_by(chantier_id=chantier_id).order_by(Depense.date_depense.desc()).all()
    ouvriers = Ouvrier.query.filter_by(chantier_id=chantier_id).all()
    os.makedirs('rapports', exist_ok=True)
    nom_fichier = f"rapport_{chantier.nom.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output_path = os.path.join('rapports', nom_fichier)
    generer_rapport(chantier, phases, depenses, ouvriers, output_path)
    return send_file(output_path, as_attachment=True, download_name=nom_fichier)

if __name__ == '__main__':
    app.run(debug=True)

# --- Liste des chantiers ---
@app.route('/')
def index():
    chantiers = Chantier.query.order_by(Chantier.date_creation.desc()).all()
    return render_template('index.html', chantiers=chantiers)

# --- Ajouter un chantier ---
@app.route('/ajouter', methods=['GET', 'POST'])
def ajouter_chantier():
    if request.method == 'POST':
        nouveau_chantier = Chantier(
            nom=request.form['nom'],
            adresse=request.form['adresse'],
            budget_total=float(request.form['budget_total']),
            date_debut=datetime.strptime(request.form['date_debut'], '%Y-%m-%d').date(),
            date_fin_prevue=datetime.strptime(request.form['date_fin_prevue'], '%Y-%m-%d').date(),
            description=request.form.get('description', '')
        )
        db.session.add(nouveau_chantier)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('ajouter_chantier.html')

# --- Détail d'un chantier ---
@app.route('/chantier/<int:id>')
def detail_chantier(id):
    chantier = Chantier.query.get_or_404(id)
    phases = Phase.query.filter_by(chantier_id=id).order_by(Phase.ordre).all()
    return render_template('detail_chantier.html', chantier=chantier, phases=phases)

# --- Modifier le statut ---
@app.route('/chantier/<int:id>/statut', methods=['POST'])
def modifier_statut(id):
    chantier = Chantier.query.get_or_404(id)
    chantier.statut = request.form['statut']
    db.session.commit()
    return redirect(url_for('detail_chantier', id=id))

# --- Supprimer un chantier ---
@app.route('/chantier/<int:id>/supprimer', methods=['POST'])
def supprimer_chantier(id):
    chantier = Chantier.query.get_or_404(id)
    db.session.delete(chantier)
    db.session.commit()
    return redirect(url_for('index'))

# =====================
# PHASES
# =====================

# --- Ajouter une phase ---
@app.route('/chantier/<int:chantier_id>/phase/ajouter', methods=['POST'])
def ajouter_phase(chantier_id):
    Chantier.query.get_or_404(chantier_id)
    nombre_phases = Phase.query.filter_by(chantier_id=chantier_id).count()
    nouvelle_phase = Phase(
        nom=request.form['nom'],
        description=request.form.get('description', ''),
        chantier_id=chantier_id,
        ordre=nombre_phases + 1
    )
    db.session.add(nouvelle_phase)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

# --- Modifier l'avancement d'une phase ---
@app.route('/phase/<int:phase_id>/avancement', methods=['POST'])
def modifier_avancement(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    phase.avancement = int(request.form['avancement'])
    db.session.commit()
    return redirect(url_for('detail_chantier', id=phase.chantier_id))

# --- Supprimer une phase ---
@app.route('/phase/<int:phase_id>/supprimer', methods=['POST'])
def supprimer_phase(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    chantier_id = phase.chantier_id
    db.session.delete(phase)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

# =====================
# TÂCHES
# =====================

# --- Ajouter une tâche ---
@app.route('/phase/<int:phase_id>/tache/ajouter', methods=['POST'])
def ajouter_tache(phase_id):
    phase = Phase.query.get_or_404(phase_id)
    date_limite = None
    if request.form.get('date_limite'):
        date_limite = datetime.strptime(request.form['date_limite'], '%Y-%m-%d').date()
    nouvelle_tache = Tache(
        nom=request.form['nom'],
        responsable=request.form.get('responsable', ''),
        date_limite=date_limite,
        phase_id=phase_id
    )
    db.session.add(nouvelle_tache)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=phase.chantier_id))

# --- Modifier statut d'une tâche ---
@app.route('/tache/<int:tache_id>/statut', methods=['POST'])
def modifier_statut_tache(tache_id):
    tache = Tache.query.get_or_404(tache_id)
    tache.statut = request.form['statut']
    db.session.commit()
    return redirect(url_for('detail_chantier', id=tache.phase.chantier_id))

# --- Supprimer une tâche ---
@app.route('/tache/<int:tache_id>/supprimer', methods=['POST'])
def supprimer_tache(tache_id):
    tache = Tache.query.get_or_404(tache_id)
    chantier_id = tache.phase.chantier_id
    db.session.delete(tache)
    db.session.commit()
    return redirect(url_for('detail_chantier', id=chantier_id))

# =====================
# DÉPENSES
# =====================

CATEGORIES = ['Matériaux', "Main d'œuvre", 'Transport', 'Équipement', 'Administratif', 'Autre']

@app.route('/chantier/<int:chantier_id>/depenses')
def depenses_chantier(chantier_id):
    chantier = Chantier.query.get_or_404(chantier_id)
    depenses = Depense.query.filter_by(chantier_id=chantier_id).order_by(Depense.date_depense.desc()).all()
    # Calcul par catégorie
    par_categorie = {}
    for d in depenses:
        par_categorie[d.categorie] = par_categorie.get(d.categorie, 0) + d.montant
    return render_template('depenses.html', chantier=chantier, depenses=depenses,
                           par_categorie=par_categorie, categories=CATEGORIES)

@app.route('/chantier/<int:chantier_id>/depense/ajouter', methods=['POST'])
def ajouter_depense(chantier_id):
    Chantier.query.get_or_404(chantier_id)
    nouvelle_depense = Depense(
        description=request.form['description'],
        montant=float(request.form['montant']),
        categorie=request.form['categorie'],
        date_depense=datetime.strptime(request.form['date_depense'], '%Y-%m-%d').date(),
        fournisseur=request.form.get('fournisseur', ''),
        note=request.form.get('note', ''),
        chantier_id=chantier_id
    )
    db.session.add(nouvelle_depense)
    db.session.commit()
    return redirect(url_for('depenses_chantier', chantier_id=chantier_id))

@app.route('/depense/<int:depense_id>/supprimer', methods=['POST'])
def supprimer_depense(depense_id):
    depense = Depense.query.get_or_404(depense_id)
    chantier_id = depense.chantier_id
    db.session.delete(depense)
    db.session.commit()
    return redirect(url_for('depenses_chantier', chantier_id=chantier_id))

# =====================
# OUVRIERS
# =====================

METIERS = ['Maçon', 'Électricien', 'Plombier', 'Carreleur', 'Peintre', 'Menuisier', 'Ferrailleur', 'Manœuvre', 'Chef chantier', 'Autre']

@app.route('/chantier/<int:chantier_id>/ouvriers')
def ouvriers_chantier(chantier_id):
    chantier = Chantier.query.get_or_404(chantier_id)
    ouvriers = Ouvrier.query.filter_by(chantier_id=chantier_id).all()
    total_salaires = sum(o.total_salaire() for o in ouvriers)
    return render_template('ouvriers.html', chantier=chantier, ouvriers=ouvriers,
                           metiers=METIERS, total_salaires=total_salaires)

@app.route('/chantier/<int:chantier_id>/ouvrier/ajouter', methods=['POST'])
def ajouter_ouvrier(chantier_id):
    Chantier.query.get_or_404(chantier_id)
    nouvel_ouvrier = Ouvrier(
        nom=request.form['nom'],
        metier=request.form['metier'],
        telephone=request.form.get('telephone', ''),
        salaire_journalier=float(request.form['salaire_journalier']),
        chantier_id=chantier_id
    )
    db.session.add(nouvel_ouvrier)
    db.session.commit()
    return redirect(url_for('ouvriers_chantier', chantier_id=chantier_id))

@app.route('/ouvrier/<int:ouvrier_id>/supprimer', methods=['POST'])
def supprimer_ouvrier(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    chantier_id = ouvrier.chantier_id
    db.session.delete(ouvrier)
    db.session.commit()
    return redirect(url_for('ouvriers_chantier', chantier_id=chantier_id))

@app.route('/ouvrier/<int:ouvrier_id>/presence/ajouter', methods=['POST'])
def ajouter_presence(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    date_presence = datetime.strptime(request.form['date_presence'], '%Y-%m-%d').date()
    # Vérifier si présence déjà enregistrée ce jour
    existante = Presence.query.filter_by(ouvrier_id=ouvrier_id, date_presence=date_presence).first()
    if not existante:
        presence = Presence(
            date_presence=date_presence,
            demi_journee='demi_journee' in request.form,
            note=request.form.get('note', ''),
            ouvrier_id=ouvrier_id
        )
        db.session.add(presence)
        db.session.commit()
    return redirect(url_for('detail_ouvrier', ouvrier_id=ouvrier_id))

@app.route('/ouvrier/<int:ouvrier_id>/presence/<int:presence_id>/supprimer', methods=['POST'])
def supprimer_presence(ouvrier_id, presence_id):
    presence = Presence.query.get_or_404(presence_id)
    db.session.delete(presence)
    db.session.commit()
    return redirect(url_for('detail_ouvrier', ouvrier_id=ouvrier_id))

@app.route('/ouvrier/<int:ouvrier_id>')
def detail_ouvrier(ouvrier_id):
    ouvrier = Ouvrier.query.get_or_404(ouvrier_id)
    presences = Presence.query.filter_by(ouvrier_id=ouvrier_id).order_by(Presence.date_presence.desc()).all()
    return render_template('detail_ouvrier.html', ouvrier=ouvrier, presences=presences)

# =====================
# PHOTOS
# =====================

@app.route('/chantier/<int:chantier_id>/photos')
def photos_chantier(chantier_id):
    chantier = Chantier.query.get_or_404(chantier_id)
    photos = Photo.query.filter_by(chantier_id=chantier_id).order_by(Photo.date_photo.desc()).all()
    phases = Phase.query.filter_by(chantier_id=chantier_id).all()
    return render_template('photos.html', chantier=chantier, photos=photos, phases=phases)

@app.route('/chantier/<int:chantier_id>/photo/ajouter', methods=['POST'])
def ajouter_photo(chantier_id):
    Chantier.query.get_or_404(chantier_id)
    if 'photo' not in request.files:
        return redirect(url_for('photos_chantier', chantier_id=chantier_id))
    file = request.files['photo']
    if file and allowed_file(file.filename):
        nom_fichier = save_image(file)
        nouvelle_photo = Photo(
            nom_fichier=nom_fichier,
            description=request.form.get('description', ''),
            phase=request.form.get('phase', ''),
            date_photo=datetime.strptime(request.form['date_photo'], '%Y-%m-%d').date(),
            chantier_id=chantier_id
        )
        db.session.add(nouvelle_photo)
        db.session.commit()
    return redirect(url_for('photos_chantier', chantier_id=chantier_id))

@app.route('/photo/<int:photo_id>/supprimer', methods=['POST'])
def supprimer_photo(photo_id):
    photo = Photo.query.get_or_404(photo_id)
    chantier_id = photo.chantier_id
    # Supprimer le fichier
    chemin = os.path.join(app.config['UPLOAD_FOLDER'], photo.nom_fichier)
    if os.path.exists(chemin):
        os.remove(chemin)
    db.session.delete(photo)
    db.session.commit()
    return redirect(url_for('photos_chantier', chantier_id=chantier_id))

# =====================
# RAPPORT PDF
# =====================

@app.route('/chantier/<int:chantier_id>/rapport')
def generer_rapport_pdf(chantier_id):
    chantier = Chantier.query.get_or_404(chantier_id)
    phases = Phase.query.filter_by(chantier_id=chantier_id).order_by(Phase.ordre).all()
    depenses = Depense.query.filter_by(chantier_id=chantier_id).order_by(Depense.date_depense.desc()).all()
    ouvriers = Ouvrier.query.filter_by(chantier_id=chantier_id).all()

    os.makedirs('rapports', exist_ok=True)
    nom_fichier = f"rapport_{chantier.nom.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output_path = os.path.join('rapports', nom_fichier)

    generer_rapport(chantier, phases, depenses, ouvriers, output_path)

    return send_file(output_path, as_attachment=True, download_name=nom_fichier)

if __name__ == '__main__':
    app.run(debug=True)
