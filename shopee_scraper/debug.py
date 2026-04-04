import os
import requests
import json
from dotenv import load_dotenv

load_dotenv("C:/Users/kinhv/Downloads/HKII_2026/DataMining/Project/shopee_scraper/Shopee_API_finalll.env")

COOKIE       = os.getenv("SHOPEE_COOKIE", "").strip(";").strip()
CSRF         = os.getenv("SHOPEE_CSRF", "").strip()
AF_ENC_DAT   = os.getenv("AF_AC_ENC_DAT", "")
AF_ENC_TOKEN = os.getenv("AF_AC_ENC_SZ_TOKEN", "")
SAP_RI       = os.getenv("X_SAP_RI", "")
SAP_SEC      = os.getenv("X_SAP_SEC", "")

headers = {
    "User-Agent":         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "Accept":             "application/json",
    "Accept-Language":    "vi,vi-VN;q=0.9,en;q=0.8",
    "Accept-Encoding":    "gzip, deflate, br, zstd",
    "Content-Type":       "application/json",
    "Referer":            "https://shopee.vn/innisfreevietnam_officialstore",
    "Origin":             "https://shopee.vn",
    "Cookie":             COOKIE,
    "X-Csrftoken":        CSRF,
    "X-Api-Source":       "pc",
    "X-Shopee-Language":  "vi",
    "X-Requested-With":   "XMLHttpRequest",
    "X-Shopbff-Version":  "2026020600",
    "X-Sz-Sdk-Version":   "1.12.33",
    "Af-Ac-Enc-Dat":      AF_ENC_DAT,
    "Af-Ac-Enc-Sz-Token": AF_ENC_TOKEN,
    "X-Sap-Ri":           SAP_RI,
    "X-Sap-Sec":          SAP_SEC,
    "Sec-Ch-Ua":          '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
    "Sec-Ch-Ua-Mobile":   "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest":     "empty",
    "Sec-Fetch-Mode":     "cors",
    "Sec-Fetch-Site":     "same-origin",
}

params = {
    "shopid":              155343961,
    "limit":               30,
    "offset":              0,
    "order":               "desc",
    "sort_by":             "pop",
    "filter_sold_out":     1,
    "use_case":            4,
    "item_card_use_scene": "search_items_popular",
}

url = "https://shopee.vn/api/v4/shop/search_items"

print("=" * 60)
print(f"Đang gọi: {url}")
print(f"COOKIE loaded: {'YES' if COOKIE else 'NO'}")
print(f"AF_ENC_DAT loaded: {'YES' if AF_ENC_DAT else 'NO'}")
print(f"SAP_SEC loaded: {'YES' if SAP_SEC else 'NO'}")
print("=" * 60)

resp = requests.get(url, params=params, headers=headers, timeout=15)

print(f"Status code: {resp.status_code}")
print(f"Response headers: {dict(resp.headers)}")
print("-" * 60)

try:
    data = resp.json()
    print("Response JSON (top-level keys):", list(data.keys()))
    print(json.dumps(data, indent=2, ensure_ascii=False)[:3000])
except Exception as e:
    print("Không parse được JSON:", e)
    print("Raw response:", resp.text[:1000])
