"""
LLM Engine: Load local quantized model and generate responses with streaming.
"""
import json
import logging
from typing import Generator, Dict, Optional
from pathlib import Path
import torch
import httpx
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TextIteratorStreamer
)
from threading import Thread

from config import (
    MODEL_PATH, DEVICE, LOAD_IN_4BIT, LOAD_IN_8BIT,
    MAX_NEW_TOKENS, TEMPERATURE, TOP_P, TOP_K, REPETITION_PENALTY,
    SYSTEM_PROMPT, LLM_PROVIDER, OPENROUTER_API_KEY, OPENROUTER_MODEL,
    OPENROUTER_BASE_URL, OPENROUTER_SITE_URL, OPENROUTER_APP_NAME,
    OPENROUTER_TIMEOUT, GOOGLE_API_KEY, GEMINI_MODEL
)
from utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class LLMEngine:
    """
    LLM inference engine with local and OpenRouter backends.
    Streams token generation for real-time response.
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
            device: Device to load model on (cuda/cpu)
            provider: LLM provider name (local, openrouter, auto)
        """
        self.model_path = model_path
        self.device = device
        self.provider = (provider or "local").strip().lower()
        if self.provider == "auto":
            self.provider = "openrouter" if OPENROUTER_API_KEY else "local"
        self.model = None
        self.tokenizer = None
        self.backend = "transformers"
        self.gguf_model_path = None
        self.openrouter_client = None
        self.openrouter_model = OPENROUTER_MODEL
        self.gemini_model = None
        
        self._load_model()

    def _resolve_device(self) -> str:
        """Resolve runtime device based on availability and requested config."""
        if self.device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"
        if self.device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA requested for LLM but not available. Falling back to CPU.")
            return "cpu"
        return self.device

    def _find_local_gguf(self) -> Optional[str]:
        """Find a GGUF file under model path, if any."""
        model_dir = Path(self.model_path)
        if model_dir.is_file() and model_dir.suffix.lower() == ".gguf":
            return str(model_dir)
        if not model_dir.exists() or not model_dir.is_dir():
            return None
        ggufs = sorted(model_dir.glob("*.gguf"))
        return str(ggufs[0]) if ggufs else None
    
    def _load_model(self):
        """Load local model or initialize OpenRouter client."""
        if self.provider == "openrouter":
            if not OPENROUTER_API_KEY:
                raise RuntimeError(
                    "OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter"
                )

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
            return
            
        if self.provider == "gemini":
            if not GOOGLE_API_KEY:
                raise RuntimeError(
                    "GOOGLE_API_KEY is required when LLM_PROVIDER=gemini"
                )
            try:
                import google.generativeai as genai
                genai.configure(api_key=GOOGLE_API_KEY)
                self.gemini_model = genai.GenerativeModel(GEMINI_MODEL)
                self.backend = "gemini"
                self.device = "api"
                logger.info(f"Google AI Studio initialized with model {GEMINI_MODEL}")
                return
            except ImportError:
                raise RuntimeError("google-generativeai package is not installed. Run: pip install google-generativeai")

        logger.info(f"Loading model from {self.model_path}...")
        selected_device = self._resolve_device()

        # Try Transformers backend first (expects local HF model folder)
        try:
            bnb_config = None
            if selected_device == "cuda":
                if LOAD_IN_4BIT:
                    bnb_config = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_use_double_quant=True,
                        bnb_4bit_quant_type="nf4",
                        bnb_4bit_compute_dtype=torch.bfloat16
                    )
                    logger.info("Using 4-bit quantization")
                elif LOAD_IN_8BIT:
                    bnb_config = BitsAndBytesConfig(load_in_8bit=True)
                    logger.info("Using 8-bit quantization")
            else:
                logger.info("Running on CPU: quantization disabled")

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_path,
                trust_remote_code=True,
                local_files_only=True
            )

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_path,
                quantization_config=bnb_config,
                device_map="auto" if selected_device == "cuda" else None,
                torch_dtype=torch.float16 if selected_device == "cuda" else torch.float32,
                trust_remote_code=True,
                local_files_only=True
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

        # Fallback: GGUF backend via ctransformers (for local .gguf files)
        gguf_path = self._find_local_gguf()
        if not gguf_path:
            raise RuntimeError(
                "No valid local Transformers model directory found and no .gguf file detected in ./ai-engine/model"
            )

        try:
            from ctransformers import AutoModelForCausalLM as CTAutoModelForCausalLM
        except Exception as import_error:
            raise RuntimeError(
                f"GGUF file detected ({gguf_path}) but ctransformers is not installed: {import_error}"
            )

        gguf_file = Path(gguf_path).name
        model_type = "mistral"
        lower_name = gguf_file.lower()
        if "llama" in lower_name:
            model_type = "llama"
        elif "qwen" in lower_name:
            model_type = "qwen"

        gpu_layers = 40 if selected_device == "cuda" else 0
        self.model = CTAutoModelForCausalLM.from_pretrained(
            str(Path(gguf_path).parent),
            model_file=gguf_file,
            model_type=model_type,
            gpu_layers=gpu_layers,
            context_length=4096,
        )
        self.gguf_model_path = gguf_path
        self.backend = "ctransformers"
        self.device = selected_device
        logger.info(f"GGUF model loaded successfully: {gguf_path} (device={selected_device})")

    def _build_openrouter_messages(self, query: str, context: str) -> list[dict[str, str]]:
        """Build OpenRouter chat messages."""
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nUser Query: {query}",
            },
        ]

    def _stream_openrouter(
        self,
        query: str,
        context: str,
        max_new_tokens: int,
        temperature: float,
        top_p: float,
    ) -> Generator[str, None, None]:
        """Stream tokens from OpenRouter chat completions."""
        payload = {
            "model": self.openrouter_model,
            "messages": self._build_openrouter_messages(query, context),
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
                if not line:
                    continue
                if line.startswith("data: "):
                    data = line[6:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        token_count += 1
                        yield content
            logger.info(f"OpenRouter generated {token_count} tokens")

    def _stream_gemini(
        self,
        query: str,
        context: str,
        max_new_tokens: int,
        temperature: float,
        top_p: float,
    ) -> Generator[str, None, None]:
        """Stream tokens from Google Gemini API."""
        import google.generativeai as genai
        
        prompt = self._construct_prompt(query, context)
        
        from google.generativeai.types import HarmCategory, HarmBlockThreshold
        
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
            safety_settings=safety_settings
        )
        
        token_count = 0
        for chunk in response:
            if chunk.text:
                token_count += 1
                yield chunk.text
        logger.info(f"Gemini streamed {token_count} chunks")

    def _generate_openrouter(
        self,
        query: str,
        context: str,
        max_new_tokens: int,
        temperature: float,
        top_p: float,
    ) -> str:
        """Generate a complete OpenRouter response without streaming."""
        payload = {
            "model": self.openrouter_model,
            "messages": self._build_openrouter_messages(query, context),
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
        message = choices[0].get("message") or {}
        return message.get("content", "")

    def _is_openrouter(self) -> bool:
        return self.backend == "openrouter"

    def _is_gemini(self) -> bool:
        return self.backend == "gemini"

    def _close_clients(self):
        if self.openrouter_client is not None:
            self.openrouter_client.close()
            self.openrouter_client = None
    
    def _construct_prompt(self, query: str, context: str) -> str:
        """
        Construct prompt with system instruction and context.
        Uses Mistral instruct format when backend is ctransformers (GGUF model).
        
        Args:
            query: User query
            context: Retrieved context from documents
            
        Returns:
            Formatted prompt
        """
        if self.backend == "ctransformers":
            # Mistral instruct format: <s>[INST] ... [/INST]
            prompt = f"<s>[INST] {SYSTEM_PROMPT}\n\nContext:\n{context}\n\nUser Query: {query} [/INST]"
        else:
            prompt = f"""{SYSTEM_PROMPT}

Context:
{context}

User Query: {query}

Assistant Response:"""
        return prompt
    
    @log_execution_time
    def generate_stream(
        self,
        query: str,
        context: str,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        top_k: int = TOP_K,
        repetition_penalty: float = REPETITION_PENALTY
    ) -> Generator[str, None, None]:
        """
        Generate response with streaming (yields tokens).
        
        Args:
            query: User query
            context: Retrieved context
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-2, higher = more creative)
            top_p: Nucleus sampling parameter
            top_k: Top-K sampling parameter
            repetition_penalty: Penalty for repeating tokens
            
        Yields:
            Generated tokens one by one
        """
        try:
            # Construct prompt
            prompt = self._construct_prompt(query, context)
            logger.info(f"Prompt length: {len(prompt)} chars (~{len(prompt.split())} words)")

            if self._is_openrouter():
                stream = self._stream_openrouter(
                    query=query,
                    context=context,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    top_p=top_p,
                )
                token_count = 0
                for token in stream:
                    if token:
                        token_count += 1
                        yield token
                logger.info(f"OpenRouter streamed {token_count} tokens")
                return

            if self._is_gemini():
                stream = self._stream_gemini(
                    query=query,
                    context=context,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    top_p=top_p,
                )
                token_count = 0
                for token in stream:
                    if token:
                        token_count += 1
                        yield token
                return

            if self.backend == "ctransformers":
                stream = self.model(
                    prompt,
                    stream=True,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    repetition_penalty=repetition_penalty,
                )
                token_count = 0
                for token in stream:
                    if token:
                        token_count += 1
                        yield token
                logger.info(f"ctransformers generated {token_count} tokens")
                return
            
            # Tokenize
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=2048
            ).to(self.device)
            
            # Setup streamer
            streamer = TextIteratorStreamer(
                self.tokenizer,
                skip_prompt=True,
                skip_special_tokens=True
            )
            
            # Generate with streaming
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
            
            # Run generation in thread to allow streaming
            thread = Thread(
                target=self.model.generate,
                kwargs={**inputs, **generation_kwargs}
            )
            thread.start()
            
            # Yield tokens as they're generated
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
        repetition_penalty: float = REPETITION_PENALTY
    ) -> str:
        """
        Generate complete response (non-streaming).
        
        Args:
            query: User query
            context: Retrieved context
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            top_k: Top-K sampling parameter
            repetition_penalty: Penalty for repeating tokens
            
        Returns:
            Complete generated response
        """
        response = ""
        if self._is_openrouter():
            response = self._generate_openrouter(
                query=query,
                context=context,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
            )
        elif self._is_gemini():
            for token in self.generate_stream(
                query=query,
                context=context,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                repetition_penalty=repetition_penalty
            ):
                response += token
        else:
            for token in self.generate_stream(
                query=query,
                context=context,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                repetition_penalty=repetition_penalty
            ):
                response += token
        return response

    def __del__(self):
        self._close_clients()
