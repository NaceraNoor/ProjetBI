import streamlit as st
import pandas as pd
import plotly.express as px
import pyodbc
from datetime import datetime
import numpy as np

st.set_page_config(
    page_title="BI Dashboard & OLAP",
    layout="wide"
)

@st.cache_resource
def get_db_connection():
    try:
        conn = pyodbc.connect(
            'DRIVER={SQL Server};'
            'SERVER=DESKTOP-63R80SJ\\SQLEXHAMZA;'
            'DATABASE=DWH_Northwind;'
            'Trusted_Connection=yes;'
        )
        return conn
    except Exception as e:
        st.error(f"Connection failed: {e}")
        return None

def run_dashboard_tab():
    """Dashboard opérationnel"""
    
    # Get connection
    conn = get_db_connection()
    if not conn:
        st.warning("No database connection.")
        return
    
    # SQL Queries
    def get_orders_data():
        query = """
        SELECT 
            fo.OrderID,
            CASE WHEN fo.IsShipped = 1 THEN 'Shipped' ELSE 'Not Shipped' END as Status,
            de.FirstName + ' ' + de.LastName as Employee,
            dc.CompanyName as Customer,
            dd.DateText as OrderDate,
            dd.Month,
            dd.Year
        FROM FactOrders fo
        JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
        JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
        JOIN DimDate dd ON fo.DateKey = dd.DateKey
        ORDER BY dd.DateText DESC
        """
        return query

    def get_summary_stats():
        query = """
        SELECT 
            COUNT(*) as total_orders,
            SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count,
            SUM(CASE WHEN fo.IsShipped = 0 THEN 1 ELSE 0 END) as not_shipped_count,
            COUNT(DISTINCT fo.CustomerKey) as unique_customers,
            COUNT(DISTINCT fo.EmployeeKey) as active_employees
        FROM FactOrders fo
        """
        return query

    def get_employee_stats():
        query = """
        SELECT 
            de.FirstName + ' ' + de.LastName as employee,
            de.JobTitle,
            COUNT(fo.OrderID) as total_orders,
            SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count
        FROM FactOrders fo
        JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
        GROUP BY de.FirstName + ' ' + de.LastName, de.JobTitle
        ORDER BY total_orders DESC
        """
        return query

    def get_customer_stats():
        query = """
        SELECT 
            dc.CompanyName as customer,
            COUNT(fo.OrderID) as order_count,
            SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count
        FROM FactOrders fo
        JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
        GROUP BY dc.CompanyName
        ORDER BY order_count DESC
        """
        return query

    def get_country_stats():
        query = """
        SELECT 
            dc.Country as country,
            COUNT(fo.OrderID) as order_count,
            SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count
        FROM FactOrders fo
        JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
        WHERE dc.Country IS NOT NULL
        GROUP BY dc.Country
        ORDER BY order_count DESC
        """
        return query
    
    # Interface
    st.subheader("📊 Dashboard Opérationnel")
    
    if st.button("🔄 Actualiser"):
        st.cache_data.clear()
        st.rerun()
    
    # Get data
    with st.spinner("Chargement..."):
        df = pd.read_sql(get_orders_data(), conn)
        summary_df = pd.read_sql(get_summary_stats(), conn)
    
    # KPI Cards
    def safe_int(value, default=0):
        if pd.isna(value) or value is None:
            return default
        try:
            return int(value)
        except:
            return default
    
    if not summary_df.empty:
        total = safe_int(summary_df['total_orders'].iloc[0])
        shipped = safe_int(summary_df['shipped_count'].iloc[0])
        not_shipped = safe_int(summary_df['not_shipped_count'].iloc[0])
        customers = safe_int(summary_df['unique_customers'].iloc[0])
        employees = safe_int(summary_df['active_employees'].iloc[0])
    else:
        total = shipped = not_shipped = customers = employees = 0
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Commandes", f"{total:,}")
    with col2:
        st.metric("Expédiées", f"{shipped:,}")
    with col3:
        st.metric("Non Expédiées", f"{not_shipped:,}")
    with col4:
        st.metric("Clients Uniques", f"{customers:,}")
    with col5:
        st.metric("Employés Actifs", f"{employees:,}")
    
    # Visualisations
    tab1, tab2, tab3 = st.tabs(["Vue d'ensemble", "Employés", "Clients"])
    
    with tab1:
        if not df.empty:
            col1, col2 = st.columns(2)
            
            with col1:
                status_counts = df['Status'].value_counts()
                fig1 = px.pie(
                    values=status_counts.values,
                    names=status_counts.index,
                    title="Statut des Commandes"
                )
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                monthly_orders = df.groupby(['Year', 'Month']).size().reset_index(name='count')
                monthly_orders['Date'] = monthly_orders['Month'].astype(str) + '/' + monthly_orders['Year'].astype(str)
                
                fig2 = px.line(
                    monthly_orders,
                    x='Date',
                    y='count',
                    title="Tendance Mensuelle"
                )
                st.plotly_chart(fig2, use_container_width=True)
            
            country_df = pd.read_sql(get_country_stats(), conn)
            if not country_df.empty:
                fig3 = px.bar(
                    country_df.head(10),
                    x='country',
                    y='order_count',
                    title="Top 10 Pays"
                )
                st.plotly_chart(fig3, use_container_width=True)
    
    with tab2:
        employee_df = pd.read_sql(get_employee_stats(), conn)
        if not employee_df.empty:
            fig = px.bar(
                employee_df.head(10),
                x='employee',
                y='total_orders',
                title="Top 10 Employés"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.dataframe(
                employee_df.head(15),
                use_container_width=True,
                hide_index=True
            )
    
    with tab3:
        customer_df = pd.read_sql(get_customer_stats(), conn)
        if not customer_df.empty:
            fig = px.bar(
                customer_df.head(10),
                x='customer',
                y='order_count',
                title="Top 10 Clients"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.dataframe(
                customer_df.head(20),
                use_container_width=True,
                hide_index=True
            )
    
    # Tableau détaillé
    if not df.empty:
        st.subheader("Détail des Commandes")
        st.dataframe(
            df.head(100),
            use_container_width=True,
            hide_index=True
        )

# ========== PARTIE 2: GÉNÉRATION CUBES OLAP ==========
def run_olap_tab():
    """Génération de cubes OLAP"""
    
    conn = get_db_connection()
    if not conn:
        st.error("Connexion impossible")
        return
    
    st.subheader("Générateur de Cubes OLAP")
    
    # Configuration
    col1, col2 = st.columns(2)
    
    with col1:
        cube_name = st.text_input("Nom du Cube", value="Sales_Cube")
        cube_type = st.selectbox("Type", ["Ventes", "Clients", "Logistique"])
    
    with col2:
        start_year = st.number_input("Année début", min_value=1990, max_value=2030, value=2023)
        end_year = st.number_input("Année fin", min_value=1990, max_value=2030, value=2024)
    
    # Dimensions
    dimensions = st.multiselect(
        "Dimensions:",
        ["Temps", "Géographie", "Clients", "Employés"],
        default=["Temps", "Géographie"]
    )
    
    # Mesures réalistes (basées sur votre DWH)
    measures = st.multiselect(
        "Mesures:",
        ["Nombre de Commandes", "Commandes Expédiées", "Taux d'Expédition", "Clients Uniques"],
        default=["Nombre de Commandes", "Taux d'Expédition"]
    )
    
    # Génération
    if st.button("⚡ Générer Cube OLAP"):
        with st.spinner("Génération en cours..."):
            try:
                cursor = conn.cursor()
                
                # Créer schéma si nécessaire
                cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'OLAP_CUBES')
                BEGIN
                    EXEC('CREATE SCHEMA [OLAP_CUBES]')
                END
                """)
                
                # Construire la vue OLAP
                select_parts = []
                group_parts = []
                
                if "Temps" in dimensions:
                    select_parts.append("dd.Year, dd.Month")
                    group_parts.append("dd.Year, dd.Month")
                
                if "Géographie" in dimensions:
                    select_parts.append("dc.Country, dc.City")
                    group_parts.append("dc.Country, dc.City")
                
                if "Clients" in dimensions:
                    select_parts.append("dc.CompanyName as Client")
                    group_parts.append("dc.CompanyName")
                
                if "Employés" in dimensions:
                    select_parts.append("de.FirstName + ' ' + de.LastName as Employe")
                    group_parts.append("de.FirstName + ' ' + de.LastName")
                
                # Mesures réelles basées sur votre DWH
                measure_selects = []
                if "Nombre de Commandes" in measures:
                    measure_selects.append("COUNT(DISTINCT fo.OrderID) as NbCommandes")
                
                if "Commandes Expédiées" in measures:
                    measure_selects.append("SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as CommandesExpédiées")
                
                if "Taux d'Expédition" in measures:
                    measure_selects.append("""
                    CASE 
                        WHEN COUNT(*) > 0 
                        THEN (SUM(CASE WHEN fo.IsShipped = 1 THEN 1.0 ELSE 0 END) * 100 / COUNT(*))
                        ELSE 0 
                    END as TauxExpédition
                    """)
                
                if "Clients Uniques" in measures:
                    measure_selects.append("COUNT(DISTINCT fo.CustomerKey) as ClientsUniques")
                
                if select_parts and measure_selects:
                    # Créer la vue
                    view_query = f"""
                    CREATE OR ALTER VIEW OLAP_CUBES.vCube_{cube_name} AS
                    SELECT 
                        {', '.join(select_parts)},
                        {', '.join(measure_selects)}
                    FROM FactOrders fo
                    JOIN DimDate dd ON fo.DateKey = dd.DateKey
                    JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
                    JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
                    WHERE dd.Year BETWEEN {start_year} AND {end_year}
                    GROUP BY {', '.join(group_parts)}
                    """
                    
                    cursor.execute(view_query)
                    
                    # Créer table matérialisée
                    cursor.execute(f"""
                    IF OBJECT_ID('OLAP_CUBES.Fact{cube_name}', 'U') IS NOT NULL
                        DROP TABLE OLAP_CUBES.Fact{cube_name}
                    """)
                    
                    cursor.execute(f"""
                    SELECT * INTO OLAP_CUBES.Fact{cube_name}
                    FROM OLAP_CUBES.vCube_{cube_name}
                    """)
                    
                    conn.commit()
                    
                    st.success(f"Cube '{cube_name}' généré avec succès")
                    
                    # Aperçu
                    sample = pd.read_sql(f"SELECT TOP 5 * FROM OLAP_CUBES.vCube_{cube_name}", conn)
                    st.dataframe(sample, use_container_width=True)
                    
                else:
                    st.error("Sélectionnez au moins une dimension et une mesure")
                    
            except Exception as e:
                st.error(f"Erreur: {str(e)}")

# ========== PARTIE 3: ANALYSE OLAP ==========
def run_olap_analysis_tab():
    """Analyse des cubes OLAP"""
    
    conn = get_db_connection()
    if not conn:
        st.error("Connexion impossible")
        return
    
    st.subheader("Analyse OLAP")
    
    # Liste des cubes
    cursor = conn.cursor()
    cursor.execute("""
    SELECT name 
    FROM sys.views 
    WHERE schema_id = SCHEMA_ID('OLAP_CUBES') 
      AND name LIKE 'vCube_%'
    """)
    
    cubes = [row[0] for row in cursor.fetchall()]
    
    if not cubes:
        st.info("Générez d'abord un cube dans l'onglet précédent")
        return
    
    # Sélection cube
    selected_cube = st.selectbox("Cube à analyser:", cubes)
    
    if selected_cube:
        # Charger les colonnes
        sample = pd.read_sql(f"SELECT TOP 1 * FROM OLAP_CUBES.{selected_cube}", conn)
        columns = sample.columns.tolist()
        
        # Configurer l'analyse
        col1, col2, col3 = st.columns(3)
        
        with col1:
            rows = st.multiselect("Lignes:", columns, default=columns[:2])
        
        with col2:
            measures = st.multiselect("Mesures:", columns, default=columns[-2:])
        
        with col3:
            # Filtres simples
            if 'Year' in columns:
                years = pd.read_sql(f"SELECT DISTINCT Year FROM OLAP_CUBES.{selected_cube} ORDER BY Year", conn)
                selected_years = st.multiselect("Années:", years['Year'].tolist())
        
        # Analyser
        if st.button("Analyser"):
            with st.spinner("Calcul en cours..."):
                # Construire la requête
                select_fields = []
                
                if rows:
                    select_fields.extend(rows)
                
                if measures:
                    for measure in measures:
                        if measure in ['TauxExpédition']:
                            select_fields.append(f"AVG({measure}) as {measure}")
                        else:
                            select_fields.append(f"SUM({measure}) as {measure}")
                
                where_clause = ""
                if 'selected_years' in locals() and selected_years:
                    years_str = ', '.join(map(str, selected_years))
                    where_clause = f"WHERE Year IN ({years_str})"
                
                group_clause = ""
                if rows:
                    group_clause = f"GROUP BY {', '.join(rows)}"
                
                query = f"""
                SELECT {', '.join(select_fields) if select_fields else '*'}
                FROM OLAP_CUBES.{selected_cube}
                {where_clause}
                {group_clause}
                ORDER BY {rows[0] if rows else '1'}
                """
                
                try:
                    df = pd.read_sql(query, conn)
                    
                    if not df.empty:
                        st.dataframe(df, use_container_width=True)
                        
                        # Graphique simple
                        if rows and measures:
                            fig = px.bar(
                                df.head(20),
                                x=rows[0],
                                y=measures[0],
                                title=f"Analyse {selected_cube}"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("Aucun résultat")
                        
                except Exception as e:
                    st.error(f"Erreur d'analyse: {e}")

# ========== MAIN APPLICATION ==========
def main():
    st.title("BI Dashboard & OLAP")
    
    tab1, tab2, tab3 = st.tabs([
        "Dashboard", 
        "Génération OLAP", 
        "Analyse OLAP"
    ])
    
    with tab1:
        run_dashboard_tab()
    
    with tab2:
        run_olap_tab()
    
    with tab3:
        run_olap_analysis_tab()

if __name__ == "__main__":
    main()