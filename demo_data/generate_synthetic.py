"""
Generador de datasets sintéticos para modo demo.

Incluye problemas intencionales (nulos, duplicados, RUTs, columnas constantes, etc.)
para que la herramienta demuestre valor real en la Fase 1.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np


def generar_rut_valido() -> str:
    """Genera un RUT chileno válido."""
    body = random.randint(1000000, 25000000)
    # Cálculo dígito verificador
    s = 0
    m = 2
    for d in reversed(str(body)):
        s += int(d) * m
        m = m + 1 if m < 7 else 2
    dv = 11 - (s % 11)
    if dv == 11:
        dv = 0
    elif dv == 10:
        dv = "K"
    return f"{body:,}-{dv}".replace(",", ".")


def generar_telefono() -> str:
    return f"+569{random.randint(10000000, 99999999)}"


def generar_dataset_demo(n_rows: int = 4500, seed: int = 42) -> pd.DataFrame:
    random.seed(seed)
    np.random.seed(seed)

    data = []

    for i in range(n_rows):
        # Algunas columnas con problemas intencionales
        row = {
            "fecha": (datetime(2023, 1, 1) + timedelta(days=random.randint(0, 720))).date(),
            "rut_cliente": generar_rut_valido() if random.random() > 0.03 else None,
            "nombre_cliente": random.choice([
                "Juan Pérez", "María González", "Carlos Rodríguez", "Ana López",
                "Pedro Martínez", "Laura Sánchez", "Diego Torres", "Camila Vargas"
            ]) if random.random() > 0.08 else None,
            "telefono": generar_telefono() if random.random() > 0.12 else None,
            "email": f"cliente{random.randint(1000,99999)}@mail{random.choice(['.cl','.com'])}" if random.random() > 0.15 else None,
            "monto_compra": round(max(1500, np.random.lognormal(10.2, 0.9)), 0),
            "nro_compras_ult_12m": max(0, int(np.random.normal(7, 4.5))),
            "score_riesgo": round(np.random.beta(2.2, 4.5) * 1000, 0),
            "region": random.choice(["Metropolitana", "Valparaíso", "Biobío", "Antofagasta", "Los Lagos", "Araucanía"]),
            "canal": random.choice(["Web", "App", "Sucursal", "Call Center"]),
            "estado_civil": random.choice(["Casado", "Soltero", "Divorciado", "Viudo", "Conviviente"]),
            "ingreso_declarado": round(max(380000, np.random.lognormal(13.8, 0.55)), -3),
            "tiene_deuda": random.choice([0, 1, 1, 1, 0]),
            "antiguedad_meses": max(1, int(np.random.gamma(18, 4))),
        }

        # Problemas intencionales
        if random.random() < 0.004:
            row["rut_cliente"] = "12.345.678-9"  # RUT repetido muchas veces (constante parcial)
        
        if random.random() < 0.18:
            row["ingreso_declarado"] = None  # nulos en ingreso

        if random.random() < 0.06:
            row["monto_compra"] = row["monto_compra"] * 18  # outliers

        data.append(row)

    df = pd.DataFrame(data)

    # Agregar duplicados exactos (5%)
    dup_sample = df.sample(frac=0.05, random_state=seed)
    df = pd.concat([df, dup_sample], ignore_index=True)

    # Columna casi vacía
    df["notas_internas"] = np.where(np.random.rand(len(df)) < 0.04, "revisar", None)

    # Columna constante (para penalizar calidad)
    df["origen_carga"] = "sistema_principal_v4"

    # Columna de ID obvia
    df["id_transaccion"] = [f"TXN-{str(i).zfill(7)}" for i in range(len(df))]

    # Reordenar columnas
    cols = ["id_transaccion", "fecha", "rut_cliente", "nombre_cliente", "telefono", "email",
            "monto_compra", "nro_compras_ult_12m", "score_riesgo", "region", "canal",
            "estado_civil", "ingreso_declarado", "tiene_deuda", "antiguedad_meses",
            "notas_internas", "origen_carga"]
    df = df[cols]

    return df


if __name__ == "__main__":
    """
    Uso: python -m demo_data.generate_synthetic
    Genera un CSV grande para pruebas locales (no para commitear).
    """
    out_dir = Path(__file__).parent
    df = generar_dataset_demo(n_rows=3500)
    
    output_file = out_dir / "clientes_demo_chile_large.csv"
    df.to_csv(output_file, index=False, encoding="utf-8")
    
    print(f"Dataset sintético generado: {output_file}")
    print(f"Filas: {len(df)} | Columnas: {len(df.columns)}")
    print("Este archivo es grande y NO debe commitearse.")
