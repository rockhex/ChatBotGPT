from chromadb import Client
from app.services.agents.base_agent import BaseAgent
from chromadb.config import Settings
from langchain_community.embeddings import OpenAIEmbeddings
from langchain.schema import Document
from typing import List, Union, Dict, Any
from datetime import datetime
import re
import logging
from app.services.langchain_service import LanchainService  # Añade esta línea


logger = logging.getLogger(__name__)

class ComplaintReclaimAgent(BaseAgent):
    layer = 'complaint_handler'
    collection_name = 'complaint-handler-collection'

    def __init__(self):
        self.chroma_client = Client(Settings(chroma_server_host="localhost", chroma_server_http_port="8000"))
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name
        )
        self.langchain_service = LanchainService()
        
        # Plantillas de respuestas
        self.RESPONSE_TEMPLATES = {
            'product': "Lamentamos el problema con tu {item}. Hemos registrado tu queja (ID: {id}) y nuestro equipo te contactará en 24 horas.",
            'service': "Pedimos disculpas por la mala experiencia con nuestro servicio. Hemos escalado tu caso (ID: {id}) al departamento correspondiente.",
            'delivery': "Entendemos la frustración por el retraso en tu entrega. Estamos investigando el caso (ID: {id}) y te actualizaremos pronto.",
            'urgent': "🚨 Hemos marcado tu queja sobre {topic} como URGENTE (ID: {id}). Recibirás una respuesta en menos de 1 hora.",
            'default': "Gracias por reportar este problema. Hemos registrado tu queja (ID: {id}) para mejorar nuestros servicios."
        }

    async def generateResponse(self, input_text: str) -> str:
        """Procesa quejas y devuelve respuestas estructuradas"""
        try:
            # 1. Buscar contexto similar en la base vectorial
            context = self.searchBySimilarity(input_text)
            similar_complaints = "\n".join([doc for sublist in context['documents'] for doc in sublist])
            
            # 2. Clasificar la queja
            complaint_data = self._classify_complaint(input_text, similar_complaints)
            
            # 3. Generar respuesta
            response = self._generate_response(complaint_data)
            
            # 4. Registrar en base vectorial (opcional)
            self._store_complaint(input_text, complaint_data)
            
            return response
            
        except Exception as e:
            logger.error(f"Error procesando queja: {str(e)}")
            return "Disculpa, estamos teniendo problemas técnicos. Por favor intenta nuevamente."

    def _classify_complaint(self, text: str, context: str) -> Dict[str, Any]:
        """Clasifica la queja y determina urgencia"""
        cleaned_text = re.sub(r'[^\w\sáéíóúñ]', '', text.lower())
        
        # Detección de categoría
        categories = {
            'product': ['roto', 'defectuoso', 'dañado', 'mal estado', 'falla'],
            'service': ['mal servicio', 'grosero', 'impaciente', 'no ayudó'],
            'delivery': ['entrega tardía', 'no llegó', 'retraso', 'fecha incumplida']
        }
        
        category = next(
            (cat for cat, keywords in categories.items() if any(kw in cleaned_text for kw in keywords)),
            'general'
        )
        
        # Detección de urgencia
        is_urgent = any(word in cleaned_text for word in ['urgente', 'inmediato', 'ahora', 'grave'])
        
        return {
            'text': text,
            'category': category,
            'urgent': is_urgent,
            'context': context
        }

    def _generate_response(self, complaint_data: Dict) -> str:
        """Genera respuesta basada en el tipo de queja"""
        template_type = 'urgent' if complaint_data['urgent'] else complaint_data['category']
        complaint_id = f"CMP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        return self.RESPONSE_TEMPLATES.get(template_type, self.RESPONSE_TEMPLATES['default']).format(
            item=complaint_data['category'],
            topic=complaint_data['category'],
            id=complaint_id
        )

    def uploadDatabase(self, new_data: Union[str, List[str]]) -> str:
        """Carga ejemplos históricos de quejas resueltas"""
        if isinstance(new_data, str):
            documents = [Document(page_content=new_data, metadata={"type": "complaint_example"})]
        else:
            documents = [Document(page_content=comp, metadata={"type": "complaint_example"}) for comp in new_data]
        
        self.collection.add(
            ids=[str(i) for i in range(len(documents))],
            documents=[doc.page_content for doc in documents],
            metadatas=[doc.metadata for doc in documents]
        )
        return f"Se cargaron {len(documents)} casos de quejas resueltas."

    def searchBySimilarity(self, query: str) -> Dict:
        """Busca quejas similares en la base vectorial"""
        return self.collection.query(
            query_texts=[query],
            n_results=3
        )

    def _store_complaint(self, text: str, metadata: Dict):
        """Almacena la queja en la base vectorial"""
        self.collection.add(
            ids=[f"complaint-{datetime.now().timestamp()}"],
            documents=[text],
            metadatas=[metadata]
        )