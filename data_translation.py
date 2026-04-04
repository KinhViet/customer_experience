import pandas as pd
from google import genai
from google.genai import types
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
import json
import time
import os


# Gemini 2.5 Flash Config

GOOGLE_API_KEY = "..." # fill in the blank with your API key

# My current file address, you can change it to your own address
INPUT_FILE  = "..."
OUTPUT_FILE = "C:/Users/kinhv/Downloads/HKII_2026/DataMining/Project/shopee_scraper/data/all_shops_1stars_labeled.csv"

MODEL_NAME  = "gemini-2.5-flash" 
BATCH_SIZE  = 20  # the number of comments send to API each time
MAX_WORKERS = 4   # numbers of threads


# Initiate new Client SDK with API key
client = genai.Client(api_key=GOOGLE_API_KEY)

LABELS = [
    "1. Chất lượng sản phẩm kém",
    "2. Hộp méo / sản phẩm hỏng / rò rỉ",
    "3. Giao hàng chậm",
    "4. Hàng không giống mô tả / quảng cáo",
    "5. Gây kích ứng da",
    "6. Giao thiếu hàng hoặc sai sản phẩm",
    "7. Dịch vụ chăm sóc khách hàng kém",
    "8. Sản phẩm giá cao không xứng với giá tiền",
    "9. Khác / Không rõ"
]

SYSTEM_PROMPT = f"""
Bạn là chuyên gia phân tích dữ liệu TMĐT. Tôi sẽ gửi cho bạn một danh sách các comment đánh giá 1 sao.
Nhiệm vụ: Phân loại từng comment vào ĐÚNG 1 nhãn trong danh sách sau:
{json.dumps(LABELS, ensure_ascii=False)}

Yêu cầu đầu ra: Trả về duy nhất một mảng JSON chứa các object, mỗi object có cấu trúc:
[
  {{
    "label": "tên nhãn",
    "reason": "giải thích ngắn gọn"
  }}
]
Lưu ý: Thứ tự kết quả trong mảng JSON phải khớp hoàn toàn với thứ tự comment đầu vào. 
Trả về JSON thuần, không bao gồm ký tự ```json hay Markdown.
"""

def process_batch(batch_tuple):
    indices, comments = batch_tuple
    prompt = f"{SYSTEM_PROMPT}\n\nDanh sách comment:\n"
    for idx, cmt in enumerate(comments):
        prompt += f"{idx+1}. {cmt}\n"
    
    # Retry logic if API error occurs, with exponential backoff
    for attempt in range(4): 
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                )
            )
            # Stop 1s to avoid hitting rate limits
            time.sleep(1) 
            return indices, json.loads(response.text)
        except Exception as e:
            wait_time = (attempt + 1) * 7
            print(f"\n[!] Đang xử lý lỗi {e}. Thử lại sau {wait_time}s...")
            time.sleep(wait_time)
            
    return indices, [{"label": "9. Khác / Không rõ", "reason": "Lỗi API"}] * len(comments)

def main():
    if not os.path.exists(INPUT_FILE):
        print("Không tìm thấy file input! Kiểm tra lại đường dẫn.")
        return

    df = pd.read_csv(INPUT_FILE)
    print(f"Tổng số dòng cần xử lý: {len(df)}")
    
    # Separate the data into batches for parallel processing
    batches = []
    for i in range(0, len(df), BATCH_SIZE):
        batch_df = df.iloc[i : i + BATCH_SIZE]
        batches.append((batch_df.index.tolist(), batch_df['comment'].fillna("").tolist()))

    results_map = {}
    print(f"Đang chạy với {MAX_WORKERS} luồng song song.")
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Processing bars
        for indices, results in tqdm(executor.map(process_batch, batches), total=len(batches)):
            if isinstance(results, list):
                for i, res in enumerate(results):
                    if i < len(indices):
                        results_map[indices[i]] = res

    # Send the results back to the dataframe
    df['label'] = [results_map.get(i, {}).get('label', '9. Khác / Không rõ') for i in df.index]
    df['reason'] = [results_map.get(i, {}).get('reason', '') for i in df.index]

    # Saving results to csv with UTF-8-sig encoding to preserve Vietnamese characters
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"\nĐã xong. Kết quả đã được lưu vào {OUTPUT_FILE}")

if __name__ == "__main__":
    main()