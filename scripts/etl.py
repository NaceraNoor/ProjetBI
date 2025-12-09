import pandas as pd
import pyodbc

customer_acc_columns = [
    'ID', 'Company', 'Last Name', 'First Name', 'E-mail Address', 'Job Title',
    'Business Phone', 'Home Phone', 'Mobile Phone', 'Fax Number', 'Address', 'City', 'State/Province',
    'ZIP/Postal Code', 'Country/Region', 'Web Page', 'Notes', 'Attachments'
]
employee_acc_columns = [
    'ID', 'Company', 'Last Name', 'First Name', 'E-mail Address', 'Job Title',
    'Business Phone', 'Home Phone', 'Mobile Phone', 'Fax Number', 'Address', 'City', 'State/Province',
    'ZIP/Postal Code', 'Country/Region', 'Web Page', 'Notes', 'Attachments'
]
order_acc_columns = [
    'OrderID', 'EmployeeID', 'CustomerID', 'Order Date', 'ShippedDate', 'Shipper ID',
    'Ship Name', 'Ship Address', 'Ship City', 'Ship State/Province', 'Ship ZIP/Postal Code',
    'Ship Country/Region', 'Shipping Fee', 'Taxes', 'Payment Type', 'Paid Date', 'Notes', 
    'Tax Rate', 'Tax Status', 'Status ID'
]
#TRANSFORM DATA FROM ACCESS
customers_acc = pd.read_csv(r'..\data\Customers.csv', sep=';', header=None, names=customer_acc_columns, quotechar='"', encoding='latin1')
employees_acc = pd.read_csv(r'..\data\Employees.csv', sep=';', header=None, names=employee_acc_columns, quotechar='"', encoding='latin1')
orders_acc = pd.read_csv(r'..\data\Orders.csv', sep=';', header=None, names=order_acc_columns, quotechar='"', encoding='latin1')

customers_acc['ContactName'] = customers_acc['First Name'] + ' ' + customers_acc['Last Name']
customers_acc['ID'] = customers_acc['ID'].astype(str)

employees_acc['ID'] = employees_acc['ID'].astype(str) + 'ACCESS'

orders_acc['Order Date'] = pd.to_datetime(orders_acc['Order Date'], dayfirst=True, errors='coerce')  
start_date = orders_acc['Order Date'].min()
end_date = orders_acc['Order Date'].max()

dates_acc = pd.DataFrame({'Date': pd.date_range(start=start_date, end=end_date)})
dates_acc['Month'] = dates_acc['Date'].dt.month
dates_acc['Year'] = dates_acc['Date'].dt.year
dates_acc['DateText'] = dates_acc['Date'].dt.strftime('%m/%Y')

orders_acc['IsShipped'] = orders_acc['ShippedDate'].notna().astype(int)
orders_acc['CustomerID'] = orders_acc['CustomerID'].astype(str)
orders_acc['Month'] = orders_acc['Order Date'].dt.month
orders_acc['Year'] = orders_acc['Order Date'].dt.year


#CONNECTION TO SQL SERVER SOURCE DB
src_conn = pyodbc.connect(
    r'DRIVER={SQL Server};SERVER=DESKTOP-63R80SJ\SQLEXHAMZA;DATABASE=Northwind;Trusted_Connection=yes;'
)

#EXTRACTION OF SQL SERVER DATA
customers_sql = pd.read_sql("SELECT * FROM Customers", src_conn)
employees_sql = pd.read_sql("SELECT * FROM Employees", src_conn)
orders_sql = pd.read_sql("SELECT * FROM Orders", src_conn)

dim_c = pd.DataFrame({
    "ID": customers_sql["CustomerID"].astype(str),
    "Company": customers_sql["CompanyName"],
    "ContactName": customers_sql["ContactName"],
    "Job Title": customers_sql["ContactTitle"],
    "Address": customers_sql["Address"],
    "City": customers_sql["City"],
    "Country/Region": customers_sql["Country"]
})
dim_c = dim_c[['ID','Company', 'ContactName', 'Job Title', 'Address', 'City', 'Country/Region']]
#CONCATENATION OF CUSTOMERS DATA FROM BOTH ACCESS AND SQL SERVER
customers = pd.concat([customers_acc, dim_c], ignore_index=True)
dim_e = pd.DataFrame({
    "ID": employees_sql["EmployeeID"].astype(str)+ 'SQL',
    "Last Name": employees_sql["LastName"],
    "First Name": employees_sql["FirstName"],
    "Job Title": employees_sql["Title"],
    "Address": employees_sql["Address"],
    "City": employees_sql["City"],
    "Country/Region": employees_sql["Country"]
})
dim_e = dim_e[['ID','Last Name', 'First Name', 'Job Title', 'Address', 'City', 'Country/Region']]
#CONCATENATION OF EMPLOYEES DATA FROM BOTH ACCESS AND SQL SERVER
employees = pd.concat([employees_acc, dim_e], ignore_index=True)

orders_sql['OrderDate'] = pd.to_datetime(orders_sql['OrderDate'])

dates_sql = pd.DataFrame({
    'Date': pd.date_range(orders_sql['OrderDate'].min(), orders_sql['OrderDate'].max())
})
dates_sql['Year'] = dates_sql['Date'].dt.year
dates_sql['Month'] = dates_sql['Date'].dt.month
dates_sql['DateText'] = dates_sql['Date'].dt.strftime('%m/%Y')
#CONCATENATION OF DATES DATA FROM BOTH ACCESS AND SQL SERVER AND DELETING DUPLICATES
dates = pd.concat([dates_acc, dates_sql], ignore_index=True)
dates = dates.drop_duplicates(subset=['Month', 'Year'])

dw_conn = pyodbc.connect(
    r'DRIVER={SQL Server};SERVER=DESKTOP-63R80SJ\SQLEXHAMZA;DATABASE=DWH_Northwind;Trusted_Connection=yes;'
)
cursor_sql = dw_conn.cursor()
#INSERTION OF CUSTOMERS FROM BOTH
for _, row in customers.iterrows():
    cursor_sql.execute("""
        INSERT INTO DimCustomer (CustomerID, CompanyName, ContactName, JobTitle, Address, City, Country)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, row.ID, row.Company, row.ContactName, row['Job Title'], row.Address, row.City, row['Country/Region'])
#INSERTION OF EMPLOYEES FROM BOTH
for _, row in employees.iterrows():
    cursor_sql.execute("""
        INSERT INTO DimEmployee (EmployeeID, LastName, FirstName, JobTitle, Address, City, Country)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, row.ID, row['Last Name'], row['First Name'], row['Job Title'], row.Address, row.City, row['Country/Region'])

#INSERTION OF DATES FROM BOTH
for _, row in dates.iterrows():
    cursor_sql.execute("""
        INSERT INTO DimDate (Month, Year, DateText)
        VALUES (?, ?, ?)
    """, row.Month, row.Year, row.DateText)

#EXTRACT THE DIMENSIONS FROM THE DATAWAREHOUSE
dim_customer = pd.read_sql("SELECT CustomerKey, CustomerID FROM DimCustomer", dw_conn)
dim_employee = pd.read_sql("SELECT EmployeeKey, EmployeeID FROM DimEmployee", dw_conn)
dim_date = pd.read_sql("SELECT DateKey, Year, Month FROM DimDate", dw_conn)

#TRANSFORM THE ORDERS TABLE IN SQL
orders_sql['Year'] = orders_sql['OrderDate'].dt.year
orders_sql['Month'] = orders_sql['OrderDate'].dt.month

orders_sql['EmployeeID'] = orders_sql['EmployeeID'].astype(str) + 'SQL'
orders_sql = orders_sql.merge(dim_customer, on="CustomerID", how="left")
orders_sql = orders_sql.merge(dim_employee, on="EmployeeID", how="left")
orders_sql = orders_sql.merge(dim_date, on=["Year", "Month"], how="left")
orders_sql['IsShipped'] = orders_sql['ShippedDate'].notna().astype(int)

#TRANSFORM THE ORDERS TABLE IN ACCESS
orders_acc['EmployeeID'] = orders_acc['EmployeeID'].astype(str) + 'ACCESS'
orders_acc = orders_acc.merge(dim_customer, on='CustomerID', how='left')
orders_acc = orders_acc.merge(dim_employee, on='EmployeeID', how='left')
orders_acc = orders_acc.merge(dim_date, on=['Month', 'Year'], how='left')
orders_acc['IsShipped'] = orders_acc['ShippedDate'].notna().astype(int)

#CONCATENATE ORDERS DATA FROM ACCESS AND SQL 
orders = pd.concat([orders_acc,orders_sql], ignore_index=True)
for _, row in orders.iterrows():
    cursor_sql.execute("""
        INSERT INTO FactOrders (OrderID, CustomerKey, EmployeeKey, DateKey, IsShipped)
        VALUES (?, ?, ?, ?, ?)
    """, row.OrderID, row.CustomerKey, row.EmployeeKey, row.DateKey, row.IsShipped)

dw_conn.commit()
cursor_sql.close()
dw_conn.close()
src_conn.close()