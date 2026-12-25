from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mail import Mail, Message
from db import get_db_connection
from datetime import datetime
import os
import mysql.connector
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = '2929'  # Clé secrète pour sécuriser les sessions

# Configuration de Flask-Mail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'elisiastrosse4@gmail.com'
app.config['MAIL_PASSWORD'] = 'Ehestim@23'
app.config['MAIL_DEFAULT_SENDER'] = 'elisiastrosse4@gmail.com'
mail = Mail(app)

# Configuration du dossier de téléchargement d'image
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Création du dossier pour les images téléchargées s'il n'existe pas
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def accueil():
    if 'id_utilisateur' not in session:
        return redirect(url_for('page_bienvenue1'))
    return render_template('Accueil.html')

@app.route('/page_bienvenue1')
def page_bienvenue1():
    return render_template('PageBienvenue1.html')

@app.route('/page_bienvenue2')
def page_bienvenue2():
    return render_template('PageBienvenue2.html')

@app.route('/inscription', methods=['GET', 'POST'])
def inscription():
    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        mot_passe = request.form['mot_de_passe']
        date_inscription = datetime.now().date()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM utilisateur WHERE email = %s', (email,))
        utilisateur_exist = cursor.fetchone()

        if utilisateur_exist:
            flash('Cet email est déjà utilisé. Veuillez en choisir un autre.', 'danger')
            return redirect(url_for('inscription'))

        cursor.execute('''INSERT INTO utilisateur (nom, email, mot_passe, date_inscription)
                          VALUES (%s, %s, %s, %s)''', (nom, email, mot_passe, date_inscription))
        conn.commit()
        cursor.close()
        conn.close()

        flash('Inscription réussie ! Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('connexion'))

    return render_template('Inscription.html')

@app.route('/connexion', methods=['GET', 'POST'])
def connexion():
    if request.method == 'POST':
        email = request.form['email']
        mot_passe = request.form['mot_de_passe']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM utilisateur WHERE email=%s AND mot_passe=%s', (email, mot_passe))
        utilisateur = cursor.fetchone()
        cursor.close()
        conn.close()

        if utilisateur:
            session['id_utilisateur'] = utilisateur['id_utilisateur']
            session['nom'] = utilisateur['nom']
            flash('Connexion réussie ! Bienvenue sur Gardenia.', 'success')
            return redirect(url_for('accueil'))
        else:
            flash('Identifiants incorrects. Veuillez réessayer.', 'danger')
            return redirect(url_for('connexion'))

    return render_template('Connection.html')

@app.route('/plantes', endpoint='plantes')
def afficher_plantes():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="gardenia"
    )
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM plante")
    plantes = cursor.fetchall()
    conn.close()
    return render_template("Plantes.html", plantes=plantes)

@app.route('/utilisateurs')
def utilisateurs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM utilisateur')
    utilisateurs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('utilisateurs.html', utilisateurs=utilisateurs)

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        email = request.form['email']
        nouveau_mdp = request.form['mot_de_passe']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE utilisateur SET mot_passe=%s WHERE email=%s', (nouveau_mdp, email))
        conn.commit()
        cursor.close()
        conn.close()

        flash('Votre mot de passe a été réinitialisé. Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('connexion'))

    return render_template('reset_password.html')

@app.route('/reset_request', methods=['GET', 'POST'])
def reset_request():
    if request.method == 'POST':
        email = request.form['email']
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM utilisateur WHERE email = %s', (email,))
        utilisateur = cursor.fetchone()
        cursor.close()
        conn.close()

        if utilisateur:
            envoyer_email_reset(utilisateur)
            flash("Un email de réinitialisation a été envoyé si l'adresse est correcte.", "success")
        else:
            flash("Adresse email non trouvée.", "danger")
        return redirect(url_for('connexion'))

    return render_template('reset_request.html')

@app.route('/deconnexion')
def deconnexion():
    session.clear()
    flash('Vous avez été déconnecté avec succès.', 'success')
    return redirect(url_for('connexion'))

@app.route('/mon_jardin')
def mon_jardin():
    return render_template('MonJardin.html')

@app.route('/forum', methods=['GET', 'POST'])
def forum():
    if 'id_utilisateur' not in session:
        flash("Vous devez être connecté pour accéder au forum.", "warning")
        return redirect(url_for('connexion'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT m.message, m.date, u.nom FROM messages m JOIN utilisateur u ON m.id_utilisateur = u.id_utilisateur ORDER BY m.date DESC')
    messages = cursor.fetchall()

    if request.method == 'POST':
        message = request.form['message']
        id_utilisateur = session['id_utilisateur']
        date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('INSERT INTO messages (id_utilisateur, message, date) VALUES (%s, %s, %s)', (id_utilisateur, message, date))
        conn.commit()
        flash('Message publié avec succès !', 'success')
        return redirect(url_for('forum'))

    cursor.close()
    conn.close()
    return render_template('Forum.html', messages=messages)

@app.route('/notification')
def notification():
    return render_template('Notification.html')

@app.route('/mon_profil')
def mon_profil():
    if 'id_utilisateur' not in session:
        flash("Vous devez être connecté pour accéder à cette page.", "warning")
        return redirect(url_for('connexion'))
    return render_template('MonProfil.html')

@app.route('/modifier_profil', methods=['POST'])
def modifier_profil():
    nouveau_nom = request.form.get('nouveau_nom')

    if 'photo_profil' in request.files:
        file = request.files['photo_profil']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            session['photo_profil'] = filename

    if nouveau_nom:
        session['nom'] = nouveau_nom
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE utilisateur SET nom = %s WHERE id_utilisateur = %s', (nouveau_nom, session['id_utilisateur']))
        conn.commit()
        cursor.close()
        conn.close()

    flash('Profil mis à jour avec succès!', 'success')
    return redirect(url_for('mon_profil'))

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/a_propos')
def a_propos():
    return render_template('a_propos.html')

def envoyer_email_reset(utilisateur):
    token = "exemple-token"
    lien = url_for("reset_password", _external=True) + "?token=" + token

    msg = Message("Réinitialisation de votre mot de passe", recipients=[utilisateur['email']])
    msg.body = f'''Pour réinitialiser votre mot de passe, cliquez sur le lien suivant :
{lien}

Si vous n'avez pas demandé ce changement, ignorez cet email.
'''
    mail.send(msg)

if __name__ == '__main__':
    app.run(debug=True)
