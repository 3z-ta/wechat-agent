"""DashScope SDK wrapper with retry and rate-limit handling."""

from typing import Generator
from dashscope import Generation
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


class DashScopeClient:
    """Wrapper for DashScope Generation API with built-in retry logic."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((Exception,)),
    )
    def generate(self, model: str, messages: list, max_tokens: int = 2000,
                 temperature: float = 0.8, top_p: float = 0.9, stream: bool = False) -> str:
        resp = Generation.call(
            model=model, messages=messages, api_key=self.api_key,
            max_tokens=max_tokens, temperature=temperature, top_p=top_p,
            result_format="message", stream=stream,
        )
        if resp.status_code == 200:
            return resp.output.choices[0].message.content
        else:
            error_msg = f"DashScope API error: code={resp.code}, message={resp.message}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)

    def generate_stream(self, model: str, messages: list, max_tokens: int = 2000,
                        temperature: float = 0.8) -> Generator[str, None, None]:
        resp = Generation.call(
            model=model, messages=messages, api_key=self.api_key,
            max_tokens=max_tokens, temperature=temperature,
            result_format="message", stream=True,
        )
        for chunk in resp:
            if chunk.status_code == 200:
                content = chunk.output.choices[0].message.content
                if content:
                    yield content
            else:
                logger.error(f"Stream error: {chunk.code} - {chunk.message}")
                break
