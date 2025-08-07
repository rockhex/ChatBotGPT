import json
import random
from langchain_text_splitters import CharacterTextSplitter
from app.services.agents.base_agent import BaseAgent
from chromadb import Client
from chromadb.config import Settings
from langchain_community.embeddings import OpenAIEmbeddings
from langchain.schema import Document
from typing import List, Union
from app.services.langchain_service import LanchainService 
import os

class RecommendationAgent(BaseAgent):
    layer = 'recommend-handler'
    collection_name = 'recommendation-collection'

    def __init__(self):
        self.chroma_client = Client(Settings(
            chroma_server_host="localhost",
            chroma_server_http_port="8000"
        ))
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name
        )
        self.langchain_service = LanchainService()
        self.text_splitter = CharacterTextSplitter(
            separator="\n",
            chunk_size=300,
            chunk_overlap=50
        )

    def generateResponse(self, input_text: str) -> str:
        """Genera respuestas basadas en recomendaciones similares"""
        context = self.searchBySimilarity(input_text)
        concatenated_docs = "\n".join(
            doc for sublist in context['documents'] 
            for doc in sublist
        )
        
        prompt = f"""
        Eres un asistente especializado en recomendaciones de decoración y muebles.
        Basado en estas recomendaciones existentes:
        {concatenated_docs}
        
        Responde esta consulta del cliente:
        {input_text}
        
        Proporciona sugerencias específicas y consejos prácticos.
        """
        
        return self.langchain_service.chat(self, prompt, "")

    def uploadDatabase(self, new_data: Union[str, List[dict]]) -> str:
        """Carga recomendaciones en la base vectorial"""
        if isinstance(new_data, str):
            try:
                new_data = json.loads(new_data)
            except json.JSONDecodeError:
                return "Error: Formato JSON inválido"
        
        return self.uploadDatabaseWithChunks(new_data)

    def uploadDatabaseWithChunks(self, new_data: List[dict]) -> str:
        """Procesa recomendaciones dividiéndolas en chunks"""
        documents = []
        
        for recommendation in new_data:
            # Construir contenido estructurado
            products_text = "\n".join(
                f"- {p['name']} (${p['price']}): {p['description']}"
                for p in recommendation['products']
            )
            
            full_content = f"""
            RECOMENDACIÓN {recommendation['id']}
            Categoría: {recommendation['category']}
            Estilo: {recommendation['style']}
            Presupuesto: {recommendation['budget_range']}
            
            Productos recomendados:
            {products_text}
            
            Consejos de diseño: {recommendation.get('tips', 'N/A')}
            Paleta de colores: {', '.join(recommendation.get('color_palette', []))}
            """
            
            # Dividir en chunks
            chunks = self.text_splitter.split_text(full_content)
            for i, chunk in enumerate(chunks):
                documents.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "rec_id": recommendation['id'],
                            "chunk_num": i,
                            "category": recommendation['category'],
                            "style": recommendation['style']
                        }
                    )
                )
        
        # Insertar en ChromaDB
        self.collection.add(
            ids=[f"{doc.metadata['rec_id']}-{doc.metadata['chunk_num']}" for doc in documents],
            documents=[doc.page_content for doc in documents],
            metadatas=[doc.metadata for doc in documents]
        )
        
        return f"Se cargaron {len(documents)} chunks de {len(new_data)} recomendaciones"

    def uploadDatabaseWithoutChunks(self, new_data: List[dict]) -> str:
        """Carga recomendaciones sin dividir en chunks"""
        documents = []
        
        for recommendation in new_data:
            products_text = "\n".join(
                f"- {p['name']} (${p['price']}): {p['description']}"
                for p in recommendation['products']
            )
            
            full_content = f"""
            RECOMENDACIÓN COMPLETA {recommendation['id']}
            Categoría: {recommendation['category']}
            Estilo: {recommendation['style']}
            Presupuesto: {recommendation['budget_range']}
            
            Productos:
            {products_text}
            
            Consejos: {recommendation.get('tips', 'N/A')}
            Colores: {', '.join(recommendation.get('color_palette', []))}
            """
            
            documents.append(
                Document(
                    page_content=full_content,
                    metadata={
                        "rec_id": recommendation['id'],
                        "category": recommendation['category'],
                        "style": recommendation['style']
                    }
                )
            )
        
        self.collection.add(
            ids=[f"full-{doc.metadata['rec_id']}" for doc in documents],
            documents=[doc.page_content for doc in documents],
            metadatas=[doc.metadata for doc in documents]
        )
        
        return f"Se cargaron {len(documents)} recomendaciones completas"

    def searchBySimilarity(self, query: str, n_results: int = 3) -> dict:
        """Busca recomendaciones similares"""
        return self.collection.query(
            query_texts=[query],
            n_results=n_results
        )