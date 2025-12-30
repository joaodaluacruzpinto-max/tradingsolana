# 🌊 Elliott Wave Trading Bot V3

Bot de Telegram para análisis técnico automático basado en **Ondas de Elliott**, **Fibonacci** y **ADX**. Diseñado para ejecutarse en **Termux**.

## 🚀 Características
- **Detección de Pivotes:** Usa `SciPy` para encontrar fractales reales.
- **Análisis de Onda 2:** Calcula retrocesos Fibonacci automáticos (0.5 - 0.786).
- **Scanner 24/7:** Monitorea el mercado cada 15 minutos.
- **Gráficos Automáticos:** Envía capturas técnicas directamente a Telegram.

## 🛠️ Instalación en Termux
1. Instalar dependencias del sistema:
   `pkg install python python-numpy python-pandas scipy matplotlib`
2. Instalar librerías de Python:
   `pip install -r requirements.txt`
3. Crear el archivo `.env` con tus API Keys.
4. Ejecutar: `python main.py`

## 🛡️ Seguridad
Este bot utiliza un archivo `.env` para proteger las credenciales. **Nunca** compartas tu archivo `.env`.
