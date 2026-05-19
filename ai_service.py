"""
AI Service - Generazione di descrizioni e prezzi consigliati per Vinted
========================================================================
Genera descrizioni professionali premium tramite visione IA di OpenAI (GPT-4o)
e calcola prezzi di rivendita fruttuosi incrociandoli con dati reali di Vinted.
"""

import os
import logging
import json
import base64
from openai import OpenAI
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class AIService:
    """Servicio de IA para generar descripciones de productos Vinted."""

    def __init__(self):
        # Forzar el uso de la API oficial de OpenAI e ignorar redirecciones locales a Ollama
        api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.openai.com/v1"
        )
        self.model = "gpt-4o"

    def analyze_product_image(self, image_path: str) -> Dict[str, Any]:
        """
        Analizza una immagine di prodotto mediante visione IA (gpt-4o) per Vinted Italia.
        Extrae Marca, Modello, Condizione, Colore, Taglia stimata e Keywords di ricerca.
        """
        try:
            # Codificar imagen a base64
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "Analizza questa immagine di un prodotto per essere venduto su Vinted Italia.\n"
                                    "IMPORTANTE: Se nella foto compaiono persone o volti, IGNORALI COMPLETAMENTE. Non identificare né descrivere in alcun modo le persone. Concentrati esclusivamente sull'indumento o sull'articolo in vendita.\n\n"
                                    "Identifica:\n"
                                    "- Brand (marca)\n"
                                    "- Modello esatto o tipo di articolo (es. Felpa con cappuccio, Sneakers Air Force 1, ecc.)\n"
                                    "- Condizione stimata (Nuovo con etichetta, Come nuovo, Ottime condizioni, Buone condizioni)\n"
                                    "- Colore principale\n"
                                    "- Taglia stimata (se leggibile o stima indicativa, altrimenti 'Non specificata')\n"
                                    "- Keywords di ricerca: una lista di 3-4 parole chiave precise in italiano per cercare prodotti uguali o simili su Vinted (es. ['nike', 'air force', 'bianche']).\n\n"
                                    "Rispondi STRETTAMENTE in formato JSON con le seguenti chiavi in inglese per compatibilità di codice:\n"
                                    "brand, model, condition, color, estimated_size, keywords."
                                )
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                response_format={ "type": "json_object" }
            )

            message = response.choices[0].message
            content = message.content
            
            if not content:
                logger.error("❌ ERRORE CRITICO: Il contenuto della risposta di OpenAI è vuoto (None o stringa vuota).")
                logger.error(f"Refusal del modello: {getattr(message, 'refusal', 'Nessuno')}")
                logger.error(f"Response intera: {response}")
                return {}
                
            result = json.loads(content)
            return {
                'brand': result.get('brand', 'Senza marca'),
                'model': result.get('model', 'Articolo'),
                'condition': result.get('condition', 'Buone condizioni'),
                'color': result.get('color', 'Vari'),
                'estimated_size': result.get('estimated_size', 'Unica'),
                'keywords': result.get('keywords', [result.get('model', 'articolo')])
            }

        except Exception as e:
            logger.error(f"Error en análisis de imagen AI: {e}")
            return {}

    def generate_description_and_profit(self, product_info: Dict[str, Any], market_prices: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Genera una descrizione accattivante ultra-professionale e calcola un prezzo di vendita consigliato
        per massimizzare il profitto basato sul costo di acquisto e i prezzi di mercato reali su Vinted.
        Retorna un dizionario con:
        - descripcion: str (la descrizione in italiano)
        - precio_sugerito: float (il prezzo consigliato di vendita)
        - consejo: str (un breve consiglio strategico sul margine)
        """
        precio_compra = product_info.get('precio_compra')
        
        prompt = (
            "Sei un copywriter professionista ed esperto di marketing specializzato in vendite su Vinted Italia.\n"
            "Il tuo compito è scrivere una descrizione per un annuncio che sia ESTREMAMENTE PROFESSIONALE, "
            "ordinata, pulita e irresistibile per i compratori. Deve trasmettere l'immagine di un venditore serio, premium ed affidabile.\n\n"
            "Inoltre, consiglia un prezzo di vendita per questo prodotto affinché il venditore "
            "GUADAGNI SEMPRE dopo aver coperto il costo di acquisto. Per fare ciò, considera attentamente i dati reali di mercato "
            "e il costo del venditore.\n\n"
            "Dati del prodotto:\n"
            f"- Categoria: {product_info.get('categoria', 'Abbigliamento')}\n"
            f"- Marca: {product_info.get('marca', 'Senza marca')}\n"
            f"- Modello: {product_info.get('model', 'Articolo')}\n"
            f"- Colore: {product_info.get('color', 'Vari')}\n"
            f"- Taglia: {product_info.get('talla', 'Unica')}\n"
            f"- Condizione: {product_info.get('condicion', 'Buone condizioni')}\n"
        )
        
        if precio_compra is not None:
            prompt += f"- Costo di acquisto pagato dal venditore: {precio_compra}€\n"
        else:
            prompt += "- Costo di acquisto pagato dal venditore: Sconosciuto\n"

        if market_prices:
            prompt += (
                "\nAnalisi dei Prezzi Reali su Vinted Italia per prodotti simili:\n"
                f"- Prezzo Minimo sul mercato: {market_prices.get('min_price')}€\n"
                f"- Prezzo Massimo sul mercato: {market_prices.get('max_price')}€\n"
                f"- Prezzo Medio sul mercato: {market_prices.get('avg_price')}€\n"
                f"- Prezzo Mediano (punto di equilibrio): {market_prices.get('median_price')}€\n"
                "Usa questi dati reali per consigliare un prezzo che sia competitivo ma che massimizzi il profitto del venditore. "
                "Il prezzo consigliato deve essere ragionevole rispetto alla media di mercato ma garantire guadagno se c'è un costo noto."
            )
        else:
            prompt += "\n(Non ci sono dati di scraping reali disponibili, stima un prezzo di mercato equilibrato per il brand/condizione)"

        prompt += (
            "\n\nDevi rispondere STRETTAMENTE in formato JSON con le seguenti chiavi precise:\n"
            "1. 'precio_sugerito': Un numero decimale o intero che rappresenta il prezzo a cui consigli di metterlo in vendita su Vinted.\n"
            "2. 'consiglio': Un breve consiglio strategico (massimo 2 frasi in italiano) che spieghi perché hai scelto questo prezzo rispetto alla media del mercato reale e come gestire le trattative mantenendo sempre il profitto.\n"
            "3. 'descripcion': Una descrizione di annuncio premium che deve seguire ESATTAMENTE questa struttura professionale:\n\n"
            "   [TITOLO ACCATTIVANTE CON EMOJI IN MAIUSCOLO]\n\n"
            "   ✨ **DESCRIZIONE:**\n"
            "   (Scrivi 2-3 righe fluide e persuasive che valorizzino il capo/articolo, descrivendone il tessuto morbido o resistente, lo stile, la vestibilità e come abbinarlo per occasioni casual o eleganti. Sottolinea quanto sia perfetto per la stagione).\n\n"
            "   📏 **SCHEDA TECNICA:**\n"
            "   • **Brand:** [Nome Marca]\n"
            "   • **Taglia:** [Taglia]\n"
            "   • **Condizione:** [Condizione] (Se è 'Come nuovo' o 'Nuovo con etichetta', sottolinea che è immacolato, senza difetti né segni di usura. Se ha piccoli dettagli, descrivili in modo onesto e professionale).\n\n"
            "   📦 **SPEDIZIONE E SERVIZI:**\n"
            "   • ⚡ Spedizione super rapida (in 24/48 ore lavorative)\n"
            "   • 🧼 Capo lavato, igienizzato e pronto da indossare\n"
            "   • 🎁 Imballaggio super curato per proteggere l'articolo\n\n"
            "   💬 *Resto a completa disposizione per qualsiasi informazione, misura o foto aggiuntiva. Rispondo subito!*\n\n"
            "   [3-5 Hashtags pertinenti e di tendenza in Italia per questa marca/categoria]\n\n"
            "Rispondi SOLO con l'oggetto JSON valido."
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.75,
                max_tokens=700,
            )
            
            result = json.loads(response.choices[0].message.content.strip())
            return {
                'descripcion': result.get('descripcion', 'Errore nella generazione dell\'annuncio.'),
                'precio_sugerito': float(result.get('precio_sugerito', 0.0)),
                'consejo': result.get('consiglio', 'Nessun consiglio disponibile al momento.')
            }
        except Exception as e:
            logger.error(f"Error generando descripción AI: {e}")
            # Fallback en caso de error
            costo = precio_compra if precio_compra is not None else 10.0
            precio_sug = round(costo * 1.5, 2)
            return {
                'descripcion': (
                    f"✨ **BELLISSIMO ARTICOLO {product_info.get('marca').upper()}** ✨\n\n"
                    f"✨ **DESCRIZIONE:**\n"
                    f"Splendido articolo di ottima qualità, perfetto per arricchire il tuo guardaroba con stile ed eleganza. Tessuto molto confortevole e vestibilità eccellente.\n\n"
                    f"📏 **SCHEDA TECNICA:**\n"
                    f"• **Brand:** {product_info.get('marca')}\n"
                    f"• **Taglia:** {product_info.get('talla')}\n"
                    f"• **Condizione:** {product_info.get('condicion')}\n\n"
                    f"📦 **SPEDIZIONE E SERVIZI:**\n"
                    f"• ⚡ Spedizione super rapida (in 24/48 ore lavorative)\n"
                    f"• 🧼 Capo lavato, igienizzato e pronto da indossare\n"
                    f"• 🎁 Imballaggio super curato per proteggere l'articolo\n\n"
                    f"💬 *Resto a disposizione per qualsiasi dubbio o foto aggiuntiva!*\n\n"
                    f"#vinted #{product_info.get('marca').lower()} #secondhand"
                ),
                'precio_sugerito': precio_sug,
                'consejo': "Prezzo consigliato calcolato con margine di sicurezza standard per assicurare il tuo guadagno."
            }

    def generate_description(self, product_info: Dict[str, Any]) -> str:
        """Mantenuto per retrocompatibilità"""
        res = self.generate_description_and_profit(product_info)
        return res['descripcion']


ai_service = AIService()
