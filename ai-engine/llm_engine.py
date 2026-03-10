"""
LLM Engine: Load local quantized model and generate responses with streaming.
"""
import logging
from typing import Generator, Dict, Optional
from pathlib import Path
import torch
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
    SYSTEM_PROMPT
)
from utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class LLMEngine:
    """
    Local LLM inference engine with 4-bit quantization support.
    Streams token generation for real-time response.
    """
    
    def __init__(self, model_path: str = MODEL_PATH, device: str = DEVICE):
        """
        Initialize LLM engine with local model.
        
        Args:
            model_path: Path to local model directory
            device: Device to load model on (cuda/cpu)
        """
        self.model_path = model_path
        self.device = device
        self.model = None
        self.tokenizer = None
        self.backend = "transformers"
        self.gguf_model_path = None
        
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
        """Load quantized model with BitsAndBytes."""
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
