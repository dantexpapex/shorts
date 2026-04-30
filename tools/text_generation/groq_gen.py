import json
import os
from typing import Any, Type, TypeVar

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel

from tools.common.base_model import BaseModelTool
from tools.common.messenger import Messenger

load_dotenv()

T = TypeVar("T", bound=BaseModel)

class GroqTextGenerator(BaseModelTool):
    text_model: str = "llama-3.3-70b-versatile"
    _client: Groq = None

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not defined in the environment. Please get one at console.groq.com")
        self._client = Groq(api_key=api_key)

    def generate_text(self, prompt: str, schema: Type[T]) -> T:
        """
        Generates content with Groq and parses it into a Pydantic model.
        """
        Messenger.info(f"Groq ({self.text_model}) is thinking...")
        
        schema_dict = schema.model_json_schema()
        system_prompt = (
            "You are an expert content creator. "
            "You must output ONLY valid JSON that strictly matches the following schema:\n"
            f"{json.dumps(schema_dict, indent=2)}\n"
            "Do not include any markdown formatting like ```json or any other text outside the JSON object."
        )

        response = self._client.chat.completions.create(
            model=self.text_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("No hay respuesta de Groq")

        usage = response.usage
        if usage:
            Messenger.usage(
                model=self.text_model,
                prompt=usage.prompt_tokens,
                thoughts=0,
                output=usage.completion_tokens,
                total=usage.total_tokens
            )

        return schema.model_validate_json(content)
