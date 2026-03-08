import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import plotly.express as px

# --- CONFIGURATION DE LA PAGE ---
# Doit être la première commande Streamlit
st.set_page_config(page_title="Hôpital Intégré Pro", page_icon="🏥", layout="wide")

# --- CONNEXION BASE DE DONNÉES ---
@st.cache_resource
def init_db():
    conn = sqlite3.connect('hopital.db', check_same_thread=False)
    c = conn.cursor()
    # Création des tables si elles n'existent pas
    c.execute('CREATE TABLE IF NOT EXISTS patients (id INTEGER PRIMARY KEY, nom TEXT, allergie TEXT, antecedents TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS rdv (id INTEGER PRIMARY KEY, patient_id INTEGER, medecin TEXT, date TEXT, statut TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS stocks (id INTEGER PRIMARY KEY, medicament TEXT, quantite INTEGER)')
    conn.commit()
    return conn, c

conn, c = init_db()

# --- BARRE LATÉRALE (NAVIGATION) ---
st.sidebar.title("🏥 Système Hospitalier")
menu = st.sidebar.radio("Navigation", ["Tableau de Bord", "Gestion Patients", "Rendez-vous", "Pharmacie & Stocks"])

# --- MODULE 1 : TABLEAU DE BORD ---
if menu == "Tableau de Bord":
    st.header("📊 Tableau de Bord de l'Établissement")
    col1, col2, col3 = st.columns(3)
    
    # Statistiques fictives pour le visuel
    with col1:
        st.metric("Patients Totaux", "1,240", "+5%")
    with col2:
        st.metric("Consultations/Jour", "42", "-2%")
    with col3:
        st.metric("Alertes Stocks", "3", "-50%", delta_color="inverse")

    # Graphique
    df_stats = pd.DataFrame({'Mois': ['Jan', 'Fév', 'Mar'], 'Revenus': [12000, 15000, 14000]})
    fig = px.line(df_stats, x='Mois', y='Revenus', title="Flux Financier Mensuel", markers=True)
    st.plotly_chart(fig, use_container_width=True)

# --- MODULE 2 : GESTION PATIENTS ---
elif menu == "Gestion Patients":
    st.header("👥 Enregistrement des Patients")
    with st.form("form_patient"):
        nom = st.text_input("Nom Complet du Patient")
        allergie = st.text_area("Allergies connues")
        antecedents = st.text_area("Antécédents médicaux")
        submit = st.form_submit_button("Enregistrer le Patient")
        
        if submit:
            if nom.strip(): # Vérifier que le nom n'est pas vide
                c.execute('INSERT INTO patients (nom, allergie, antecedents) VALUES (?,?,?)', (nom, allergie, antecedents))
                conn.commit()
                st.success(f"Patient {nom} ajouté avec succès !")
            else:
                st.error("Le nom du patient est obligatoire.")

    st.subheader("Liste des Patients")
    df_p = pd.read_sql_query("SELECT * FROM patients", conn)
    st.dataframe(df_p, use_container_width=True, hide_index=True)

# --- MODULE 3 : RENDEZ-VOUS ---
elif menu == "Rendez-vous":
    st.header("📅 Gestion des Rendez-vous")
    
    # Récupérer la liste des noms de patients pour le sélecteur
    patients_list = pd.read_sql_query("SELECT id, nom FROM patients", conn)
    
    with st.expander("➕ Planifier un nouveau rendez-vous", expanded=True):
        if not patients_list.empty:
            # Créer un dictionnaire pour lier le nom sélectionné à son ID
            patient_dict = dict(zip(patients_list['nom'], patients_list['id']))
            
            p_choice = st.selectbox("Sélectionner Patient", patients_list['nom'])
            medecin = st.selectbox("Médecin", ["Dr. Martin (Généraliste)", "Dr. Traoré (Cardio)", "Dr. Durand (Pédiatrie)"])
            date_rdv = st.date_input("Date")
            
            if st.button("Confirmer RDV"):
                patient_id = patient_dict[p_choice] # Récupération du bon ID
                c.execute('INSERT INTO rdv (patient_id, medecin, date, statut) VALUES (?,?,?,?)', 
                          (int(patient_id), medecin, str(date_rdv), "Confirmé"))
                conn.commit()
                st.success(f"Rendez-vous enregistré pour {p_choice} avec le {medecin}.")
        else:
            st.warning("Veuillez d'abord enregistrer un patient dans l'onglet 'Gestion Patients'.")

    st.subheader("Planning complet")
    # Jointure SQL pour afficher le nom du patient au lieu de son ID
    query_rdv = """
        SELECT rdv.id, patients.nom AS patient, rdv.medecin, rdv.date, rdv.statut 
        FROM rdv 
        JOIN patients ON rdv.patient_id = patients.id
        ORDER BY rdv.date DESC
    """
    df_r = pd.read_sql_query(query_rdv, conn)
    st.dataframe(df_r, use_container_width=True, hide_index=True)

# --- MODULE 4 : PHARMACIE ---
elif menu == "Pharmacie & Stocks":
    st.header("💊 Inventaire Pharmacie")
    
    # Ajout de stock
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Entrée de stock")
        with st.form("form_stock"):
            med_name = st.text_input("Nom du Médicament")
            qty = st.number_input("Quantité", min_value=1, value=10)
            submit_stock = st.form_submit_button("Ajouter au stock")
            
            if submit_stock:
                if med_name.strip():
                    # Vérifier si le médicament existe déjà pour mettre à jour ou insérer
                    c.execute('SELECT id, quantite FROM stocks WHERE medicament = ?', (med_name,))
                    result = c.fetchone()
                    
                    if result:
                        new_qty = result[1] + qty
                        c.execute('UPDATE stocks SET quantite = ? WHERE id = ?', (new_qty, result[0]))
                    else:
                        c.execute('INSERT INTO stocks (medicament, quantite) VALUES (?,?)', (med_name, qty))
                    
                    conn.commit()
                    st.success(f"Stock mis à jour : {qty} x {med_name} ajouté(s).")
                else:
                    st.error("Le nom du médicament est requis.")

    with col_b:
        st.subheader("Alertes Ruptures")
        df_s = pd.read_sql_query("SELECT medicament, quantite FROM stocks WHERE quantite < 10", conn)
        if not df_s.empty:
            st.error("Attention : Ces médicaments sont en rupture imminente !")
            st.dataframe(df_s, use_container_width=True, hide_index=True)
        else:
            st.success("Tous les stocks sont à des niveaux suffisants (>= 10).")

    st.divider()
    st.subheader("Inventaire Complet")
    df_all_stocks = pd.read_sql_query("SELECT id, medicament, quantite FROM stocks", conn)
    st.dataframe(df_all_stocks, use_container_width=True, hide_index=True)