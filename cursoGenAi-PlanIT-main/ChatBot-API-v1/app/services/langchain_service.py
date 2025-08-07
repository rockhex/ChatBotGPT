from langchain.prompts import ChatPromptTemplate
# from langchain.schema import MessagesPlaceholder
from langchain.chains import LLMChain
# from langchain.chat_models import ChatOpenAI  # Suponiendo que estás usando OpenAI
from langchain.memory import ConversationBufferMemory
from langchain.schema import BaseOutputParser
from langchain_openai import ChatOpenAI
from typing import Dict, Any
from app.services.agents.base_agent import BaseAgent

class LanchainService():

    async def getInstruction(self,  agent: BaseAgent) -> str:

        with open('./app/services/agents/' + agent.layer + '/instruction.txt', 'r', encoding='utf-8') as file:
            instruction = file.read()

        return instruction


    async def chat(self, agent: BaseAgent, inputMessage: str, context: str) -> str:
        try:
            model = ChatOpenAI(
                model="gpt-4o",
                temperature=0.5,
            )
            print('estoy en chat !')
            print('AGENTE ' + agent.layer)
            prompt = ChatPromptTemplate([
                ("system", '{system}'),
                ("human", '{input}'),
            ])
            chain = prompt.pipe(model)

            inputSystem = await self.getInstruction(
                agent,
            )

            if(context == ""):
                response = chain.invoke({
                    'system':  inputSystem,
                    'input': inputMessage
                })
            else:
                response = chain.invoke({
                    'system':  inputSystem.replace("{Context}", context),
                    'input': inputMessage
                })

            return response.content
        except Exception as e:
            raise Exception('Internal Server Error') from e
