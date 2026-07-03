import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

_llm = ChatGroq(
    model="openai/gpt-oss-120b", 
)

class LLMWrapper:
    def invoke(self, *args, **kwargs):
        try:
            return _llm.invoke(*args, **kwargs)
        except Exception as e:
            # specifically catch KeyError which may indicate the LLM is under load, or generic exceptions
            if isinstance(e, KeyError) or "load" in str(e).lower() or "rate" in str(e).lower():
                raise Exception("The LLM is under load. Please try again later.")
            raise Exception("The LLM is under load. Please try again later.")

llm = LLMWrapper()
