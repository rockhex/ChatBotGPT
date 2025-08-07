# from app.services.agents.base_agent import BaseAgent
# from app.services.langchain_service import LanchainService
# from typing import Optional
# import logging

# logger = logging.getLogger(__name__)

# class QuestionEvaluator(BaseAgent):
#     layer = 'question_evaluator'
    
#     DEFAULT_RESPONSE = "Disculpa, no estoy entrenado para responder este tipo de preguntas."
    
#     def __init__(self):
#         self.langchain_service = LanchainService()
#         self.out_of_scope_phrases = [
#             "no sé", "no tengo información", "no estoy seguro",
#             "no puedo responder", "no conozco", "no tengo datos",
#             "no está en mis conocimientos"
#         ]

#     async def generateResponse(self, input_text: str, layer: str = "") -> str:
       
#         try:
#             # Obtener respuesta directamente del chat
#             respuesta = await self.langchain_service.chat(self, input_text, "")
            
#             if await self.is_out_of_scope(respuesta):
#                 logger.info(f"Pregunta fuera de alcance: {input_text}")
#                 return self.DEFAULT_RESPONSE
                
#             return respuesta
            
#         except Exception as e:
#             logger.error(f"Error en generateResponse: {str(e)}")
#             return self.DEFAULT_RESPONSE

#     async def is_out_of_scope(self, response: Optional[str]) -> bool:
#         if not response or not isinstance(response, str):
#             return True
            
#         response_lower = response.lower()
#         return any(phrase in response_lower for phrase in self.out_of_scope_phrases)


from app.services.agents.base_agent import BaseAgent
from app.services.langchain_service import LanchainService
from typing import Optional
import logging
import re

logger = logging.getLogger(__name__)

class QuestionEvaluator(BaseAgent):
    layer = 'question_evaluator'
    
    def __init__(self):
        self.langchain_service = LanchainService()
        
        # Palabras clave para cada categoría
        self.category_keywords = {
            "furniture-questions": [
                "mueble", "sofá", "sillón", "mesa", "silla", "estantería",
                "diseño de interiores", "materiales", "color del mueble"
            ],
            "complaint-handler": [
                "queja", "reclamo", "problema con", "defectuoso", "roto",
                "mal estado", "no funciona", "devolución", "reembolso",
                "insatisfecho", "pedido no llegó", "error en mi", "no recibí",
                "estoy enojado", "urgente", "demora", "cancelar"
            ],
            "frecuent-questions": [
                "horario", "ubicación", "tiempo de entrega", "pago",
                "método de pago", "envío", "garantía", "devoluciones",
                "políticas", "contacto", "teléfono", "correo", "sucursal"
            ],
            "recommend-handler": [
                "recomineda" ,"barato" , "lujoso","moderno","estilo"
                "industrial", "accesorios", "acabados", "decoración",
                "pieza", "color", "tamaño", "material", "estilo", "diseno"
            ]



        }

    async def generateResponse(self, input_text: str, context: str = "") -> str:
        """Clasifica el mensaje y devuelve la categoría correspondiente"""
        try:
            input_lower = input_text.lower()
            
            # 1. Detección por palabras clave
            for category, keywords in self.category_keywords.items():
                if any(re.search(rf'\b{kw}\b', input_lower) for kw in keywords):
                    logger.info(f"Categoría detectada: {category} para: {input_text}")
                    return category
            
            # 2. Si no coincide, usar Langchain para clasificación
            prompt = f"""Clasifica esta pregunta del cliente:
            '{input_text}'
            
            Opciones:
            - furniture-questions (sobre productos muebleros)
            - complaint-handler (quejas/reclamos)
            - frecuent-questions (preguntas generales)
            - recommend-handler (recomendaciones)
            
            Devuelve SOLO la categoría correspondiente:"""
            
            category = await self.langchain_service.chat(self, prompt, "")
            
            # Limpieza de la respuesta
            clean_category = category.strip().lower()
            if clean_category in self.category_keywords:
                return clean_category
                
            logger.warning(f"No se pudo clasificar: {input_text}")
            return "frecuent-questions"  # Categoría por defecto
            
        except Exception as e:
            logger.error(f"Error en clasificación: {str(e)}")
            return "frecuent-questions"  # Fallback seguro