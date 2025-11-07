"""
LLM Service using Groq
Handles text transformation to "brainrot" style
"""
from typing import Optional
from langchain_groq import ChatGroq
from langchain.chains import LLMChain
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import settings, Constants
from utils.logger import get_logger
from utils.exceptions import LLMError

logger = get_logger(__name__)


class LLMService:
    """Service for LLM-based text transformations"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None
    ):
        """
        Initialize LLM service

        Args:
            api_key: Groq API key (default from config)
            model_name: Model name (default from config)
            temperature: Temperature for generation (default from config)
        """
        if not settings and not api_key:
            raise LLMError("API key not provided and settings not loaded")

        self.api_key = api_key or settings.groq_api_key
        self.model_name = model_name or (settings.llm_model_name if settings else "llama3-70b-8192")
        self.temperature = temperature or (settings.llm_temperature if settings else 0.7)

        try:
            self.llm = ChatGroq(
                temperature=self.temperature,
                groq_api_key=self.api_key,
                model_name=self.model_name,
            )
            logger.info(f"LLM initialized: model={self.model_name}, temp={self.temperature}")
        except Exception as e:
            raise LLMError(f"Failed to initialize LLM: {str(e)}")

    def generate_brainrot_text(
        self,
        text: str,
        custom_prompt: Optional[str] = None
    ) -> str:
        """
        Transform text into "brainrot" meme style

        Args:
            text: Input text to transform
            custom_prompt: Custom prompt template (optional)

        Returns:
            Transformed brainrot text

        Raises:
            LLMError: If generation fails
        """
        try:
            logger.info(f"Generating brainrot text (input length: {len(text)} chars)")

            # Use custom prompt or default
            template = custom_prompt or Constants.BRAINROT_PROMPT_TEMPLATE

            prompt = PromptTemplate(
                input_variables=["text"],
                template=template,
            )

            # Create chain
            chain = LLMChain(
                llm=self.llm,
                prompt=prompt,
                output_parser=StrOutputParser()
            )

            # Run generation
            result = chain.run({"text": text})

            # Clean up result
            result = result.strip()

            logger.info(f"Brainrot text generated (output length: {len(result)} chars)")

            return result

        except Exception as e:
            raise LLMError(
                f"Failed to generate brainrot text: {str(e)}",
                {"input_length": len(text), "error": str(e)}
            )

    def generate_custom(
        self,
        prompt_template: str,
        variables: dict
    ) -> str:
        """
        Generate text with custom prompt

        Args:
            prompt_template: Custom prompt template
            variables: Variables for template

        Returns:
            Generated text

        Raises:
            LLMError: If generation fails
        """
        try:
            logger.info("Generating text with custom prompt")

            prompt = PromptTemplate(
                input_variables=list(variables.keys()),
                template=prompt_template,
            )

            chain = LLMChain(
                llm=self.llm,
                prompt=prompt,
                output_parser=StrOutputParser()
            )

            result = chain.run(variables)

            logger.info(f"Custom text generated (length: {len(result)} chars)")

            return result.strip()

        except Exception as e:
            raise LLMError(
                f"Failed to generate custom text: {str(e)}",
                {"error": str(e)}
            )


__all__ = ["LLMService"]
