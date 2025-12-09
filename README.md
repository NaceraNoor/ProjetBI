# Business Intelligence Project – Data Warehouse, ETL & Dashboard

## Description
This project aims to combine data from two heterogenous sources and store them in a data warehouse for decision-making purposes.

## Project Structure
/data folder contains the CSV files containing the data from the Access DB.
/scripts folder contains:
    - two Python scripts (.py): etl.py and Dashboard.py 
    - a SQL script (.sql): datawarehousecreation.sql
/reports folder contains a PDF file describing the entire process of creating the project.
/video folder contains a video explaining the creation of the project.

## Prerequisites
- Python 
- SQL Server
- Python Libraries:
   - pandas
   - pyodbc
   - streamlit
   - plotly
   
Command to install the required libraries: pip install pandas pyodbc streamlit plotly

## How to run the project

### 1. Create the Data Warehouse
Open the scripts/datawarehousecreation.sql in SQL Server Management Studio and run it.

### 2. Extract, Transform and Load the data
Execute this line in CMD: py scripts/etl.py 

### 3. Visualize the results
Execute this line in CMD: py -m streamlit run scripts/Dashboard.py

## Author 
Hamza Nacera Nour 

