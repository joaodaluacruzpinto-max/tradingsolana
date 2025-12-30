import os
import time
import telebot
import ccxt
import pandas as pd
import pandas_ta as ta
import sqlite3
import logging
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from dotenv import load_dotenv
from threading import Thread
from datetime import datetime, timedelta

**# 1. CONFIGURACIÓN INICIAL**
load_dotenv()
TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
bot = telebot.TeleBot(TOKEN)

logging.basicConfig(filename='bot_trading.log', level=logging.INFO, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

**# 2. MOTOR ANALÍTICO DE ELLIOTT (V3 - find_peaks)**
class ElliottWaveAnalyzer:
    def __init__(self, distance=10, prominence=0.3):
        self.distance = distance
        self.prominence = prominence

    def detectar_ondas(self, df):
        highs = df['high'].values
        lows = df['low'].values
        
        **# Encontrar Picos y Valles con SciPy**
        idx_picos, _ = find_peaks(highs, distance=self.distance, prominence=self.prominence)
        idx_valles, _ = find_peaks(-lows, distance=self.distance, prominence=self.prominence)
        
        if len(idx_valles) < 2 or len(idx_picos) < 1: return None
        
        **# Buscamos la estructura: Valle (0) -> Pico (1) -> Precio Actual (2)**
        p0_idx = idx_valles[-1]
        p1_idx = idx_picos[-1]
        
        **# Validar que el valle p0 ocurrió ANTES que el pico p1 (Tendencia alcista)**
        if p0_idx >= p1_idx:
            if len(idx_valles) > 1: p0_idx = idx_valles[-2]
            else: return None

        p0 = lows[p0_idx]  **# Inicio Onda 1**
        p1 = highs[p1_idx] **# Fin Onda 1**
        precio_actual = df['close'].iloc[-1]
        
        distancia_o1 = p1 - p0
        if distancia_o1 <= 0: return None

        **# CÁLCULO CORRECTO DEL RETROCESO (Desde p0 hacia p1)**
        **# Si precio está en p1, retroceso es 0%. Si está en p0, es 100%.**
        retroceso = (p1 - precio_actual) / distancia_o1
        
        **# REGLAS FILTRADAS:**
        **# 1. Precio no debe romper el inicio de la onda (p0)**
        **# 2. Zona de Oro: 0.5 a 0.786**
        if 0.45 <= retroceso <= 0.85 and precio_actual > p0:
            return {
                'tipo': 'COMPRA (ONDA 3 POTENCIAL)',
                'fibo': retroceso,
                'p0': p0, 'p1': p1,
                'tp': p1 + (distancia_o1 * 1.618),
                'sl': p0 - (distancia_o1 * 0.1) **# SL técnico: 10% de la O1 debajo de p0**
            }
        return None

**# 3. CLASE DEL BOT CON SCANNER INFINITO**
class GeminiTradingBot:
    def __init__(self):
        self.exchange = ccxt.binance()
        self.simbolo = 'BTC/USDT'
        self.temporalidad = '15m'
        self.analyzer = ElliottWaveAnalyzer()
        self.ultimo_analisis = {}

    def ejecutar_analisis(self, forzar=False):
        try:
            ohlcv = self.exchange.fetch_ohlcv(self.simbolo, self.temporalidad, limit=200)
            df = pd.DataFrame(ohlcv, columns=['ts', 'open', 'high', 'low', 'close', 'vol'])
            df['ts'] = pd.to_datetime(df['ts'], unit='ms')
            
            df.ta.adx(append=True)
            df.ta.bbands(append=True)
            
            onda = self.analyzer.detectar_ondas(df)
            adx = df['ADX_14'].iloc[-1]
            precio = df['close'].iloc[-1]
            
            if onda and adx > 22:
                self.ultimo_analisis = {
                    'par': self.simbolo, 'tipo': onda['tipo'], 
                    'entrada': precio, 'sl': onda['sl'], 'tp': onda['tp']
                }
                
                **# Generar Gráfico**
                fig, ax = plt.subplots(figsize=(10, 5))
                plt.style.use('dark_background')
                ax.plot(df['ts'].tail(50), df['close'].tail(50), color='cyan')
                ax.axhline(y=onda['p1'], color='yellow', linestyle='--', label='Fin O1')
                ax.axhline(y=onda['p0'], color='white', linestyle='--', label='Inicio O1')
                ax.fill_between(df['ts'].tail(50), onda['p0'], onda['p1'], color='green', alpha=0.1)
                plt.title(f"Elliott Wave V3: {self.simbolo}")
                
                path = "chart.png"
                fig.savefig(path)
                plt.close(fig)
                
                with open(path, 'rb') as f:
                    bot.send_photo(CHAT_ID, f, caption=f"🌊 **SEÑAL ONDA 3**\nRet: `{onda['fibo']:.2f}`\nADX: `{adx:.1f}`\nTP: `{onda['tp']:.2f}`\nSL: `{onda['sl']:.2f}`\n/track para seguir.")
                os.remove(path)
            elif forzar:
                bot.send_message(CHAT_ID, f"🔎 Analizando {self.simbolo}... Sin confluencia.")
                
        except Exception as e:
            logging.error(f"Error en ejecución: {e}")

**# 4. BUCLE PRINCIPAL Y COMANDOS**
bot_engine = GeminiTradingBot()

def scanner_loop():
    while True:
        bot_engine.ejecutar_analisis()
        time.sleep(900) **# 15 minutos**

if __name__ == "__main__":
    **# Iniciar Scanner en Hilo Secundario**
    Thread(target=scanner_loop, daemon=True).start()
    
    print("🚀 Scanner Elliott V3 Activo (find_peaks).")
    bot.infinity_polling()
