# Instrucciones de Instalación y Ejecución (Windows)

## Requisito previo importante

Windows suele tener un "python" falso de Microsoft Store.  
Necesitas una instalación real de Python.

### Opción recomendada (más limpia):

1. Ve a https://www.python.org/downloads/
2. Descarga **Python 3.11.x** o **3.12.x** (instalador de 64 bits)
3. **Importante**: Durante la instalación marca la casilla **"Add Python to PATH"**
4. Reinicia tu terminal / PowerShell después de instalar

### Verificar que tienes Python real

Abre PowerShell y ejecuta:

```powershell
python --version
```

Debería mostrar algo como `Python 3.11.9` o similar (no "0.0.0.0").

---

## Pasos para ejecutar DiagData (Fase 1)

```powershell
# 1. Ir a la carpeta del proyecto
cd D:\GrokProy

# 2. Crear entorno virtual
python -m venv .venv

# 3. Activar el entorno
.\.venv\Scripts\Activate.ps1

# 4. Instalar dependencias
pip install -r requirements.txt

# 5. Ejecutar la aplicación
streamlit run app/main.py
```

Una vez que abra el navegador, verás la interfaz.

---

## Cargar el dataset de demostración

En la aplicación hay un botón:
**"Generar y cargar dataset demo Chile (clientes)"**

El dataset se genera **100% en memoria** usando el generador sintético (no se lee ningún archivo grande del disco). Incluye:
- RUTs válidos chilenos (con dígito verificador correcto)
- Teléfonos +569
- Correos
- Nulos, duplicados, outliers y columnas problemáticas intencionales

Esto es más seguro y responsable para entornos corporativos.

---

## Generar el reporte HTML

Al final del flujo aparece el botón:
**"Generar Reporte HTML descargable"**

El archivo que genera es autocontenido (puedes enviarlo por correo o abrirlo sin internet).

---

## Notas de demo corporativa

- Todo queda en memoria
- No se guardan los archivos que subas
- No hay conexión a ninguna base de datos ni API externa
- El botón "Limpiar sesión y reiniciar" borra todo el estado

Esto lo hace mucho más defendible frente a áreas de cumplimiento y seguridad de la información.
