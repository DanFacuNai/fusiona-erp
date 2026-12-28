import os
import sqlite3
from pathlib import Path


def _data_directory():
    configured = os.environ.get("FUSIONA_LICENSE_MANAGER_DATA")
    if configured:
        return Path(configured)

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "FUSIONA" / "License Manager"
    return Path.home() / ".local" / "share" / "FUSIONA" / "License Manager"


DB_PATH = _data_directory() / "license_manager.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clientes_licencia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_comercio TEXT NOT NULL,
                razon_social TEXT,
                cuit TEXT,
                contacto TEXT,
                telefono TEXT,
                email TEXT,
                fecha_alta TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                activo INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS instalaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                installation_id TEXT NOT NULL UNIQUE,
                cliente_id INTEGER NOT NULL,
                nombre_equipo TEXT,
                sistema_operativo TEXT,
                version_fusiona TEXT,
                build_fusiona TEXT,
                fecha_activacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                estado TEXT NOT NULL DEFAULT 'ACTIVA',
                FOREIGN KEY(cliente_id) REFERENCES clientes_licencia(id)
            );

            CREATE TABLE IF NOT EXISTS licencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                license_id TEXT NOT NULL UNIQUE,
                installation_id TEXT NOT NULL,
                plan TEXT NOT NULL CHECK(plan IN ('GRATUITO', 'NEGOCIO', 'INTEGRAL')),
                estado TEXT NOT NULL CHECK(
                    estado IN (
                        'ACTIVA',
                        'PREAVISO',
                        'VENCIDA',
                        'SUSPENDIDA',
                        'TRANSFERIDA'
                    )
                ),
                vigencia_desde TEXT NOT NULL,
                vigencia_hasta TEXT NOT NULL,
                fecha_emision TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                emitida_por TEXT NOT NULL,
                observaciones TEXT,
                FOREIGN KEY(installation_id)
                    REFERENCES instalaciones(installation_id)
            );

            CREATE TABLE IF NOT EXISTS licencias_historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                license_id TEXT NOT NULL,
                evento TEXT NOT NULL CHECK(
                    evento IN (
                        'LICENCIA_CREADA',
                        'LICENCIA_RENOVADA',
                        'LICENCIA_TRANSFERIDA',
                        'LICENCIA_SUSPENDIDA',
                        'LICENCIA_VENCIDA'
                    )
                ),
                valor_anterior TEXT,
                valor_nuevo TEXT,
                usuario TEXT NOT NULL,
                fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                observacion TEXT,
                FOREIGN KEY(license_id) REFERENCES licencias(license_id)
            );

            CREATE INDEX IF NOT EXISTS idx_licencias_instalacion
                ON licencias(installation_id, id DESC);
            CREATE INDEX IF NOT EXISTS idx_licencias_vigencia
                ON licencias(estado, vigencia_hasta);
            CREATE INDEX IF NOT EXISTS idx_historial_license
                ON licencias_historial(license_id, fecha DESC);
            """
        )
