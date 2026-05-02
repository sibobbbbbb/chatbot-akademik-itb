import os
import json
import logging
import pandas as pd
import requests
from datasets import Dataset
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings

# Import Ragas metrics
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def main():
    # Load .env (we need OPENROUTER_API_KEY)
    load_dotenv()
    
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    
    if not OPENROUTER_API_KEY:
        logger.error("OPENROUTER_API_KEY tidak ditemukan di file .env")
        return

    # 1. Load Ground Truth
    csv_path = "ground_truth.csv"
    if not os.path.exists(csv_path):
        logger.error(f"File {csv_path} tidak ditemukan! Silakan unduh Spreadsheet sebagai CSV dan simpan di folder ai-engine.")
        return

    df = pd.read_csv(csv_path)
    
    # Menyesuaikan nama kolom dengan format Google Sheet Anda
    col_question = "Pertanyaan (Kueri Uji)"
    col_ground_truth = "Kunci Jawaban (Ground Truth)"
    
    if col_question not in df.columns or col_ground_truth not in df.columns:
        # Fallback jika user mengubah nama header menjadi bahasa inggris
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
                json={"query": q, "top_k": 3, "temperature": 0.0},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()
            
            # API mengembalikan 'response' dan 'contexts'
            answers.append(data.get("response", ""))
            
            # Contexts harus berupa list of strings
            ctxs = data.get("contexts", [])
            if not isinstance(ctxs, list):
                ctxs = [str(ctxs)]
            contexts.append(ctxs)
            
        except Exception as e:
            logger.error(f"Error memproses pertanyaan '{q}': {e}")
            answers.append("")
            contexts.append([])

    # 3. Siapkan HuggingFace Dataset
    dataset_dict = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths
    }
    
    dataset = Dataset.from_dict(dataset_dict)

    # 4. Inisialisasi Evaluator menggunakan OpenRouter
    # Ragas butuh LLM (sebagai Juri) dan Embedding Model (untuk metrik kemiripan)
    logger.info("Menyiapkan Juri LLM (OpenRouter)...")
    
    evaluator_llm = ChatOpenAI(
        openai_api_key=OPENROUTER_API_KEY,
        openai_api_base=OPENROUTER_BASE_URL,
        model_name="qwen/qwen-2.5-7b-instruct", # atau model openrouter lain
        temperature=0.0,
    )
    
    # Embedding model standar (langchain menggunakan text-embedding-ada-002 secara default)
    # Tapi kita bisa menggunakan embedding lokal HuggingFace. 
    # Karena ragas mendukung embedding kustom, kita gunakan embedding gratis:
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        evaluator_embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
    except ImportError:
        logger.warning("HuggingFaceEmbeddings gagal dimuat, memastikan langchain_community terinstal...")
        return

    # 5. Jalankan Evaluasi Ragas
    metrics = [
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall,
    ]
    
    logger.info("Memulai Evaluasi Ragas...")
    result = evaluate(
        dataset,
        metrics=metrics,
        llm=evaluator_llm,
        embeddings=evaluator_embeddings,
    )

    # 6. Simpan Hasil
    logger.info("Evaluasi selesai!")
    print("\n--- Rata-Rata Skor RAGAS ---")
    print(result)

    result_df = result.to_pandas()
    result_path = "evaluation_results_final.csv"
    result_df.to_csv(result_path, index=False)
    logger.info(f"Hasil detail disimpan di {result_path}")

if __name__ == "__main__":
    main()
