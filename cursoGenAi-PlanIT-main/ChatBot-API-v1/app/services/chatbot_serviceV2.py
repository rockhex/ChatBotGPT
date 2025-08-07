import json
import os
from dotenv import load_dotenv, find_dotenv
from langchain_openai import OpenAI, ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import DocArrayInMemorySearch
from langchain.prompts import ChatPromptTemplate
from langchain.schema.runnable import RunnableMap
from langchain.schema.output_parser import StrOutputParser
from app.models.chatbot import ChatRequest, ChatResponse, Furtinure
from app.services.agents.frecuent_questions.frecuent_question_agent import FrecuentQuestionAgent
from app.services.agents.furniture_questions.furniture_agent import FurnitureAgent
from app.services.agents.question_evaluator.question_evaluator_agent import QuestionEvaluator
from app.services.agents.complaint_reclaims.complaint_reclaims_agent import ComplaintReclaimAgent
from  app.services.agents.recomendations.recommendation_agent import RecommendationAgent
import openai

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
class ChatbotServiceV2:
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        openai.api_key = self.openai_api_key

        self.agents_dict = {
            "furniture-questions": FurnitureAgent(),
            "frecuent-questions": FrecuentQuestionAgent(),
            "question-evaluator": QuestionEvaluator(),
            "complaint-handler": ComplaintReclaimAgent(),
            "recommend-handler": RecommendationAgent(),


        }   

    async def get_response(self, request: ChatRequest) -> ChatResponse:
        try:
            # 1. Verificar que el question-evaluator exista
            evaluator = self.agents_dict.get("question-evaluator")
            if evaluator is None:
                raise ValueError("Question evaluator no está configurado")
            
            # 2. Obtener evaluación inicial
            responseQuestionEvaluator = await evaluator.generateResponse(request.message, "")
            print(f'Evaluación inicial: {responseQuestionEvaluator}')  # Debug
            
            # 3. Determinar la capa (layer)
            layer = None
            if responseQuestionEvaluator == "furniture-questions":
                layer = "furniture-questions"
            elif responseQuestionEvaluator == "frecuent-questions":
                layer = "frecuent-questions"
            elif responseQuestionEvaluator == "complaint-handler":
                layer = "complaint-handler"

            elif responseQuestionEvaluator == "recommend-handler":
                layer = "recommend-handler" 
            
            print(f'Capa determinada: {layer}')  # Debug
            
            # 4. Si no se determinó capa, usar respuesta del evaluador directamente
            if layer is None:
                return ChatResponse(
                    chat_id=request.chat_id,
                    response=evaluator.DEFAULT_RESPONSE
                )
            
            # 5. Obtener agente especializado
            agent = self.agents_dict.get(layer)
            if agent is None:
                print(f'Advertencia: No hay agente para la capa {layer}')
                return ChatResponse(
                    chat_id=request.chat_id,
                    response=responseQuestionEvaluator or "No tengo información sobre este tema"
                )
            
            # 6. Obtener respuesta final
            final_response = await agent.generateResponse(request.message)
            return ChatResponse(
                chat_id=request.chat_id,
                response=final_response or "No obtuve una respuesta válida"
            )
            
        except Exception as e:
            print(f'Error en get_response: {str(e)}')  # Debug
            return ChatResponse(
                chat_id=request.chat_id,
                response="Ocurrió un error al procesar tu pregunta"
            )
            
    
    def uploadDatabase(self, layer:str) -> str:
        if(layer == "furniture-questions"):
            file_path = "./app/services/data/furniture_data.json"
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
        if(layer == "frecuent-questions"):
            file_path = "./app/services/data/store-information.txt"
            with open(file_path, "r", encoding="utf-8") as file:
                data = file.read()

        if(layer == "complaint-handler"):
            file_path = "./app/services/data/quejas.json"
            with open(file_path, "r", encoding="utf-8") as file:
                data = file.read()

        if(layer == "recommend-handler"):
            file_path = "./app/services/data/recomendation.json"
            with open(file_path, "r", encoding="utf-8") as file:
                data = file.read()


        # Imprime el contenido del JSON en la terminal
        # print("Contenido del JSON:")
        # for item in data:
        #     print(f"Nombre del Producto: {item['productName']}")
        #     print(f"Precio: {item['price']}")
        #     print(f"Descripción: {item['description']}")
        #     print("-" * 40)  # Separador entre productos
        return self.agents_dict.get(layer,None).uploadDatabase(data)
    

        

