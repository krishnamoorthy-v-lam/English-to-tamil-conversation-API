from fastapi import FastAPI, Request, APIRouter
from pydantic import BaseModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from model import Process
import torch
import logging
from typing import Union, List, Literal

app = FastAPI()
logger = logging.getLogger("uvicorn.error")
model_name = "ai4bharat/indictrans2-en-indic-1B"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# DEVICE = "cpu"

class MessageInput(BaseModel):
    msg: str



@app.on_event("startup")
async def load_model():
    logger.info(f"Loading model on {DEVICE}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

    model_kwargs = {
        "torch_dtype": torch.float16 if DEVICE == "cuda" else torch.float32,
        "trust_remote_code": True,
    }

    # Use flash attention only if on CUDA
    if DEVICE == "cuda":
        model_kwargs["attn_implementation"] = "flash_attention_2"

    model = AutoModelForSeq2SeqLM.from_pretrained(model_name, **model_kwargs).to(DEVICE)

    app.state.tokenizer = tokenizer
    app.state.model = model
    logger.info("Model loaded successfully.")



@app.post("/translate")
def translate(msg: MessageInput, request: Request):

    process = Process([msg.msg])
    batch = process.getBatch()

    tokenizer = request.app.state.tokenizer
    model = request.app.state.model

    inputs = tokenizer(
        batch,
        truncation=True,
        padding="longest",
        return_tensors="pt",
        return_attention_mask=True,
    ).to(DEVICE)

    with torch.no_grad():
        generated_tokens = model.generate(
            input_ids=inputs["input_ids"],
            attention_mask=inputs["attention_mask"],
            use_cache=False,
            min_length=0,
            max_length=256,
            num_beams=5,
            num_return_sequences=1,
        )

    # Decode the generated tokens into text
    with tokenizer.as_target_tokenizer():
        decoded_tokens = tokenizer.batch_decode(
            generated_tokens.detach().cpu().tolist(),
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True,
        )

    translations = process.translate(decoded_tokens)

    return {"data": translations[0]}


