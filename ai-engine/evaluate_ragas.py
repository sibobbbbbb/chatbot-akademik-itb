import os
import time
import logging
import requests
import pandas as pd
from datasets import Dataset
from dotenv import load_dotenv

from ragas import evaluate, RunConfig

# Import Ragas metrics — tetap gunakan ragas.metrics agar evaluate() bisa inject LLM
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from ragas.metrics import (
        Faithfulness,
        AnswerRelevancy,
        ContextPrecision,
        ContextRecall,
    )
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def main():
    # Load .env
    load_dotenv()

    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "local").lower()
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    if LLM_PROVIDER == "gemini" and not GOOGLE_API_KEY:
        logger.error("GOOGLE_API_KEY tidak ditemukan di file .env padahal LLM_PROVIDER=gemini")
        return
    elif LLM_PROVIDER == "openrouter" and not OPENROUTER_API_KEY:
        logger.error("OPENROUTER_API_KEY tidak ditemukan di file .env padahal LLM_PROVIDER=openrouter")
        return

    # 1. Load Ground Truth
    csv_path = "ground_truth.csv"
    if not os.path.exists(csv_path):
        logger.error(f"File {csv_path} tidak ditemukan! Simpan file CSV ground truth di folder ai-engine.")
        return

    df = pd.read_csv(csv_path)

    # Deteksi nama kolom (mendukung header Bahasa Indonesia dan Inggris)
    col_question = "Pertanyaan (Kueri Uji)"
    col_ground_truth = "Kunci Jawaban (Ground Truth)"

    if col_question not in df.columns or col_ground_truth not in df.columns:
        if "question" in df.columns and "ground_truth" in df.columns:
            col_question = "question"
            col_ground_truth = "ground_truth"
        else:
            logger.error(f"CSV harus memiliki kolom '{col_question}' dan '{col_ground_truth}'")
            logger.info(f"Kolom yang terdeteksi di CSV: {list(df.columns)}")
            return

    questions = df[col_question].tolist()
    ground_truths = df[col_ground_truth].tolist()

    logger.info(f"Berhasil memuat {len(questions)} pertanyaan dari ground truth.")

    # 2. Ambil Jawaban dan Konteks dari RAG Engine
    answers = []
    contexts = []
    API_URL = "http://localhost:8001/api/chat-sync"

    logger.info("Mengumpulkan jawaban dari RAG Engine (ini mungkin memakan waktu)...")
    for i, q in enumerate(questions):
        logger.info(f"[{i+1}/{len(questions)}] Memproses pertanyaan: {q}")
        try:
            resp = requests.post(
                API_URL,
                json={"query": q, "top_k": 15, "temperature": 0.0},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()

            answers.append(data.get("response", ""))

            # Kirim semua konteks ke RAGAS (jawaban di-generate dari konteks yang sama)
            ctxs = data.get("contexts", [])
            if not isinstance(ctxs, list):
                ctxs = [str(ctxs)]
            contexts.append(ctxs)

        except Exception as e:
            logger.error(f"Error memproses pertanyaan '{q}': {e}")
            answers.append("")
            contexts.append([])

    # 3. Siapkan HuggingFace Dataset
    # Catatan: RAGAS v0.2+ menggunakan 'reference' sebagai pengganti 'ground_truth'
    # Kedua field disertakan untuk kompatibilitas dengan berbagai versi
    dataset = Dataset.from_dict({
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
        "reference": ground_truths,
    })

    # 4. Inisialisasi Evaluator (Juri LLM)
    logger.info(f"Menyiapkan Juri LLM (Provider: {LLM_PROVIDER}, Model: {OPENROUTER_MODEL or GEMINI_MODEL})...")

    if LLM_PROVIDER == "gemini":
        evaluator_llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0.0,
        )
    else:
        # Gunakan Abacus AI / OpenRouter (format API kompatibel OpenAI)
        evaluator_llm = ChatOpenAI(
            openai_api_key=OPENROUTER_API_KEY,
            openai_api_base=OPENROUTER_BASE_URL,
            model_name=OPENROUTER_MODEL,
            temperature=0.0,
        )
        # Patch: paksa n=1 agar tidak error 'n > 1 not supported' di Abacus AI
        # RAGAS secara internal meminta n=3, tapi Abacus AI hanya mendukung n=1
        evaluator_llm.n = 1

    # 5. Inisialisasi Embedding Model untuk metrik Answer Relevancy
    # Menggunakan model multilingual yang sama dengan sistem RAG utama
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        evaluator_embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
        logger.info("Embedding model berhasil dimuat.")
    except ImportError:
        logger.error("Package 'langchain-huggingface' tidak ditemukan. Jalankan: pip install -U langchain-huggingface")
        return

    # 6. Jalankan Evaluasi Ragas
    # AnswerRelevancy: embeddings di-inject langsung, strictness=1 agar tidak request n>1
    # (Abacus AI hanya support n=1 per request; default strictness=3 memicu error 400)
    metrics = [
        Faithfulness(),
        AnswerRelevancy(embeddings=evaluator_embeddings, strictness=1),
        ContextPrecision(),
        ContextRecall(),
    ]

    # max_workers=4: lebih sedikit request paralel agar tidak ada race condition timeout
    # timeout=180: beri waktu lebih untuk konteks panjang dan structured output parsing
    run_config = RunConfig(max_workers=4, timeout=180)

    logger.info("Memulai Evaluasi Ragas...")
    result = evaluate(
        dataset,
        metrics=metrics,
        llm=evaluator_llm,
        embeddings=evaluator_embeddings,
        run_config=run_config,
    )

    # 7. Tampilkan dan Simpan Hasil
    logger.info("Evaluasi selesai!")
    print("\n--- Rata-Rata Skor RAGAS ---")
    print(result)

    result_df = result.to_pandas()
    result_path = "evaluation_results_final.csv"
    result_df.to_csv(result_path, index=False)
    logger.info(f"Hasil detail per pertanyaan disimpan di {result_path}")


if __name__ == "__main__":
    main()
