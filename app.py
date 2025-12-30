from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_conn
import re

app = Flask(__name__)
app.secret_key = "cle_secrete"

# ==================== MOT DE PASSE ====================
def verifier_mot_de_passe(mdp):
    return (
        mdp is not None and
        len(mdp) >= 8 and
        bool(re.search(r"[A-Z]", mdp)) and
        bool(re.search(r"[a-z]", mdp)) and
        bool(re.search(r"[0-9]", mdp)) and
        bool(re.search(r"[!@#$%^&*(),.?\":{}|<>]", mdp))
    )

# ==================== INSCRIPTION ====================
@app.route('/register', methods=['GET','POST'])
def register():
    # Seul admin peut choisir le rôle
    roles = None
    if 'user_id' in session and session.get('role') == 'admin':
        roles = ['admin', 'caissier', 'agent']

    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        mot_de_passe = request.form['mot_de_passe']
        role = request.form.get('role', 'caissier')  # par défaut caissier

        if not verifier_mot_de_passe(mot_de_passe):
            flash("Mot de passe faible (min 8 caractères, majuscule, minuscule, chiffre, symbole)")
            return redirect('/register')

        mot_de_passe_hache = generate_password_hash(mot_de_passe)

        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO utilisateurs (nom, email, mot_de_passe, role) VALUES (%s, %s, %s, %s)",
                (nom, email, mot_de_passe_hache, role)
            )
            conn.commit()
            flash("Compte créé avec succès")
            return redirect('/login')
        except Exception as e:
            flash("Erreur ou email déjà utilisé")
            return redirect('/register')
        finally:
            cur.close()
            conn.close()

    return render_template('register.html', roles=roles)

# ==================== LOGIN ====================
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        mot_de_passe = request.form['mot_de_passe']

        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, nom, mot_de_passe, role FROM utilisateurs WHERE email=%s",
            (email,)
        )
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and check_password_hash(user[2], mot_de_passe):
            session['user_id'] = user[0]
            session['nom'] = user[1]
            session['role'] = user[3]
            return redirect('/')
        else:
            flash("Email ou mot de passe incorrect")
            return redirect('/login')

    return render_template('login.html')

# ==================== LOGOUT ====================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ==================== PAGE D'ACCUEIL ====================
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('home.html', nom=session.get('nom'), role=session.get('role'))

# ==================== PRODUITS ====================
@app.route('/produits', methods=['GET', 'POST'])
def produits():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_conn()
    cur = conn.cursor()

    if request.method == 'POST' and session.get('role') == 'admin':
        nom = request.form['nom']
        prix = float(request.form['prix'])
        stock = int(request.form['stock'])
        cur.execute("INSERT INTO produits (nom, prix, stock) VALUES (%s, %s, %s)", (nom, prix, stock))
        conn.commit()
        flash("Produit ajouté avec succès !")

    cur.execute("SELECT id, nom, prix, stock FROM produits ORDER BY id")
    produits_list = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('produits.html', produits=produits_list, role=session.get('role'))

# ==================== CLIENTS ====================
@app.route('/clients', methods=['GET','POST'])
def clients():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_conn()
    cur = conn.cursor()

    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        ville = request.form['ville']
        try:
            cur.execute("INSERT INTO clients (nom, email, ville) VALUES (%s, %s, %s)", (nom, email, ville))
            conn.commit()
            flash("Client ajouté avec succès !")
            return redirect('/clients')
        except Exception as e:
            flash("Erreur ou email déjà utilisé")
            return redirect('/clients')

    cur.execute("SELECT id, nom, email, ville, date_inscription FROM clients ORDER BY nom")
    clients_list = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('clients.html', clients=clients_list)

# ==================== COMMANDES ====================
@app.route('/commandes', methods=['GET','POST'])
def commandes():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_conn()
    cur = conn.cursor()

    if request.method == 'POST':
        client_id = int(request.form['client_id'])
        produit_id = int(request.form['produit_id'])
        quantite = int(request.form['quantite'])

        cur.execute("SELECT stock FROM produits WHERE id=%s", (produit_id,))
        stock = cur.fetchone()[0]
        if quantite > stock:
            flash("Quantité demandée supérieure au stock disponible !")
            return redirect('/commandes')

        cur.execute("INSERT INTO commandes (client_id, produit_id, quantite) VALUES (%s, %s, %s)", (client_id, produit_id, quantite))
        cur.execute("UPDATE produits SET stock = stock - %s WHERE id=%s", (quantite, produit_id))
        conn.commit()
        flash("Commande ajoutée avec succès !")
        return redirect('/commandes')

    cur.execute("""
        SELECT c.id, cl.nom AS client, p.nom AS produit, c.quantite, c.date_commande
        FROM commandes c
        JOIN clients cl ON c.client_id = cl.id
        JOIN produits p ON c.produit_id = p.id
        ORDER BY c.date_commande DESC
    """)
    commandes_list = cur.fetchall()
    cur.execute("SELECT id, nom FROM clients ORDER BY nom")
    clients_list = cur.fetchall()
    cur.execute("SELECT id, nom, stock FROM produits WHERE stock > 0 ORDER BY nom")
    produits_list = cur.fetchall()

    cur.close()
    conn.close()
    return render_template('commandes.html', commandes=commandes_list, clients=clients_list, produits=produits_list)

# ==================== RUN ====================
if __name__ == "__main__":
    app.run(debug=True)
