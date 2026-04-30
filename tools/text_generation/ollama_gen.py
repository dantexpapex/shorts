from typing import Any, Type, TypeVar

from pydantic import BaseModel
import ollama

from tools.common.base_model import BaseModelTool
from tools.common.messenger import Messenger

T = TypeVar("T", bound=BaseModel)


class OllamaTextGenerator(BaseModelTool):
    text_model: str = "llama3:latest"

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)

    def generate_text(self, prompt: str, schema: Type[T]) -> T:
        """
        Generates content with Ollama and parses it into a Pydantic model.
        """
        Messenger.info(f"Ollama ({self.text_model}) is thinking...")
        
        schema_dict = schema.model_json_schema()
        
        response = ollama.chat(
            model=self.text_model,
            messages=[{'role': 'user', 'content': prompt}],
            format=schema_dict
        )
        
        content = response['message']['content']
        if not content:
            raise RuntimeError("No hay respuesta de Ollama")

        prompt_tokens = response.get('prompt_eval_count', 0)
        output_tokens = response.get('eval_count', 0)
        total_tokens = prompt_tokens + output_tokens
        
        Messenger.usage(
            model=self.text_model,
            prompt=prompt_tokens,
            thoughts=0,
            output=output_tokens,
            total=total_tokens
        )

        return schema.model_validate_json(content)
