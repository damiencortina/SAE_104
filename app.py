import datetime

from flask import Flask, request, render_template, redirect, flash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.secret_key = 'une cle(token) : grain de sel(any random string)'

from flask import session, g
import pymysql.cursors


def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(
            host="serveurmysql.iut-bm.univ-fcomte.fr",  # localhost sur les machines perso.
            user="adessaux",
            password="secret",
            database="BDD_adessaux_sae",
            # host="miambiodb",  # Utilisé quand python tourne dans un container docker
            # user="miambio",
            # password="getmemycarrots",
            # database="miambio",
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
    return g.db


@app.teardown_appcontext
def teardown_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


@app.route('/')
def homepage():
    return render_template('layout.html')


# === ANNONCE === #

@app.route('/annonce/show')
def show_annonce():
    maraicher_id = request.args.get('maraicher_id', type=int)
    produit_id = request.args.get('produit_id', type=int)
    point_de_vente_id = request.args.get('point_de_vente_id', type=int)
    conditions = []
    params = []
    cursor = get_db().cursor()
    sql = '''
          SELECT a.*, pdv.nom_point_de_vente, pdv.id_point_de_vente, v.date_vente, p.nom_produit, m.raison_sociale, u.nom_unite
          FROM annonce a
                   JOIN produit p ON p.id_produit = a.produit_id
                   JOIN vente v ON v.id_vente = a.vente_id
                   JOIN point_de_vente pdv ON pdv.id_point_de_vente = v.point_de_vente_id
                   JOIN unite u ON u.id_unite = a.unite_id
                   JOIN maraicher m ON m.id_maraicher = a.maraicher_id
          '''
    if produit_id is not None:
        conditions.append("a.produit_id = %s")
        params.append(produit_id)
    if maraicher_id is not None:
        conditions.append("a.maraicher_id = %s")
        params.append(maraicher_id)
    if point_de_vente_id is not None:
        conditions.append("pdv.id_point_de_vente = %s")
        params.append(point_de_vente_id)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    print(conditions)
    print(params)
    print(sql)
    cursor.execute(sql, params)
    annonces = cursor.fetchall()
    cursor.execute('''
                   SELECT id_maraicher, raison_sociale
                   FROM maraicher
                   ORDER BY raison_sociale;
                   ''')
    maraichers = cursor.fetchall()
    cursor.execute('''
                   SELECT id_produit, nom_produit
                   FROM produit
                   ORDER BY nom_produit;
                   ''')
    produits = cursor.fetchall()
    cursor.execute('''
                   SELECT id_point_de_vente, nom_point_de_vente
                   FROM point_de_vente
                   ORDER BY nom_point_de_vente;
                   ''')
    points_de_vente = cursor.fetchall()
    cursor.close()
    return render_template('annonce/show_annonce.html', annonces=annonces, maraichers=maraichers, produits=produits,
                           points_de_vente=points_de_vente, maraicher_id=maraicher_id, produit_id=produit_id, point_de_vente_id=point_de_vente_id)


@app.route('/annonce/edit', methods=['GET'])
def edit_annonce():
    id_annonce = request.args.get('id')
    cursor = get_db().cursor()
    if id_annonce != None and id_annonce.isnumeric():
        cursor.execute('''
                       SELECT *
                       FROM annonce
                       WHERE id_annonce = %s;
                       ''', id_annonce)
    annonce = cursor.fetchone()
    cursor.execute('''
                   SELECT id_maraicher, raison_sociale
                   FROM maraicher
                   ORDER BY raison_sociale;
                   ''')
    maraichers = cursor.fetchall()
    cursor.execute('''
                   SELECT id_produit, nom_produit
                   FROM produit
                   ORDER BY nom_produit;
                   ''')
    produits = cursor.fetchall()
    cursor.execute('''
                   SELECT id_vente, pdv.nom_point_de_vente, vente.date_vente
                   FROM vente
                            JOIN point_de_vente pdv ON pdv.id_point_de_vente = vente.point_de_vente_id;
                   ''')
    ventes = cursor.fetchall()
    cursor.execute('''
                   SELECT id_unite, nom_unite
                   FROM unite
                   ORDER BY nom_unite;
                   ''')
    unites = cursor.fetchall()
    return render_template('annonce/edit_annonce.html', annonce=annonce, maraichers=maraichers, produits=produits,
                           ventes=ventes, unites=unites)


@app.route('/annonce/edit', methods=['POST'])
def valid_edit_annonce():
    id_annonce = request.form.get('id_annonce', type=int)
    maraicher_id = request.form.get('maraicher_id', type=int)
    produit_id = request.form.get('produit_id', type=int)
    vente_id = request.form.get('vente_id', type=int)
    unite_id = request.form.get('unite_id', type=int)
    prix_produit = request.form.get('prix_produit', type=int)
    quantite_vendue = request.form.get('quantite_vendue', type=int)
    cursor = get_db().cursor()
    cursor.execute(''' SELECT *
                       FROM annonce
                       WHERE maraicher_id = %s
                         AND vente_id = %s
                         AND produit_id = %s
                         AND unite_id = %s; ''', (maraicher_id, vente_id, produit_id, unite_id))
    annonce = cursor.fetchone()
    if (annonce != None and (annonce['id_annonce'] != id_annonce)):
        flash("Une annonce similaire existe déjà", 'error')
    else:
        cursor.execute('''UPDATE annonce
                          SET prix_produit    = %s,
                              quantite_vendue = %s,
                              maraicher_id=%s,
                              produit_id      = %s,
                              vente_id        = %s,
                              unite_id        = %s
                          WHERE id_annonce = %s''',
                       (prix_produit, quantite_vendue, maraicher_id, produit_id, vente_id, unite_id, id_annonce))
        get_db().commit()
        message = 'Modification d\'une annonce (maraicher_id : ' + str(maraicher_id) + ', produit_id : ' + str(
            produit_id) + ', vente_id : ' + str(vente_id) + ', id unite : ' + str(unite_id) + ')'
        flash(message, 'success')
    return redirect('/annonce/show')


@app.route('/annonce/add', methods=['GET'])
def add_annonce():
    cursor = get_db().cursor()
    cursor.execute('''
                   SELECT id_maraicher, raison_sociale
                   FROM maraicher
                   ORDER BY raison_sociale;
                   ''')
    maraichers = cursor.fetchall()
    cursor.execute('''
                   SELECT id_produit, nom_produit
                   FROM produit
                   ORDER BY nom_produit;
                   ''')
    produits = cursor.fetchall()
    cursor.execute('''
                   SELECT id_vente, pdv.nom_point_de_vente, vente.date_vente
                   FROM vente
                            JOIN point_de_vente pdv ON pdv.id_point_de_vente = vente.point_de_vente_id;
                   ''')
    ventes = cursor.fetchall()
    cursor.execute('''
                   SELECT id_unite, nom_unite
                   FROM unite
                   ORDER BY nom_unite;
                   ''')
    unites = cursor.fetchall()
    return render_template('annonce/add_annonce.html', maraichers=maraichers, produits=produits, ventes=ventes,
                           unites=unites)


@app.route('/annonce/add', methods=['POST'])
def valid_add_annonce():
    maraicher_id = request.form.get('maraicher_id', type=int)
    produit_id = request.form.get('produit_id', type=int)
    vente_id = request.form.get('vente_id', type=int)
    unite_id = request.form.get('unite_id', type=int)
    prix_produit = request.form.get('prix_produit', type=int)
    quantite_vendue = request.form.get('quantite_vendue', type=int)
    cursor = get_db().cursor()
    cursor.execute(''' SELECT *
                       FROM annonce
                       WHERE maraicher_id = %s
                         AND vente_id = %s
                         AND produit_id = %s
                         AND unite_id = %s; ''', (maraicher_id, vente_id, produit_id, unite_id))
    annonce = cursor.fetchone()
    if (annonce != None):
        flash("Une annonce similaire existe déjà", 'error')
    else:
        cursor.execute(
            '''INSERT INTO annonce(maraicher_id, produit_id, vente_id, unite_id, prix_produit, quantite_vendue)
               VALUES (%s, %s, %s, %s, %s, %s) ''',
            (maraicher_id, produit_id, vente_id, unite_id, prix_produit, quantite_vendue))
        get_db().commit()
        message = 'Ajout d\'une annonce (maraicher_id : ' + str(maraicher_id) + ', produit_id : ' + str(
            produit_id) + ', vente_id : ' + str(vente_id) + ', unite_id : ' + str(unite_id) + ')'
        flash(message, 'success')
    return redirect('/annonce/show')


@app.route('/annonce/delete', methods=['GET'])
def delete_annonce():
    id_annonce = request.args.get('id')
    if id_annonce != None and id_annonce.isnumeric():
        cursor = get_db().cursor()
        cursor.execute('''
                       DELETE
                       FROM annonce
                       WHERE id_annonce = %s;
                       ''', id_annonce)
        get_db().commit()
        message = 'Annonce supprimée (id : ' + str(id_annonce) + ')'
        flash(message, 'danger')
    return redirect('/annonce/show')


@app.route('/annonce/etat', methods=['GET'])
def annonce_etat():
    maraicher_id = request.args.get('maraicher_id', type=int)
    if(maraicher_id == None):
        maraicher_id = 1
    cursor = get_db().cursor()
    cursor.execute('''
          SELECT m.*, AVG(a.prix_produit) avg_prix, MIN(a.prix_produit) min_prix, MAX(a.prix_produit) max_prix
          FROM maraicher m
          JOIN annonce a ON a.maraicher_id = m.id_maraicher
          WHERE id_maraicher = %s
          GROUP BY a.maraicher_id  
          ;
          ''', maraicher_id)
    maraicher = cursor.fetchone()
    cursor.execute('''
                   SELECT p.id_produit ,p.nom_produit, s.nom_saison, s.id_saison
                   FROM produit p
                    JOIN annonce a ON a.produit_id = p.id_produit
                    JOIN maraicher m ON m.id_maraicher = a.maraicher_id
                    JOIN saison s ON s.id_saison = p.saison_id
                   WHERE m.id_maraicher = %s
                    GROUP BY p.id_produit
                   ORDER BY p.nom_produit;
                   ''', maraicher_id)
    produits = cursor.fetchall()
    cursor.execute('''
                   SELECT a.*,
                          pdv.nom_point_de_vente,
                          pdv.id_point_de_vente,
                          v.date_vente,
                          p.nom_produit,
                          u.nom_unite
                   FROM annonce a
                            JOIN produit p ON p.id_produit = a.produit_id
                            JOIN vente v ON v.id_vente = a.vente_id
                            JOIN point_de_vente pdv ON pdv.id_point_de_vente = v.point_de_vente_id
                            JOIN unite u ON u.id_unite = a.unite_id
                            JOIN maraicher m ON m.id_maraicher = a.maraicher_id
                       WHERE a.maraicher_id = %s;
                   ''', maraicher_id)
    annonces = cursor.fetchall()
    cursor.execute('''
                   SELECT id_maraicher, raison_sociale
                   FROM maraicher
                   ORDER BY raison_sociale;
                   ''')
    maraichers = cursor.fetchall()
    return render_template('/annonce/etat_annonce.html', selected_maraicher=maraicher, annonces=annonces, maraichers=maraichers, produits=produits)


# === PRODUIT === #

@app.route('/produit/show')
def show_produit():
    mycursor = get_db().cursor()
    sql = '''
          SELECT produit.id_produit             AS id,
                 produit.nom_produit            AS nom,
                 produit.type_produit_id        AS type_id,
                 type_produit.nom_type_produit  AS libelle_type,
                 produit.saison_id              AS saison_id,
                 saison.nom_saison              AS nom_saison,
                 produit.prix_produit_conseille AS prix
          FROM produit
                   INNER JOIN type_produit ON type_produit.id_type_produit = produit.type_produit_id
                   INNER JOIN saison ON saison.id_saison = produit.saison_id
          ORDER BY produit.nom_produit; \
          '''
    mycursor.execute(sql)
    produits = mycursor.fetchall()
    return render_template('produit/show_produit.html', produits=produits)


@app.route('/produit/add')
def add_produit():
    mycursor = get_db().cursor()

    mycursor.execute(
        'SELECT id_type_produit AS id, nom_type_produit AS libelle FROM type_produit ORDER BY nom_type_produit;')
    types_produit = mycursor.fetchall()

    mycursor.execute('SELECT id_saison AS id, nom_saison AS libelle FROM saison ORDER BY id_saison;')
    saisons = mycursor.fetchall()

    return render_template('produit/add_produit.html', types_produit=types_produit, saisons=saisons)


@app.route('/produit/add', methods=['POST'])
def valid_add_produit():
    nom = request.form.get('nom')
    type_id = request.form.get('type_id')
    saison_id = request.form.get('saison_id')
    prix = request.form.get('prix')

    mycursor = get_db().cursor()
    sql = '''INSERT INTO produit(id_produit, nom_produit, type_produit_id, saison_id, prix_produit_conseille)
             VALUES (NULL, %s, %s, %s, %s);'''
    tuple_param = (nom, type_id, saison_id, prix)
    mycursor.execute(sql, tuple_param)
    get_db().commit()

    flash(f'Ajout produit : nom={nom}, type_id={type_id}, saison_id={saison_id}, prix={prix}', 'success')
    return redirect('/produit/show')


@app.route('/produit/delete')
def delete_produit():
    id_produit = request.args.get('id')
    mycursor = get_db().cursor()

    mycursor.execute('SELECT COUNT(*) AS nb FROM recolte WHERE produit_id = %s;', (id_produit,))
    nb_recoltes = mycursor.fetchone()['nb']

    mycursor.execute('SELECT COUNT(*) AS nb FROM annonce WHERE produit_id = %s;', (id_produit,))
    nb_annonces = mycursor.fetchone()['nb']

    if nb_recoltes > 0 or nb_annonces > 0:
        flash(
            f'Suppression impossible : ce produit est utilisé dans {nb_recoltes} récolte(s) et {nb_annonces} annonce(s).',
            'danger')
        return redirect('/produit/show')

    sql = '''DELETE
             FROM produit
             WHERE id_produit = %s;'''
    mycursor.execute(sql, (id_produit,))
    get_db().commit()

    flash(f'Suppression produit : id={id_produit}', 'warning')
    return redirect('/produit/show')


@app.route('/produit/edit')
def edit_produit():
    id_produit = request.args.get('id')
    mycursor = get_db().cursor()

    sql = '''SELECT id_produit             AS id,
                    nom_produit            AS nom,
                    type_produit_id        AS type_id,
                    saison_id              AS saison_id,
                    prix_produit_conseille AS prix
             FROM produit
             WHERE id_produit = %s;'''
    mycursor.execute(sql, (id_produit,))
    produit = mycursor.fetchone()

    mycursor.execute(
        'SELECT id_type_produit AS id, nom_type_produit AS libelle FROM type_produit ORDER BY nom_type_produit;')
    types_produit = mycursor.fetchall()

    mycursor.execute('SELECT id_saison AS id, nom_saison AS libelle FROM saison ORDER BY id_saison;')
    saisons = mycursor.fetchall()

    return render_template('produit/edit_produit.html', produit=produit, types_produit=types_produit, saisons=saisons)


@app.route('/produit/edit', methods=['POST'])
def valid_edit_produit():
    id_produit = request.form.get('id')
    nom = request.form.get('nom')
    type_id = request.form.get('type_id')
    saison_id = request.form.get('saison_id')
    prix = request.form.get('prix')

    mycursor = get_db().cursor()
    sql = '''UPDATE produit
             SET nom_produit            = %s,
                 type_produit_id        = %s,
                 saison_id              = %s,
                 prix_produit_conseille = %s
             WHERE id_produit = %s;'''
    tuple_param = (nom, type_id, saison_id, prix, id_produit)
    mycursor.execute(sql, tuple_param)
    get_db().commit()

    flash(f'Modification produit : id={id_produit}, nom={nom}, type_id={type_id}, saison_id={saison_id}, prix={prix}',
          'success')
    return redirect('/produit/show')


@app.route('/produit/etat')
def etat_produit():
    mycursor = get_db().cursor()

    saison_id_choisie = request.args.get('saison_id', '')
    type_id_choisi = request.args.get('type_id', '')

    mycursor.execute(
        'SELECT id_type_produit AS id, nom_type_produit AS libelle FROM type_produit ORDER BY nom_type_produit;')
    types_produit = mycursor.fetchall()

    mycursor.execute('SELECT id_saison AS id, nom_saison AS libelle FROM saison ORDER BY id_saison;')
    saisons = mycursor.fetchall()

    # 1. Nombre de produits par saison selon la sélection
    sql_stats = '''
                SELECT saison.id_saison          AS saison_id,
                       saison.nom_saison         AS nom_saison,
                       COUNT(produit.id_produit) AS nb_produits
                FROM produit
                         INNER JOIN type_produit ON type_produit.id_type_produit = produit.type_produit_id
                         INNER JOIN saison ON saison.id_saison = produit.saison_id
                WHERE (%s = '' OR produit.saison_id = %s)
                  AND (%s = '' OR produit.type_produit_id = %s)
                GROUP BY saison.id_saison, saison.nom_saison
                ORDER BY saison.id_saison; \
                '''
    mycursor.execute(sql_stats, (saison_id_choisie, saison_id_choisie, type_id_choisi, type_id_choisi))
    stats_saisons = mycursor.fetchall()

    # 2. Produits concernés par la sélection
    sql_produits = '''
                   SELECT produit.id_produit             AS id,
                          produit.nom_produit            AS nom,
                          produit.type_produit_id        AS type_id,
                          type_produit.nom_type_produit  AS libelle_type,
                          produit.saison_id              AS saison_id,
                          saison.nom_saison              AS nom_saison,
                          produit.prix_produit_conseille AS prix
                   FROM produit
                            INNER JOIN type_produit ON type_produit.id_type_produit = produit.type_produit_id
                            INNER JOIN saison ON saison.id_saison = produit.saison_id
                   WHERE (%s = '' OR produit.saison_id = %s)
                     AND (%s = '' OR produit.type_produit_id = %s)
                   ORDER BY produit.id_produit; \
                   '''
    mycursor.execute(sql_produits, (saison_id_choisie, saison_id_choisie, type_id_choisi, type_id_choisi))
    produits_concernes = mycursor.fetchall()

    return render_template('produit/etat_produit.html',
                           stats_saisons=stats_saisons,
                           produits_concernes=produits_concernes,
                           types_produit=types_produit,
                           saisons=saisons,
                           saison_id_choisie=saison_id_choisie,
                           type_id_choisi=type_id_choisi)


# === VENTE === #

@app.route('/vente/show')
def show_ventes():
    mycursor = get_db().cursor()
    sql = '''
          SELECT vente.id_vente          AS id
               , vente.date_vente
               , vente.heure_debut
               , vente.heure_fin
               , vente.point_de_vente_id AS ptVente_id
               , point_de_vente.nom_point_de_vente
          FROM vente
                   INNER JOIN point_de_vente ON vente.point_de_vente_id = point_de_vente.id_point_de_vente
          ORDER BY vente.id_vente ASC; \
          '''
    mycursor.execute(sql)
    liste_ventes = mycursor.fetchall()
    return render_template('vente/show_vente.html', ventes=liste_ventes)


@app.route('/vente/add', methods=['GET'])
def add_vente():
    mycursor = get_db().cursor()
    sql = ("""
           SELECT id_point_de_vente AS id, nom_point_de_vente
           FROM point_de_vente
           ORDER BY id;

           """)
    mycursor.execute(sql)
    liste_ptdeVentes = mycursor.fetchall()
    return render_template('vente/add_vente.html', ptdeVente=liste_ptdeVentes)


@app.route('/vente/delete')
def delete_vente():
    id = request.args.get('id')
    mycursor = get_db().cursor()
    sql = ("""DELETE
              FROM vente
              WHERE id_vente = %s;""")
    mycursor.execute(sql, (id,))
    get_db().commit()
    message = 'Suppression de la vente d\'identifiant :' + str(id)
    flash(message, 'warning')
    return redirect('/vente/show')


@app.route('/vente/edit', methods=['GET'])
def edit_vente():
    id = request.args.get('id')
    mycursor = get_db().cursor()
    sql = ("""SELECT vente.id_vente                            AS id
                   , vente.date_vente
                   , TIME_FORMAT(vente.heure_debut, '%%H:%%i') as heure_debut
                   , TIME_FORMAT(vente.heure_fin, '%%H:%%i')   as heure_fin
                   , vente.point_de_vente_id                   as id_pdv
              FROM vente
              WHERE id_vente = %s;
           """)
    mycursor.execute(sql, (id,))
    nom_vente = mycursor.fetchone()
    sql = ("""
           SELECT id_point_de_vente AS id, nom_point_de_vente
           FROM point_de_vente
           ORDER BY id;
           """)
    mycursor.execute(sql)
    listeptdeVente = mycursor.fetchall()
    return render_template('vente/edit_vente.html', vente=nom_vente, ptdeVente=listeptdeVente)


@app.route('/vente/add', methods=['POST'])
def valid_add_vente():
    id_pdv = request.form.get('id_pdv')
    date_vente = request.form.get('date_vente')
    heure_debut = request.form.get('heure_debut')
    heure_fin = request.form.get('heure_fin')
    tuple_insert = (date_vente, heure_debut, heure_fin, id_pdv)
    mycursor = get_db().cursor()

    sql = ("""INSERT INTO vente (date_vente, heure_debut, heure_fin, point_de_vente_id)
              VALUES (%s, %s, %s, %s);""")
    mycursor.execute(sql, tuple_insert)
    get_db().commit()
    message = 'Ajout d\'une vente au point de vente n°' + str(id_pdv) + ' - à la date :' + str(date_vente)
    flash(message, 'success')
    return redirect('/vente/show')


@app.route('/vente/edit', methods=['POST'])
def valid_edit_vente():
    id = request.form.get('id')
    id_pdv = request.form.get('id_pdv')
    date_vente = request.form.get('date_vente')
    heure_debut = request.form.get('heure_debut')
    heure_fin = request.form.get('heure_fin')
    tuple_insert = (date_vente, heure_debut, heure_fin, id_pdv, id)
    mycursor = get_db().cursor()
    sql = ("""UPDATE vente
              SET date_vente        = %s,
                  heure_debut       = %s,
                  heure_fin         = %s,
                  point_de_vente_id = %s
              WHERE id_vente = %s;""")
    mycursor.execute(sql, tuple_insert)
    get_db().commit()
    message = 'Modification d\'une vente au point de vente n°' + str(id_pdv) + ' - à la date :' + str(date_vente)
    flash(message, 'success')
    return redirect('/vente/show')


@app.route('/vente/details', methods=['GET'])
def details_vente():
    id = request.args.get('id')
    mycursor = get_db().cursor()

    # requète vente
    sql = '''
          SELECT vente.id_vente                            AS id
               , vente.date_vente
               , TIME_FORMAT(vente.heure_debut, '%%H:%%i') AS heure_debut
               , TIME_FORMAT(vente.heure_fin, '%%H:%%i')   AS heure_fin
               , point_de_vente.nom_point_de_vente
               , point_de_vente.adresse_point_de_vente
               , ville.nom_ville
          FROM vente
                   INNER JOIN point_de_vente ON vente.point_de_vente_id = point_de_vente.id_point_de_vente
                   INNER JOIN ville ON point_de_vente.ville_id = ville.id_ville
          WHERE vente.id_vente = %s; \
          '''
    mycursor.execute(sql, (id,))
    vente = mycursor.fetchone()

    # requete maraicher
    sql = '''
          SELECT m.id_maraicher,
                 m.prenom,
                 m.nom,
                 m.raison_sociale,
                 m.telephone,
                 m.numero_bio,
                 COUNT(a.produit_id)                 AS nb_produits,
                 ROUND(AVG(a.prix_produit), 2)       AS prix_moyen,
                 COALESCE(SUM(a.quantite_vendue), 0) AS total_vendu
          FROM maraicher m
                   INNER JOIN annonce a ON m.id_maraicher = a.maraicher_id
          WHERE a.vente_id = %s
          GROUP BY m.id_maraicher, m.prenom, m.nom, m.raison_sociale, m.telephone, m.numero_bio
          ORDER BY nb_produits DESC, m.nom ASC; \
          '''
    mycursor.execute(sql, (id,))
    listes_maraichers = mycursor.fetchall()
    # requète produit
    sql = '''
          SELECT p.id_produit,
                 p.nom_produit,
                 tp.nom_type_produit,
                 u.nom_unite,
                 COUNT(DISTINCT a.maraicher_id)      AS nb_maraichers,
                 ROUND(AVG(a.prix_produit), 2)       AS prix_moyen,
                 MIN(a.prix_produit)                 AS prix_min,
                 MAX(a.prix_produit)                 AS prix_max,
                 COALESCE(SUM(a.quantite_vendue), 0) AS quantite_totale
          FROM annonce a
                   INNER JOIN produit p ON a.produit_id = p.id_produit
                   INNER JOIN type_produit tp ON p.type_produit_id = tp.id_type_produit
                   INNER JOIN unite u ON a.unite_id = u.id_unite
          WHERE a.vente_id = %s
          GROUP BY p.id_produit, p.nom_produit, tp.nom_type_produit, u.id_unite, u.nom_unite
          ORDER BY p.nom_produit ASC; \
          '''
    mycursor.execute(sql, (id,))
    liste_produits = mycursor.fetchall()
    # bilan :
    sql = """
          SELECT COALESCE(SUM(a.quantite_vendue), 0)                                        AS nb_produits_vendus,
                 COUNT(DISTINCT a.produit_id)                                               AS nb_varietes_produits,
                 COALESCE(SUM(a.prix_produit * a.quantite_vendue), 0)                       AS chiffre_affaires,
                 pdv.tarifs_location,
                 COALESCE(SUM(a.prix_produit * a.quantite_vendue), 0) - pdv.tarifs_location AS benefice
          -- Variante si chaque maraîcher paie l'emplacement :
          -- COALESCE(SUM(a.prix_produit * a.quantite_vendue), 0) - (pdv.tarifs_location * COUNT(DISTINCT a.maraicher_id)) AS benefice
          FROM vente v
                   INNER JOIN point_de_vente pdv ON v.point_de_vente_id = pdv.id_point_de_vente
                   LEFT JOIN annonce a ON v.id_vente = a.vente_id
          WHERE v.id_vente = %s
          GROUP BY v.id_vente, pdv.tarifs_location; \
          """
    mycursor.execute(sql, (id,))
    bilan = mycursor.fetchone()
    return render_template('vente/details_vente.html', bilan=bilan, vente=vente, maraichers=listes_maraichers,
                           produits=liste_produits)


@app.route('/vente/etat', methods=['GET'])
def etat_vente():
    id_pdv = request.args.get('id_pdv')
    mycursor = get_db().cursor()

    # 1. Liste des points de vente pour le menu déroulant
    sql = """
          SELECT id_point_de_vente AS id, nom_point_de_vente
          FROM point_de_vente
          ORDER BY id;
          """
    mycursor.execute(sql)
    liste_ptdeVentes = mycursor.fetchall()

    # 2. Liste des créneaux pour le point de vente choisi
    sql = """
          SELECT vente.id_vente                            AS id,
                 vente.date_vente,
                 TIME_FORMAT(vente.heure_debut, '%%H:%%i') AS heure_debut,
                 TIME_FORMAT(vente.heure_fin, '%%H:%%i')   AS heure_fin,
                 point_de_vente.nom_point_de_vente
          FROM vente
                   INNER JOIN point_de_vente ON vente.point_de_vente_id = point_de_vente.id_point_de_vente
          WHERE vente.point_de_vente_id = %s
          ORDER BY vente.date_vente ASC;
          """
    mycursor.execute(sql, (id_pdv,))
    liste_ventes = mycursor.fetchall()

    # 3. Nombre de créneaux de vente
    sql = """
          SELECT COUNT(vente.id_vente) AS nb_ventes,
                 point_de_vente.nom_point_de_vente
          FROM point_de_vente
                   LEFT JOIN vente ON vente.point_de_vente_id = point_de_vente.id_point_de_vente
          WHERE point_de_vente.id_point_de_vente = %s
          GROUP BY point_de_vente.id_point_de_vente, point_de_vente.nom_point_de_vente;
          """
    mycursor.execute(sql, (id_pdv,))
    bilan = mycursor.fetchone()

    return render_template(
        'vente/etat_vente.html', ptdeVente=liste_ptdeVentes, ventes=liste_ventes, bilan=bilan, id_pdv=id_pdv)


# === POINT DE VENTE === #

@app.route('/point_de_vente/show')
def show_point_de_vente():
    cursor = get_db().cursor()
    cursor.execute('''
                   SELECT point_de_vente.*,
                          ville.nom_ville
                   FROM point_de_vente
                            JOIN ville ON ville.id_ville = point_de_vente.ville_id;
                   ''')
    points_de_vente = cursor.fetchall()
    cursor.close()
    return render_template('point_de_vente/show_point_de_vente.html', points_de_vente=points_de_vente)


@app.route('/point_de_vente/add', methods=['GET'])
def add_point_de_vente():
    cursor = get_db().cursor()
    cursor.execute("""
                   SELECT id_ville, nom_ville
                   FROM ville
                   ORDER BY nom_ville;
                   """)
    villes = cursor.fetchall()
    cursor.close()
    return render_template('point_de_vente/add_point_de_vente.html', villes=villes)


@app.route('/point_de_vente/valide_add', methods=['POST'])
def valide_add_point_de_vente():
    nom = request.form.get('nom_point_de_vente')
    adresse = request.form.get('adresse_point_de_vente')
    code_postal = request.form.get('code_postal_point_de_vente')
    ville_id = request.form.get('ville_id')
    tarifs_location = request.form.get('tarifs_location')

    cursor = get_db().cursor()
    cursor.execute("""
                   INSERT INTO point_de_vente (nom_point_de_vente, adresse_point_de_vente, code_postal_point_de_vente,
                                               ville_id, tarifs_location)
                   VALUES (%s, %s, %s, %s, %s);
                   """, (nom, adresse, code_postal, ville_id, tarifs_location))
    get_db().commit()
    cursor.close()
    return redirect('/point_de_vente/show_point_de_vente')


@app.route('/point_de_vente/edit', methods=['GET'])
def edit_point_de_vente():
    id_point = request.args.get('id')
    cursor = get_db().cursor()

    point_de_vente = None
    if id_point is not None and id_point.isnumeric():
        indice = int(id_point)
        cursor.execute("""
                       SELECT id_point_de_vente,
                              nom_point_de_vente,
                              adresse_point_de_vente,
                              code_postal_point_de_vente,
                              ville_id,
                              tarifs_location
                       FROM point_de_vente
                       WHERE id_point_de_vente = %s;
                       """, (indice,))
        point_de_vente = cursor.fetchone()

    cursor.execute("SELECT id_ville, nom_ville FROM ville ORDER BY nom_ville;")
    villes = cursor.fetchall()
    cursor.close()

    return render_template('point_de_vente/edit_point_de_vente.html',
                           point_de_vente=point_de_vente,
                           villes=villes)


@app.route('/point_de_vente/valide_edit', methods=['POST'])
def valide_edit_point_de_vente():
    id_point = request.args.get('id')
    nom = request.form.get('nom_point_de_vente')
    adresse = request.form.get('adresse_point_de_vente')
    code_postal = request.form.get('code_postal_point_de_vente')
    ville_id = request.form.get('ville_id')
    tarifs_location = request.form.get('tarifs_location')

    cursor = get_db().cursor()
    cursor.execute("""
                   UPDATE point_de_vente
                   SET nom_point_de_vente         = %s,
                       adresse_point_de_vente     = %s,
                       code_postal_point_de_vente = %s,
                       ville_id                   = %s,
                       tarifs_location            = %s
                   WHERE id_point_de_vente = %s;
                   """, (nom, adresse, code_postal, ville_id, tarifs_location, id_point))
    get_db().commit()
    cursor.close()
    return redirect('/point_de_vente/show_point_de_vente')


@app.route('/point_de_vente/delete')
def delete_point_de_vente():
    id_point = request.args.get('id')
    if id_point is not None and id_point.isnumeric():
        cursor = get_db().cursor()

        # Nettoyage des tables dépendantes pour éviter l'IntegrityError
        cursor.execute("""
                       DELETE
                       FROM annonce
                       WHERE vente_id IN (SELECT id_vente FROM vente WHERE point_de_vente_id = %s);
                       """, (int(id_point),))

        cursor.execute("""
                       DELETE
                       FROM vente
                       WHERE point_de_vente_id = %s;
                       """, (int(id_point),))

        cursor.execute("""
                       DELETE
                       FROM point_de_vente
                       WHERE id_point_de_vente = %s;
                       """, (int(id_point),))

        get_db().commit()
        cursor.close()
    return redirect('/point_de_vente/show_point_de_vente')


@app.route('/point_de_vente/etat')
def etat_point_de_vente():
    cursor = get_db().cursor()
    cursor.execute('''
                   SELECT point_de_vente.id_point_de_vente,
                          point_de_vente.nom_point_de_vente,
                          COUNT(vente.id_vente) AS nombre_de_ventes
                   FROM point_de_vente
                            LEFT JOIN vente ON point_de_vente.id_point_de_vente = vente.point_de_vente_id
                   GROUP BY point_de_vente.id_point_de_vente, point_de_vente.nom_point_de_vente;
                   ''')
    resultats = cursor.fetchall()
    cursor.close()
    return render_template('point_de_vente/etat_point_de_vente.html', resultats=resultats)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
