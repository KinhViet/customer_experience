import torch
from transformers import AutoTokenizer, AutoModel

print("Torch version:", torch.__version__)
print("Device:", "cpu")

# Lần đầu chạy sẽ download ~500MB model về cache
tokenizer = AutoTokenizer.from_pretrained("vinai/phobert-base-v2")
model = AutoModel.from_pretrained("vinai/phobert-base-v2")
print("PhoBERT load OK")