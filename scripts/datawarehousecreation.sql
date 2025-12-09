-- Create database only if it does NOT exist
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'DWH_Northwind')
BEGIN
    CREATE DATABASE DWH_Northwind;
END
GO

USE DWH_Northwind;
GO

-- Drop tables if they exist (optional but prevents errors when re-running)
IF OBJECT_ID('FactOrders', 'U') IS NOT NULL DROP TABLE FactOrders;
IF OBJECT_ID('DimDate', 'U') IS NOT NULL DROP TABLE DimDate;
IF OBJECT_ID('DimEmployee', 'U') IS NOT NULL DROP TABLE DimEmployee;
IF OBJECT_ID('DimCustomer', 'U') IS NOT NULL DROP TABLE DimCustomer;
GO

-- Creating Customer Dimension 
CREATE TABLE DimCustomer (
    CustomerKey INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID NVARCHAR(10) NOT NULL,
    CompanyName NVARCHAR(100),
    ContactName NVARCHAR(100),
    JobTitle NVARCHAR(100),
    Address NVARCHAR(255),
    City NVARCHAR(100),
    Country NVARCHAR(100)
);

-- Creating Employee Dimension
CREATE TABLE DimEmployee (
    EmployeeKey INT IDENTITY(1,1) PRIMARY KEY,
    EmployeeID NVARCHAR(10) NOT NULL,
    LastName NVARCHAR(100),
    FirstName NVARCHAR(100),
    JobTitle NVARCHAR(100),
    Address NVARCHAR(255),
    City NVARCHAR(100),
    Country NVARCHAR(100)
);

-- Creating Date dimension
CREATE TABLE DimDate (
    DateKey INT IDENTITY(1,1) PRIMARY KEY,
    Month INT,
    Year INT,
    DateText NVARCHAR(7) 
);

-- Creating Facts Table
CREATE TABLE FactOrders (
    OrderID INT PRIMARY KEY,
    CustomerKey INT NOT NULL,
    EmployeeKey INT NOT NULL,
    DateKey INT NOT NULL,     
    IsShipped BIT NOT NULL,
    FOREIGN KEY (CustomerKey) REFERENCES DimCustomer(CustomerKey),
    FOREIGN KEY (EmployeeKey) REFERENCES DimEmployee(EmployeeKey),
    FOREIGN KEY (DateKey) REFERENCES DimDate(DateKey)
);
