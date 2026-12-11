/* Esquema relacional del Sistema de Patología Médica.
   Ejecutar manualmente en SQL Server desde la computadora del usuario.
   Compatible con SQL Server 2012 y versiones posteriores.
   No elimina bases de datos ni tablas existentes.
   Las entidades con columna id usan INT IDENTITY; este script no convierte
   UUID ni migra bases creadas con el esquema anterior.
*/
IF DB_ID(N'PatologiaDB') IS NULL
BEGIN
    CREATE DATABASE PatologiaDB;
END
GO
USE [PatologiaDB];
GO
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

IF EXISTS (
    SELECT 1
    FROM (VALUES
        (N'dbo.usuarios', N'id', 1),
        (N'dbo.tipos_muestras', N'id', 1),
        (N'dbo.muestras', N'id', 1),
        (N'dbo.muestras', N'tipo_muestra_id', 0),
        (N'dbo.tarifas', N'id', 1),
        (N'dbo.tarifas', N'muestra_id', 0),
        (N'dbo.centros_salud', N'id', 1),
        (N'dbo.tipos_flora', N'id', 1),
        (N'dbo.diagnosticos', N'id', 1),
        (N'dbo.bethesda', N'id', 1),
        (N'dbo.estudios', N'muestra_id', 0),
        (N'dbo.estudios', N'tarifa_id', 0),
        (N'dbo.estudios', N'centro_salud_id', 0),
        (N'dbo.resultados_biopsia', N'usuario_id', 0),
        (N'dbo.resultados_citologia', N'flora_microbiana_id', 0),
        (N'dbo.resultados_citologia', N'usuario_id', 0)
    ) AS esperadas(tabla, columna, es_identidad)
    INNER JOIN sys.columns AS c
        ON c.object_id = OBJECT_ID(esperadas.tabla)
       AND c.name = esperadas.columna
    WHERE c.system_type_id <> 56
       OR (esperadas.es_identidad = 1 AND c.is_identity <> 1)
)
    THROW 51001, 'El esquema existente no usa INT IDENTITY. Use una base nueva; este script no migra UUID ni datos.', 1;
GO

IF OBJECT_ID(N'dbo.usuarios', N'U') IS NULL
CREATE TABLE dbo.usuarios (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_usuarios PRIMARY KEY,
    email nvarchar(320) NOT NULL,
    nombre nvarchar(200) NOT NULL,
    cargo nvarchar(200) NOT NULL CONSTRAINT DF_pat_usuarios_cargo DEFAULT N'',
    rol nvarchar(30) NOT NULL,
    password_hash nvarchar(255) NOT NULL,
    created_at datetime2(3) NOT NULL CONSTRAINT DF_pat_usuarios_created DEFAULT SYSUTCDATETIME(),
    cu nvarchar(128) NULL,
    CONSTRAINT UQ_pat_usuarios_email UNIQUE (email),
    CONSTRAINT CK_pat_usuarios_rol CHECK (rol IN (N'Administrador', N'Recepcionista', N'Medico', N'Estadistica'))
);
GO
IF COL_LENGTH(N'dbo.usuarios', N'cargo') IS NULL
    ALTER TABLE dbo.usuarios ADD cargo nvarchar(200) NOT NULL
        CONSTRAINT DF_pat_usuarios_cargo DEFAULT N'';
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.usuarios') AND name=N'IX_pat_usuarios_cu')
    CREATE UNIQUE INDEX IX_pat_usuarios_cu ON dbo.usuarios(cu) WHERE cu IS NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.usuarios') AND name=N'IX_pat_usuarios_created')
    CREATE INDEX IX_pat_usuarios_created ON dbo.usuarios(created_at DESC);
GO

IF OBJECT_ID(N'dbo.tipos_muestras', N'U') IS NULL
CREATE TABLE dbo.tipos_muestras (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_tipos_muestras PRIMARY KEY,
    numero int NOT NULL,
    nombre nvarchar(200) NOT NULL,
    CONSTRAINT UQ_pat_tipos_muestras_nombre UNIQUE (nombre)
);
GO
IF OBJECT_ID(N'dbo.muestras', N'U') IS NULL
CREATE TABLE dbo.muestras (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_muestras PRIMARY KEY,
    numero int NOT NULL,
    nombre nvarchar(200) NOT NULL,
    tipo_estudio nvarchar(30) NOT NULL,
    tipo_muestra_id int NOT NULL,
    CONSTRAINT FK_pat_muestras_tipo FOREIGN KEY (tipo_muestra_id) REFERENCES dbo.tipos_muestras(id),
    CONSTRAINT UQ_pat_muestras_nombre UNIQUE (nombre)
);
GO
IF OBJECT_ID(N'dbo.tarifas', N'U') IS NULL
CREATE TABLE dbo.tarifas (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_tarifas PRIMARY KEY,
    nombre nvarchar(200) NOT NULL,
    precio decimal(19,2) NOT NULL,
    nombre_descuento nvarchar(200) NOT NULL CONSTRAINT DF_pat_tarifas_descuento DEFAULT N'',
    monto_descuento decimal(19,2) NOT NULL CONSTRAINT DF_pat_tarifas_monto DEFAULT 0,
    muestra_id int NOT NULL,
    vigente bit NOT NULL CONSTRAINT DF_pat_tarifas_vigente DEFAULT 1,
    CONSTRAINT FK_pat_tarifas_muestra FOREIGN KEY (muestra_id) REFERENCES dbo.muestras(id),
    CONSTRAINT CK_pat_tarifas_precios CHECK (precio >= 0 AND monto_descuento >= 0)
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.tarifas') AND name=N'IX_pat_tarifas_muestra_vigente')
    CREATE INDEX IX_pat_tarifas_muestra_vigente ON dbo.tarifas(muestra_id, vigente);
GO

IF OBJECT_ID(N'dbo.centros_salud', N'U') IS NULL
CREATE TABLE dbo.centros_salud (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_centros_salud PRIMARY KEY,
    nombre nvarchar(200) NOT NULL,
    direccion nvarchar(500) NOT NULL,
    telefono nvarchar(80) NOT NULL,
    email nvarchar(320) NOT NULL,
    CONSTRAINT UQ_pat_centros_salud_nombre UNIQUE (nombre)
);
GO
IF OBJECT_ID(N'dbo.pacientes', N'U') IS NULL
CREATE TABLE dbo.pacientes (
    ci nvarchar(40) NOT NULL CONSTRAINT PK_pat_pacientes PRIMARY KEY,
    apellido_paterno nvarchar(150) NOT NULL,
    apellido_materno nvarchar(150) NOT NULL,
    nombres nvarchar(200) NOT NULL,
    sexo nvarchar(30) NOT NULL,
    fecha_nacimiento date NOT NULL,
    direccion nvarchar(500) NOT NULL,
    telefono nvarchar(80) NOT NULL
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.pacientes') AND name=N'IX_pat_pacientes_nombre')
    CREATE INDEX IX_pat_pacientes_nombre ON dbo.pacientes(apellido_paterno, apellido_materno, nombres);
GO

IF OBJECT_ID(N'dbo.tipos_flora', N'U') IS NULL
CREATE TABLE dbo.tipos_flora (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_tipos_flora PRIMARY KEY,
    tipo nvarchar(200) NOT NULL CONSTRAINT UQ_pat_tipos_flora_tipo UNIQUE,
    vigente bit NOT NULL CONSTRAINT DF_pat_tipos_flora_vigente DEFAULT 1
);
GO
IF OBJECT_ID(N'dbo.diagnosticos', N'U') IS NULL
CREATE TABLE dbo.diagnosticos (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_diagnosticos PRIMARY KEY,
    diagnostico nvarchar(450) NOT NULL CONSTRAINT UQ_pat_diagnosticos_nombre UNIQUE,
    vigente bit NOT NULL CONSTRAINT DF_pat_diagnosticos_vigente DEFAULT 1
);
GO
IF OBJECT_ID(N'dbo.bethesda', N'U') IS NULL
CREATE TABLE dbo.bethesda (
    id int IDENTITY(1,1) NOT NULL CONSTRAINT PK_pat_bethesda PRIMARY KEY,
    tipo nvarchar(200) NOT NULL CONSTRAINT UQ_pat_bethesda_tipo UNIQUE,
    vigente bit NOT NULL CONSTRAINT DF_pat_bethesda_vigente DEFAULT 1
);
GO

IF OBJECT_ID(N'dbo.estudios', N'U') IS NULL
CREATE TABLE dbo.estudios (
    codigo nvarchar(32) NOT NULL CONSTRAINT PK_pat_estudios PRIMARY KEY,
    tipo_estudio nvarchar(30) NOT NULL,
    paciente_ci nvarchar(40) NOT NULL,
    muestra_id int NOT NULL,
    tarifa_id int NOT NULL,
    cantidad int NOT NULL CONSTRAINT DF_pat_estudios_cantidad DEFAULT 1,
    precio_final decimal(19,2) NOT NULL,
    medico_solicitante nvarchar(200) NOT NULL,
    centro_salud_id int NOT NULL,
    cod_factura_centro nvarchar(80) NOT NULL CONSTRAINT DF_pat_estudios_factura DEFAULT N'',
    fecha_recepcion date NOT NULL,
    hora_recepcion time(0) NOT NULL,
    CONSTRAINT FK_pat_estudios_paciente FOREIGN KEY (paciente_ci) REFERENCES dbo.pacientes(ci),
    CONSTRAINT FK_pat_estudios_muestra FOREIGN KEY (muestra_id) REFERENCES dbo.muestras(id),
    CONSTRAINT FK_pat_estudios_tarifa FOREIGN KEY (tarifa_id) REFERENCES dbo.tarifas(id),
    CONSTRAINT FK_pat_estudios_centro FOREIGN KEY (centro_salud_id) REFERENCES dbo.centros_salud(id),
    CONSTRAINT CK_pat_estudios_cantidad CHECK (cantidad > 0),
    CONSTRAINT CK_pat_estudios_tipo CHECK (tipo_estudio IN (N'Biopsia', N'Citologia'))
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.estudios') AND name=N'IX_pat_estudios_fecha_centro')
    CREATE INDEX IX_pat_estudios_fecha_centro ON dbo.estudios(centro_salud_id, fecha_recepcion, tipo_estudio);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.estudios') AND name=N'IX_pat_estudios_paciente_fecha')
    CREATE INDEX IX_pat_estudios_paciente_fecha ON dbo.estudios(paciente_ci, fecha_recepcion DESC);
GO
IF OBJECT_ID(N'dbo.contadores_estudios', N'U') IS NULL
CREATE TABLE dbo.contadores_estudios (
    tipo_estudio nvarchar(30) NOT NULL,
    anio int NOT NULL,
    siguiente_numero int NOT NULL,
    CONSTRAINT PK_pat_contadores_estudios PRIMARY KEY (tipo_estudio, anio)
);
GO

IF OBJECT_ID(N'dbo.resultados_biopsia', N'U') IS NULL
CREATE TABLE dbo.resultados_biopsia (
    estudio_codigo nvarchar(32) NOT NULL CONSTRAINT PK_pat_resultados_biopsia PRIMARY KEY,
    material nvarchar(max) NOT NULL,
    diagnostico_clinico nvarchar(max) NOT NULL,
    examen_macroscopico nvarchar(max) NOT NULL,
    examen_microscopico nvarchar(max) NOT NULL,
    diagnostico nvarchar(max) NOT NULL,
    sugerencias nvarchar(max) NOT NULL,
    fecha_llenado date NOT NULL,
    hora_llenado time(0) NOT NULL,
    usuario_id int NOT NULL,
    finalizado bit NOT NULL CONSTRAINT DF_pat_biopsia_finalizado DEFAULT 0,
    finalizado_por_nombre nvarchar(200) NULL,
    finalizado_por_cargo nvarchar(200) NULL,
    fecha_finalizacion date NULL,
    CONSTRAINT FK_pat_biopsia_estudio FOREIGN KEY (estudio_codigo) REFERENCES dbo.estudios(codigo),
    CONSTRAINT FK_pat_biopsia_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(id)
);
GO
IF COL_LENGTH(N'dbo.resultados_biopsia', N'sugerencias') IS NULL
    ALTER TABLE dbo.resultados_biopsia ADD sugerencias nvarchar(max) NOT NULL
        CONSTRAINT DF_pat_biopsia_sugerencias DEFAULT N'';
IF COL_LENGTH(N'dbo.resultados_biopsia', N'finalizado_por_nombre') IS NULL
    ALTER TABLE dbo.resultados_biopsia ADD finalizado_por_nombre nvarchar(200) NULL;
IF COL_LENGTH(N'dbo.resultados_biopsia', N'finalizado_por_cargo') IS NULL
    ALTER TABLE dbo.resultados_biopsia ADD finalizado_por_cargo nvarchar(200) NULL;
IF COL_LENGTH(N'dbo.resultados_biopsia', N'fecha_finalizacion') IS NULL
    ALTER TABLE dbo.resultados_biopsia ADD fecha_finalizacion date NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.resultados_biopsia') AND name=N'IX_pat_biopsia_usuario')
    CREATE INDEX IX_pat_biopsia_usuario ON dbo.resultados_biopsia(usuario_id);
GO
IF OBJECT_ID(N'dbo.resultados_citologia', N'U') IS NULL
CREATE TABLE dbo.resultados_citologia (
    estudio_codigo nvarchar(32) NOT NULL CONSTRAINT PK_pat_resultados_citologia PRIMARY KEY,
    resultado_muestra nvarchar(40) NOT NULL,
    causa_insatisfactorio nvarchar(max) NOT NULL,
    diagnostico_clinico nvarchar(max) NOT NULL,
    bethesda nvarchar(max) NOT NULL CONSTRAINT DF_pat_citologia_bethesda DEFAULT N'[]',
    flora_microbiana_id int NOT NULL,
    diagnostico nvarchar(max) NOT NULL,
    sugerencias nvarchar(max) NOT NULL,
    fecha_llenado date NOT NULL,
    hora_llenado time(0) NOT NULL,
    usuario_id int NOT NULL,
    finalizado bit NOT NULL CONSTRAINT DF_pat_citologia_finalizado DEFAULT 0,
    finalizado_por_nombre nvarchar(200) NULL,
    finalizado_por_cargo nvarchar(200) NULL,
    fecha_finalizacion date NULL,
    CONSTRAINT FK_pat_citologia_estudio FOREIGN KEY (estudio_codigo) REFERENCES dbo.estudios(codigo),
    CONSTRAINT FK_pat_citologia_flora FOREIGN KEY (flora_microbiana_id) REFERENCES dbo.tipos_flora(id),
    CONSTRAINT FK_pat_citologia_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(id)
);
GO
IF COL_LENGTH(N'dbo.resultados_citologia', N'finalizado_por_nombre') IS NULL
    ALTER TABLE dbo.resultados_citologia ADD finalizado_por_nombre nvarchar(200) NULL;
IF COL_LENGTH(N'dbo.resultados_citologia', N'finalizado_por_cargo') IS NULL
    ALTER TABLE dbo.resultados_citologia ADD finalizado_por_cargo nvarchar(200) NULL;
IF COL_LENGTH(N'dbo.resultados_citologia', N'fecha_finalizacion') IS NULL
    ALTER TABLE dbo.resultados_citologia ADD fecha_finalizacion date NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.resultados_citologia') AND name=N'IX_pat_citologia_usuario')
    CREATE INDEX IX_pat_citologia_usuario ON dbo.resultados_citologia(usuario_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.resultados_citologia') AND name=N'IX_pat_citologia_flora')
    CREATE INDEX IX_pat_citologia_flora ON dbo.resultados_citologia(flora_microbiana_id);
GO
