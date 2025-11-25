-- Tạo database mới
CREATE DATABASE YOLO_APP;
GO
USE YOLO_APP;
GO

-- Tạo bảng LoaiRau
IF OBJECT_ID('LoaiRau', 'U') IS NULL
BEGIN
    CREATE TABLE LoaiRau (
        MaRau INT PRIMARY KEY,
        TenRau NVARCHAR(255) NOT NULL
    );
END
GO

-- Tạo bảng HinhAnh
IF OBJECT_ID('HinhAnh', 'U') IS NULL
BEGIN
    CREATE TABLE HinhAnh (
        MaAnh INT IDENTITY(1,1) PRIMARY KEY,
        TenFile NVARCHAR(255) NOT NULL,
        DuongDan NVARCHAR(500) NOT NULL,
        MaRau INT NULL,
        MaNguoiDung INT NULL,
        Nguon NVARCHAR(50) DEFAULT N'Người dùng',
        ThoiGian DATETIME DEFAULT GETDATE()
    );
END
GO

-- Tạo bảng DuDoan
IF OBJECT_ID('DuDoan', 'U') IS NULL
BEGIN
    CREATE TABLE DuDoan (
        MaDuDoan INT IDENTITY(1,1) PRIMARY KEY,
        MaAnh INT NOT NULL FOREIGN KEY REFERENCES HinhAnh(MaAnh),
        MaRauDuDoan INT NOT NULL FOREIGN KEY REFERENCES LoaiRau(MaRau),
        MaMH INT NOT NULL,
        DoTinCay FLOAT
    );
END
GO
