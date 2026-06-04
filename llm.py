"""OpenAI uyumlu LLM istemcisi.

Yerel (Ollama) veya bulut (OpenAI/Groq/vb.) ayni arayuzle calisir; sadece
config.json icindeki base_url / api_key / model degerlerini degistir.
"""
from openai import OpenAI


class LLM:
    def __init__(self, cfg):
        self.client = OpenAI(base_url=cfg["base_url"], api_key=cfg["api_key"])
        self.model = cfg["model"]
        self.system = cfg.get("system_prompt", "")

    def answer_stream(self, question):
        """Cevabi parca parca (streaming) uretir."""
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system},
                {"role": "user", "content": question},
            ],
            stream=True,
            temperature=0.3,
        )
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
