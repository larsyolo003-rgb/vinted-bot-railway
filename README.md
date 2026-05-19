# 📸 Vinted Vender Pro

Este bot de Telegram está diseñado para ayudarte a vender productos en Vinted de la manera más eficiente posible utilizando Inteligencia Artificial.

## 🚀 Funcionalidades

- **Identificación por IA**: Envía una foto y la IA (GPT-4o) identificará la marca, modelo, estado y color del producto.
- **Análisis de Mercado**: Busca automáticamente productos similares en Vinted para recomendarte el mejor precio de venta.
- **Generación de Descripciones**: Crea descripciones profesionales, persuasivas y optimizadas para SEO (hashtags) con un solo clic.

## 🛠️ Instalación

1. Clona el repositorio.
2. Crea un archivo `.env` con tus tokens:
   ```env
   TELEGRAM_BOT_TOKEN=tu_token_de_telegram
   OPENAI_API_KEY=tu_openai_api_key
   ```
3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecuta el bot:
   ```bash
   python bot.py
   ```

## 🎮 Cómo usar

1. Pulsa `/start` o el botón **📸 Vender Producto**.
2. Envía una foto clara de tu artículo.
3. (Opcional) Introduce el precio de compra original.
4. ¡Recibe tu informe completo con precios sugeridos y descripción lista para copiar y pegar!

---
*Nota: Este bot utiliza la API de OpenAI y técnicas de scraping para obtener datos en tiempo real de Vinted.*
