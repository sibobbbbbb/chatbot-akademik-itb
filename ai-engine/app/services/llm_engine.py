"""
LLM Engine: Unified interface for local and cloud LLM backends.
Supports OpenRouter, Google Gemini, local Transformers (HF), and GGUF (ctransformers).
"""
import json
import logging
from pathlib import Path
from threading import Thread
from typing import Dict, Generator, Optional

import httpx
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TextIteratorStreamer,
)

from app.config import (
    MODEL_PATH, DEVICE, LOAD_IN_4BIT, LOAD_IN_8BIT,
    MAX_NEW_TOKENS, TEMPERATURE, TOP_P, TOP_K, REPETITION_PENALTY,
    get_system_prompt, LLM_PROVIDER,
    OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_BASE_URL,
    OPENROUTER_SITE_URL, OPENROUTER_APP_NAME, OPENROUTER_TIMEOUT,
    GOOGLE_API_KEY, GEMINI_MODEL,
)
from app.utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class LLMEngine:
    """
    Unified LLM inference engine supporting multiple backends:
    - OpenRouter (cloud, any model)
    - Google Gemini (cloud)
    - Local HuggingFace Transformers (GGUF / safetensors)
    """

    def __init__(
        self,
        model_path: str = MODEL_PATH,
        device: str = DEVICE,
        provider: str = LLM_PROVIDER,
    ):
        """
        Initialize LLM engine.

        Args:
            model_path: Path to local model directory
            device: Device to load model on ('cuda', 'cpu', or 'auto')
            provider: LLM provider ('local', 'openrouter', 'gemini', or 'auto')
        """
        self.model_path = model_path
        self.device = device
        self.provider = (provider or "local").strip().lower()
        if self.provider == "auto":
            self.provider = "openrouter" if OPENROUTER_API_KEY else "local"

        self.model = None
        self.tokenizer = None
        self.backend = "transformers"
        self.gguf_model_path: Optional[str] = None
        self.openrouter_client: Optional[httpx.Client] = None
        self.openrouter_model = OPENROUTER_MODEL
        self.gemini_model = None

        self._load_model()

    # ── Device Resolution ─────────────────────────────────────────────────────

    def _resolve_device(self) -> str:
        """Resolve runtime device based on config and hardware availability."""
        if self.device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"
        if self.device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA requested for LLM but not available. Falling back to CPU.")
            return "cpu"
        return self.device

    def _find_local_gguf(self) -> Optional[str]:
        """Find a GGUF model file under the model path directory."""
        model_dir = Path(self.model_path)
        if model_dir.is_file() and model_dir.suffix.lower() == ".gguf":
            return str(model_dir)
        if not model_dir.exists() or not model_dir.is_dir():
            return None
        ggufs = sorted(model_dir.glob("*.gguf"))
        return str(ggufs[0]) if ggufs else None

    # ── Model Loading ─────────────────────────────────────────────────────────

    def _load_model(self):
        """Load model or initialize API client depending on provider."""
        if self.provider == "openrouter":
            self._init_openrouter()
            return
        if self.provider == "gemini":
            self._init_gemini()
            return
        self._init_local()

    def _init_openrouter(self):
        """Initialize OpenRouter HTTP client."""
        if not OPENROUTER_API_KEY:
            raise RuntimeError("OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter")

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "X-Title": OPENROUTER_APP_NAME,
        }
        if OPENROUTER_SITE_URL:
            headers["HTTP-Referer"] = OPENROUTER_SITE_URL

        self.openrouter_client = httpx.Client(
            base_url=OPENROUTER_BASE_URL,
            headers=headers,
            timeout=OPENROUTER_TIMEOUT,
        )
        self.model = OPENROUTER_MODEL
        self.backend = "openrouter"
        self.device = "api"
        logger.info(f"OpenRouter client initialized with model {OPENROUTER_MODEL}")

    def _init_gemini(self):
        """Initialize Google Gemini API client."""
        if not GOOGLE_API_KEY:
            raise RuntimeError("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
        try:
            import google.generativeai as genai
            genai.configure(api_key=GOOGLE_API_KEY)
            self.gemini_model = genai.GenerativeModel(GEMINI_MODEL)
            self.backend = "gemini"
            self.device = "api"
            logger.info(f"Google AI Studio initialized with model {GEMINI_MODEL}")
        except ImportError:
            raise RuntimeError(
                "google-generativeai package is not installed. Run: pip install google-generativeai"
            )

    def _init_local(self):
        """Load a local HuggingFace Transformers model (with optional quantization)."""
        logger.info(f"Loading model from {self.model_path}...")
        selected_device = self._resolve_device()

        # Try HF Transformers (safetensors / HF model directory)
        try:
            bnb_config = None
            if selected_device == "cuda":
                if LOAD_IN_4BIT:
                    bnb_config = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_use_double_quant=True,
                        bnb_4bit_quant_type="nf4",
                        bnb_4bit_compute_dtype=torch.bfloat16,
                    )
                    logger.info("Using 4-bit quantization")
                elif LOAD_IN_8BIT:
                    bnb_config = BitsAndBytesConfig(load_in_8bit=True)
                    logger.info("Using 8-bit quantization")
            else:
                logger.info("Running on CPU: quantization disabled")

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_path, trust_remote_code=True, local_files_only=True
            )
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_path,
                quantization_config=bnb_config,
                device_map="auto" if selected_device == "cuda" else None,
                torch_dtype=torch.float16 if selected_device == "cuda" else torch.float32,
                trust_remote_code=True,
                local_files_only=True,
            )
            if selected_device != "cuda":
                self.model.to(selected_device)

            self.device = selected_device
            self.backend = "transformers"
            self.model.eval()
            logger.info(f"Transformers model loaded successfully (device={selected_device})")
            return
        except Exception as hf_error:
            logger.warning(f"Transformers backend failed: {hf_error}")

        # Fallback: GGUF via ctransformers
        gguf_path = self._find_local_gguf()
        if not gguf_path:
            raise RuntimeError(
                "No valid local Transformers model directory found and no .gguf file detected "
                "in ./ai-engine/model"
            )

        try:
            from ctransformers import AutoModelForCausalLM as CTAutoModelForCausalLM
        except Exception as import_error:
            raise RuntimeError(
                f"GGUF file detected ({gguf_path}) but ctransformers is not installed: {import_error}"
            )

        gguf_file = Path(gguf_path).name
        lower_name = gguf_file.lower()
        model_type = "llama" if "llama" in lower_name else ("qwen" if "qwen" in lower_name else "mistral")

        self.model = CTAutoModelForCausalLM.from_pretrained(
            str(Path(gguf_path).parent),
            model_file=gguf_file,
            model_type=model_type,
            gpu_layers=40 if selected_device == "cuda" else 0,
            context_length=4096,
        )
        self.gguf_model_path = gguf_path
        self.backend = "ctransformers"
        self.device = selected_device
        logger.info(f"GGUF model loaded successfully: {gguf_path} (device={selected_device})")

    # ── Prompt Construction ───────────────────────────────────────────────────

    def _build_openrouter_messages(self, query: str, context: str, doc_list: list = None) -> list:
        """Build OpenRouter chat messages list."""
        return [
            {"role": "system", "content": get_system_prompt(doc_list=doc_list)},
            {"role": "user", "content": f"Context:\n{context}\n\nUser Query: {query}"},
        ]

    def _construct_prompt(self, query: str, context: str, doc_list: list = None) -> str:
        """
        Construct a full prompt string for local or Gemini backends.
        Uses Mistral instruct format for ctransformers GGUF models.
        """
        system_prompt = get_system_prompt(doc_list=doc_list)
        if self.backend == "ctransformers":
            return f"<s>[INST] {system_prompt}\n\nContext:\n{context}\n\nUser Query: {query} [/INST]"
        return f"""{system_prompt}

Context:
{context}

User Query: {query}

Assistant Response:"""

    # ── Backend Streaming ─────────────────────────────────────────────────────

    def _stream_openrouter(
        self, query: str, context: str, max_new_tokens: int, temperature: float, top_p: float,
        doc_list: list = None,
    ) -> Generator[str, None, None]:
        """Stream tokens from OpenRouter chat completions API."""
        payload = {
            "model": self.openrouter_model,
            "messages": self._build_openrouter_messages(query, context, doc_list=doc_list),
            "stream": True,
            "max_tokens": max_new_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }
        if self.openrouter_client is None:
            raise RuntimeError("OpenRouter client is not initialized")

        with self.openrouter_client.stream("POST", "/chat/completions", json=payload) as response:
            response.raise_for_status()
            token_count = 0
            for line in response.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data = line[6:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                content = (chunk.get("choices") or [{}])[0].get("delta", {}).get("content")
                if content:
                    token_count += 1
                    yield content
            logger.info(f"OpenRouter generated {token_count} tokens")

    def _stream_gemini(
        self, query: str, context: str, max_new_tokens: int, temperature: float, top_p: float,
        doc_list: list = None,
    ) -> Generator[str, None, None]:
        """Stream tokens from Google Gemini API."""
        import google.generativeai as genai
        from google.generativeai.types import HarmBlockThreshold, HarmCategory

        prompt = self._construct_prompt(query, context, doc_list=doc_list)
        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            top_p=top_p,
            max_output_tokens=max_new_tokens,
        )
        safety_settings = {
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }
        response = self.gemini_model.generate_content(
            prompt,
            stream=True,
            generation_config=generation_config,
            safety_settings=safety_settings,
        )
        token_count = 0
        for chunk in response:
            if chunk.text:
                token_count += 1
                yield chunk.text
        logger.info(f"Gemini streamed {token_count} chunks")

    # ── Public API ────────────────────────────────────────────────────────────

    def _is_openrouter(self) -> bool:
        return self.backend == "openrouter"

    def _is_gemini(self) -> bool:
        return self.backend == "gemini"

    @log_execution_time
    def generate_stream(
        self,
        query: str,
        context: str,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        top_k: int = TOP_K,
        repetition_penalty: float = REPETITION_PENALTY,
        doc_list: list = None,
    ) -> Generator[str, None, None]:
        """
        Generate a response as a token stream.

        Args:
            query: User query
            context: Retrieved document context
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            top_k: Top-K sampling parameter
            repetition_penalty: Penalty for repeated tokens

        Yields:
            Generated text tokens
        """
        try:
            if self._is_openrouter():
                yield from self._stream_openrouter(query, context, max_new_tokens, temperature, top_p, doc_list=doc_list)
                return

            if self._is_gemini():
                yield from self._stream_gemini(query, context, max_new_tokens, temperature, top_p, doc_list=doc_list)
                return

            prompt = self._construct_prompt(query, context, doc_list=doc_list)
            logger.info(f"Prompt length: {len(prompt)} chars (~{len(prompt.split())} words)")

            if self.backend == "ctransformers":
                token_count = 0
                for token in self.model(
                    prompt,
                    stream=True,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    repetition_penalty=repetition_penalty,
                ):
                    if token:
                        token_count += 1
                        yield token
                logger.info(f"ctransformers generated {token_count} tokens")
                return

            # HuggingFace Transformers streaming via TextIteratorStreamer
            inputs = self.tokenizer(
                prompt, return_tensors="pt", truncation=True, max_length=2048
            ).to(self.device)

            streamer = TextIteratorStreamer(
                self.tokenizer, skip_prompt=True, skip_special_tokens=True
            )
            generation_kwargs = {
                "max_new_tokens": max_new_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
                "repetition_penalty": repetition_penalty,
                "streamer": streamer,
                "do_sample": True,
                "pad_token_id": self.tokenizer.eos_token_id,
            }
            thread = Thread(target=self.model.generate, kwargs={**inputs, **generation_kwargs})
            thread.start()
            for text in streamer:
                yield text
            thread.join()

        except Exception as e:
            logger.error(f"Error during generation: {str(e)}")
            yield f"\nError: {str(e)}"

    def generate(
        self,
        query: str,
        context: str,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        top_k: int = TOP_K,
        repetition_penalty: float = REPETITION_PENALTY,
        doc_list: list = None,
    ) -> str:
        """
        Generate a complete (non-streaming) response.

        Args:
            query: User query
            context: Retrieved document context

        Returns:
            Complete generated response string
        """
        if self._is_openrouter():
            payload = {
                "model": self.openrouter_model,
                "messages": self._build_openrouter_messages(query, context, doc_list=doc_list),
                "stream": False,
                "max_tokens": max_new_tokens,
                "temperature": temperature,
                "top_p": top_p,
            }
            if self.openrouter_client is None:
                raise RuntimeError("OpenRouter client is not initialized")
            response = self.openrouter_client.post("/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            choices = data.get("choices") or []
            if not choices:
                raise RuntimeError("OpenRouter returned no choices")
            return choices[0].get("message", {}).get("content", "")

        # For all other backends, accumulate streaming output
        return "".join(self.generate_stream(
            query=query, context=context,
            max_new_tokens=max_new_tokens, temperature=temperature,
            top_p=top_p, top_k=top_k, repetition_penalty=repetition_penalty,
            doc_list=doc_list,
        ))

    def __del__(self):
        if self.openrouter_client is not None:
            self.openrouter_client.close()
            self.openrouter_client = None
