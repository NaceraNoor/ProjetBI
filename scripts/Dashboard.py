# bi_dashboard_refresh.py
import streamlit as st
import pandas as pd
import plotly.express as px
import pyodbc
from datetime import datetime

# ========== PAGE CONFIG ==========
st.set_page_config(
    page_title="BI Dashboard - Northwind",
    layout="wide"
)

# ========== CUSTOM STYLE ==========
st.markdown("""
<style>
    .main-title {
        font-size: 2.8rem;
        color: #FF6B8B;
        text-align: center;
        margin-bottom: 1rem;
        font-weight: bold;
    }
    .kpi-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
        text-align: center;
    }
    .refresh-btn {
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ========== DATABASE CONNECTION ==========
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

# ========== SQL QUERIES ==========
def get_orders_data():
    """Get all orders with status"""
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
    """Get summary KPIs"""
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
    """Get employee performance"""
    query = """
    SELECT 
        de.FirstName + ' ' + de.LastName as employee,
        de.JobTitle,
        COUNT(fo.OrderID) as total_orders,
        SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count,
        SUM(CASE WHEN fo.IsShipped = 0 THEN 1 ELSE 0 END) as not_shipped_count
    FROM FactOrders fo
    JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
    GROUP BY de.FirstName + ' ' + de.LastName, de.JobTitle
    ORDER BY total_orders DESC
    """
    return query

def get_customer_stats():
    """Get customer activity"""
    query = """
    SELECT 
        dc.CompanyName as customer,
        COUNT(fo.OrderID) as order_count,
        SUM(CASE WHEN fo.IsShipped = 1 THEN 1 ELSE 0 END) as shipped_count,
        SUM(CASE WHEN fo.IsShipped = 0 THEN 1 ELSE 0 END) as not_shipped_count
    FROM FactOrders fo
    JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
    GROUP BY dc.CompanyName
    ORDER BY order_count DESC
    """
    return query

def get_country_stats():
    """Get country statistics"""
    query = """
    SELECT TOP 10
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

# ========== MAIN APP ==========
def main():
    # Title and refresh button
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown('<h1 class="main-title">📊 BI Dashboard - Northwind Orders</h1>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="refresh-btn">', unsafe_allow_html=True)
        if st.button("🔄 Refresh Data", type="primary", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Get database connection
    conn = get_db_connection()
    
    if not conn:
        st.warning("⚠️ No database connection.")
        return
    
    # Get data
    with st.spinner("Loading data..."):
        orders_query = get_orders_data()
        df = pd.read_sql(orders_query, conn)
        
        summary_query = get_summary_stats()
        summary_df = pd.read_sql(summary_query, conn)
    
    # ========== KPI CARDS ==========
    st.subheader("📊 Key Performance Indicators")
    
    # Safely extract values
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
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{total:,}</h3>
            <p>Total Orders</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{shipped:,}</h3>
            <p>Shipped</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{not_shipped:,}</h3>
            <p>Not Shipped</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{customers:,}</h3>
            <p>Unique Customers</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{employees:,}</h3>
            <p>Active Employees</p>
        </div>
        """, unsafe_allow_html=True)
    
    # ========== VISUALIZATIONS ==========
    st.markdown("---")
    
    tab1, tab2, tab3 = st.tabs(["📈 Overview", "👥 Employees", "🏢 Customers"])
    
    with tab1:
        # Status distribution pie chart
        if not df.empty:
            # Première ligne : 2 graphiques
            col1, col2 = st.columns(2)
            
            with col1:
                status_counts = df['Status'].value_counts()
                fig1 = px.pie(
                    values=status_counts.values,
                    names=status_counts.index,
                    title="Order Status Distribution",
                    color_discrete_sequence=['#00CC96', '#EF553B']
                )
                fig1.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                # Monthly orders trend
                if 'OrderDate' in df.columns and not df.empty:
                    # Group by month/year
                    monthly_orders = df.groupby(['Year', 'Month']).size().reset_index(name='count')
                    monthly_orders['Date'] = monthly_orders['Month'].astype(str) + '/' + monthly_orders['Year'].astype(str)
                    
                    fig2 = px.line(
                        monthly_orders,
                        x='Date',
                        y='count',
                        title="Monthly Orders Trend",
                        markers=True
                    )
                    fig2.update_layout(
                        xaxis_title="Month/Year",
                        yaxis_title="Number of Orders",
                        xaxis_tickangle=-45
                    )
                    st.plotly_chart(fig2, use_container_width=True)
            
            # Ligne séparatrice
            st.markdown("---")
            
            # Deuxième ligne : Graphique par pays
            st.subheader("🌍 Geographic Distribution")
            
            if conn:
                # Récupérer les données par pays
                country_df = pd.read_sql(get_country_stats(), conn)
                
                if not country_df.empty:
                    # Créer deux colonnes pour le graphique et les métriques
                    col_left, col_right = st.columns([2, 1])
                    
                    with col_left:
                        # Graphique à barres par pays
                        fig_country = px.bar(
                            country_df,
                            x='country',
                            y='order_count',
                            title="Top 10 Countries by Orders",
                            color='order_count',
                            color_continuous_scale='Viridis',
                            hover_data=['shipped_count']
                        )
                        fig_country.update_layout(
                            xaxis_title="Country",
                            yaxis_title="Number of Orders",
                            xaxis_tickangle=-45,
                            height=400
                        )
                        st.plotly_chart(fig_country, use_container_width=True)
                    
                    with col_right:
                        # Métriques pour les 3 premiers pays
                        st.markdown("### 🏆 Top Performers")
                        
                        # Top 3 des pays
                        top_countries = country_df.head(3)
                        
                        for i, (_, row) in enumerate(top_countries.iterrows()):
                            # Calcul du taux d'expédition
                            shipping_rate = (row['shipped_count'] / row['order_count'] * 100) if row['order_count'] > 0 else 0
                            
                            # Affichage en carte
                            st.markdown(f"""
                            <div style="
                                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                                padding: 15px;
                                border-radius: 10px;
                                margin-bottom: 10px;
                                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                            ">
                                <h4 style="margin: 0; color: #2c3e50;">{row['country']}</h4>
                                <p style="margin: 5px 0; font-size: 1.5rem; font-weight: bold; color: #3498db;">
                                    {row['order_count']:,} orders
                                </p>
                                <p style="margin: 0; color: #7f8c8d;">
                                    📦 {row['shipped_count']:,} shipped
                                </p>
                                <p style="margin: 0; color: #27ae60;">
                                    📊 {shipping_rate:.1f}% rate
                                </p>
                            </div>
                            """, unsafe_allow_html=True)
                        
                        # Statistiques globales par pays
                        st.markdown("### 📊 Country Stats")
                        total_countries = len(country_df)
                        avg_orders = country_df['order_count'].mean()
                        
                        st.metric("Total Countries", f"{total_countries}")
                        st.metric("Avg Orders/Country", f"{avg_orders:.1f}")
                        
                        # Bouton pour voir tous les pays
                        if st.button("📋 View All Countries", use_container_width=True):
                            st.dataframe(
                                country_df,
                                use_container_width=True,
                                column_config={
                                    "country": "Country",
                                    "order_count": "Total Orders",
                                    "shipped_count": "Shipped Orders"
                                },
                                hide_index=True
                            )
    
    with tab2:
        if conn:
            employee_df = pd.read_sql(get_employee_stats(), conn)
            if not employee_df.empty:
                # Bar chart for employee performance
                fig = px.bar(
                    employee_df.head(10),
                    x='employee',
                    y=['shipped_count', 'not_shipped_count'],
                    title="Top 10 Employees - Order Performance",
                    barmode='group',
                    color_discrete_map={'shipped_count': '#00CC96', 'not_shipped_count': '#EF553B'}
                )
                fig.update_layout(
                    xaxis_title="Employee",
                    yaxis_title="Number of Orders",
                    xaxis_tickangle=-45
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Employee table
                st.dataframe(
                    employee_df.head(15),
                    use_container_width=True,
                    column_config={
                        "employee": "Employee",
                        "JobTitle": "Job Title",
                        "total_orders": "Total Orders",
                        "shipped_count": "Shipped",
                        "not_shipped_count": "Not Shipped"
                    },
                    hide_index=True
                )
    
    with tab3:
        if conn:
            customer_df = pd.read_sql(get_customer_stats(), conn)
            if not customer_df.empty:
                # Customer activity chart
                fig = px.bar(
                    customer_df.head(10),
                    x='customer',
                    y='order_count',
                    title="Top 10 Customers",
                    color='order_count',
                    color_continuous_scale='Viridis'
                )
                fig.update_layout(
                    xaxis_title="Customer",
                    yaxis_title="Number of Orders",
                    xaxis_tickangle=-45
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Customer table
                st.dataframe(
                    customer_df.head(20),
                    use_container_width=True,
                    column_config={
                        "customer": "Customer",
                        "order_count": "Total Orders",
                        "shipped_count": "Shipped",
                        "not_shipped_count": "Not Shipped"
                    },
                    hide_index=True
                )
    
    # ========== DATA TABLE ==========
    st.markdown("---")
    st.subheader("📋 Order Details")
    
    if not df.empty:
        st.dataframe(
            df.head(100),  # Show first 100 rows only
            use_container_width=True,
            column_config={
                "OrderID": "Order ID",
                "Status": "Status",
                "Employee": "Employee",
                "Customer": "Customer",
                "OrderDate": "Order Date",
                "Month": "Month",
                "Year": "Year"
            },
            hide_index=True
        )
        
        # Export button
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Full Data (CSV)",
            data=csv,
            file_name=f"northwind_orders_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    # ========== FOOTER ==========
    st.markdown("---")
    st.caption(f"📅 Data last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} • Total records: {len(df):,}")

# ========== RUN APP ==========
if __name__ == "__main__":
    main()