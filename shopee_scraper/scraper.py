import os
import time
import random
import logging
import pandas as pd
from datetime import datetime

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, StaleElementReferenceException
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("scraper.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

# Configuration

# Thứ tự đề xuất: Lancome → 3CE → Innisfree → LOreal
SHOPS = [
    {"shop_id": 37251933,   "shop_name": "LOreal",    "shop_slug": "lorealparis_officialstore"},
    # {"shop_id": 155343961,  "shop_name": "Innisfree", "shop_slug": "innisfreevietnam_officialstore"},
    # {"shop_id": 1325987084, "shop_name": "Lancome",   "shop_slug": "lancome_officialstore"},
    # {"shop_id": 1362679168, "shop_name": "3CE",       "shop_slug": "3cevn_officialstore"},
]

LIMIT_PRODUCTS = 60     # số sản phẩm tối đa mỗi shop
LIMIT_REVIEWS  = 1000   # số review 1 sao tối đa mỗi sản phẩm
OUTPUT_DIR     = "C:/Users/kinhv/Downloads/HKII_2026/DataMining/Project/shopee_scraper/data"


def init_driver() -> uc.Chrome:
    """Khởi tạo undetected Chrome"""
    options = uc.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--lang=vi")
    options.add_argument("--disable-notifications")
    driver = uc.Chrome(options=options, version_main=145)
    driver.set_script_timeout(30)
    driver.implicitly_wait(5)
    return driver


def scroll_down(driver: uc.Chrome, times: int = 3):
    """
    dùng JS smooth scroll thay vì nhảy cóc.
    """
    for _ in range(times):
        steps = random.randint(5, 9)
        for _ in range(steps):
            px = random.randint(80, 150)
            driver.execute_script(f"window.scrollBy({{top: {px}, behavior: 'smooth'}});")
            time.sleep(random.uniform(0.1, 0.3))
        time.sleep(random.uniform(0.8, 2.0))


def get_product_urls(driver: uc.Chrome, shop: dict) -> list[dict]:
    """
    Mở trang shop → click Tất Cả Sản Phẩm → sort Bán Chạy → lấy trang 1 + trang 2.
    Tối đa 50 sản phẩm (30 trang 1 + 20 trang 2), kể cả sản phẩm hết hàng.
    """
    shop_url  = f"https://shopee.vn/{shop['shop_slug']}"
    shop_name = shop["shop_name"]
    products  = []
    seen_urls = set()

    log.info(f"[{shop_name}] Mở trang shop: {shop_url}")
    driver.get(shop_url)
    time.sleep(random.uniform(4, 6))

    # Click tab Tất Cả Sản Phẩm
    try:
        all_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//span[text()='TẤT CẢ SẢN PHẨM']"))
        )
        driver.execute_script("arguments[0].click();", all_btn)
        time.sleep(random.uniform(2, 3))
        log.info(f"[{shop_name}] Đã click Tất Cả Sản Phẩm")
    except (TimeoutException, NoSuchElementException):
        log.warning(f"[{shop_name}] Không tìm được nút Tất Cả Sản Phẩm, thử tiếp")

    # Scroll xuống để thấy phần sort
    scroll_down(driver, times=3)
    time.sleep(random.uniform(1.5, 2.5))

    # Click Bán Chạy để sort
    try:
        ban_chay = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(@class,'sort-by-options__option')]//span[text()='Bán chạy']")
            )
        )
        driver.execute_script("arguments[0].click();", ban_chay)
        time.sleep(random.uniform(2, 3))
        log.info(f"[{shop_name}] Đã sort Bán Chạy")
    except (TimeoutException, NoSuchElementException):
        log.warning(f"[{shop_name}] Không tìm được nút Bán Chạy, giữ nguyên thứ tự")

    # Lấy sản phẩm từ trang 1 và trang 2
    for page_num in [1, 2]:
        scroll_down(driver, times=5)
        time.sleep(random.uniform(2, 3))

        cards = driver.find_elements(By.CSS_SELECTOR, "div.col-xs-2.shop-collection-view__item")
        for card in cards:
            try:
                a_tag = card.find_element(By.CSS_SELECTOR, "a")
                href  = a_tag.get_attribute("href") or ""
                if not href or href in seen_urls:
                    continue
                seen_urls.add(href)

                try:
                    name = card.find_element(By.CSS_SELECTOR, "div.line-clamp-2").text.strip()
                except NoSuchElementException:
                    name = a_tag.get_attribute("title") or href.split("/")[-1].split("?")[0]

                products.append({"url": href, "product_name": name[:100]})
            except (NoSuchElementException, StaleElementReferenceException):
                continue

        log.info(f"[{shop_name}] Trang {page_num}: {len(products)} sản phẩm")

        # Nếu đã đủ hoặc đang ở trang 2 thì dừng
        if page_num == 2 or len(products) >= LIMIT_PRODUCTS:
            break

        # Click nút trang 2
        try:
            page2_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(@class,'shopee-button-no-outline') and text()='2']")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", page2_btn)
            time.sleep(random.uniform(0.5, 1.0))
            driver.execute_script("arguments[0].click();", page2_btn)
            time.sleep(random.uniform(2, 3))
            log.info(f"[{shop_name}] Chuyển sang trang 2")
        except (TimeoutException, NoSuchElementException):
            log.info(f"[{shop_name}] Không có trang 2, dừng lại")
            break

    log.info(f"[{shop_name}] Tổng: {len(products)} sản phẩm")
    return products[:LIMIT_PRODUCTS]


def click_1star_filter(driver: uc.Chrome) -> int:
    """
    Scroll xuống phần rating rồi click filter 1 Sao.
    Trích xuất tổng số review từ text nút filter — vd: '1 Sao (57)' → 57.
    Trả về 0 nếu không có review hoặc không tìm được filter.
    """
    for pct in [0.3, 0.5, 0.7, 0.85]:
        driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {pct});")
        time.sleep(random.uniform(2, 3))

    try:
        filters = WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "div.product-rating-overview__filter")
            )
        )
        for f in filters:
            text = f.text.strip()
            if "1 Sao" not in text and "1 sao" not in text:
                continue

            total = 0
            try:
                num_str = text.split("(")[-1].replace(")", "").replace(",", "").replace(".", "").strip()
                total   = int(num_str)
            except (ValueError, IndexError):
                total = 0

            if total == 0:
                log.info("Sản phẩm không có review 1 sao, bỏ qua")
                return 0

            classes = f.get_attribute("class") or ""
            if "active" not in classes:
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", f)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", f)
                time.sleep(random.uniform(4, 6))

            log.info(f"Filter 1 sao: {text} → tổng {total} reviews")
            return total

    except TimeoutException:
        pass

    log.warning("Không tìm được filter 1 sao")
    return 0


def parse_review_cards(driver: uc.Chrome, shop_id: int, shop_name: str,
                       product_name: str) -> list[dict]:
    """
    Parse từng review card thành dict.
    Selector div.q2b7Oq, div.YNedDV, div.XYk98l, div.QSiE2A collected from user HTML.
    """
    reviews = []
    cards   = driver.find_elements(By.CSS_SELECTOR, "div.q2b7Oq")
    if not cards:
        log.warning("Không tìm được review card nào")
        return reviews

    for card in cards:
        try:
            try:
                comment = card.find_element(By.CSS_SELECTOR, "div.YNedDV").text.strip()
            except NoSuchElementException:
                continue
            if len(comment) < 3:
                continue

            # Đếm icon sao solid để biết số sao
            stars  = card.find_elements(By.CSS_SELECTOR, "svg.icon-rating-solid")
            rating = len(stars) if stars else 1

            try:
                created_at = card.find_element(By.CSS_SELECTOR, "div.XYk98l").text.strip()
            except NoSuchElementException:
                created_at = ""

            has_image = len(card.find_elements(By.CSS_SELECTOR, "div.rating-media-list__container")) > 0

            try:
                shop_reply = card.find_element(By.CSS_SELECTOR, "div.QSiE2A").text.strip() or None
            except NoSuchElementException:
                shop_reply = None

            try:
                likes = int(card.find_element(By.CSS_SELECTOR, "div.shopee-product-rating__like-count").text.strip() or 0)
            except (NoSuchElementException, ValueError):
                likes = 0

            reviews.append({
                "shop_id":        shop_id,
                "shop_name":      shop_name,
                "product_name":   product_name,
                "rating":         rating,
                "comment":        comment,
                "has_image":      has_image,
                "likes_count":    likes,
                "has_shop_reply": shop_reply is not None,
                "shop_reply":     shop_reply,
                "created_at":     created_at,
                "scraped_at":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })

        except StaleElementReferenceException:
            continue
        except Exception as e:
            log.warning(f"Parse card lỗi: {e}")
            continue

    return reviews


def go_to_next_page(driver: uc.Chrome) -> bool:
    """
    Tìm và click nút Next (>) để sang trang review tiếp theo.
    Return False nếu không có trang tiếp hoặc nút bị disabled.
    """
    try:
        next_btn = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "button.shopee-icon-button--right")
            )
        )
        # Nếu nút bị disabled thì hết trang
        if next_btn.get_attribute("disabled"):
            return False
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", next_btn)
        time.sleep(random.uniform(0.5, 1.0))
        driver.execute_script("arguments[0].click();", next_btn)
        time.sleep(random.uniform(2, 4))
        return True
    except (TimeoutException, NoSuchElementException):
        return False


def get_1star_reviews(driver: uc.Chrome, shop_id: int, shop_name: str,
                      product: dict) -> list[dict]:
    """
    Mở trang sản phẩm, click filter 1 sao, loop qua từng trang review và parse.
    """
    import math
    reviews      = []
    product_url  = product["url"]
    product_name = product["product_name"]

    driver.get(product_url)
    time.sleep(random.uniform(10, 15))

    total_reviews = click_1star_filter(driver)
    if total_reviews == 0:
        log.warning(f"Bỏ qua: {product_name[:50]}")
        return reviews

    reviews_to_get = min(total_reviews, LIMIT_REVIEWS)
    total_pages    = math.ceil(reviews_to_get / 6)
    log.info(f"  Cần lấy {reviews_to_get}/{total_reviews} reviews — {total_pages} trang")

    skip_product = False

    for page in range(total_pages):
        if len(reviews) >= reviews_to_get or skip_product:
            break

        scroll_down(driver, times=4)
        if random.random() < 0.3:
            driver.execute_script("window.scrollBy({top: -300, behavior: 'smooth'});")
            time.sleep(random.uniform(1, 2))
            scroll_down(driver, times=2)
        time.sleep(random.uniform(2, 4))

        cards     = driver.find_elements(By.CSS_SELECTOR, "div.q2b7Oq")
        skip_rows = 0  # reset mỗi trang mới

        for card in cards:
            try:
                try:
                    comment = card.find_element(By.CSS_SELECTOR, "div.YNedDV").text.strip()
                except NoSuchElementException:
                    comment = ""

                if len(comment) < 3:
                    skip_rows += 1
                    if skip_rows > 4:
                        log.info(f"  Trang {page+1}: > 4 review không comment → bỏ sản phẩm")
                        skip_product = True
                        break
                    continue

                stars  = card.find_elements(By.CSS_SELECTOR, "svg.icon-rating-solid")
                rating = len(stars) if stars else 1

                try:
                    created_at = card.find_element(By.CSS_SELECTOR, "div.XYk98l").text.strip()
                except NoSuchElementException:
                    created_at = ""

                has_image = len(card.find_elements(By.CSS_SELECTOR, "div.rating-media-list__container")) > 0

                try:
                    shop_reply = card.find_element(By.CSS_SELECTOR, "div.QSiE2A").text.strip() or None
                except NoSuchElementException:
                    shop_reply = None

                try:
                    likes = int(card.find_element(By.CSS_SELECTOR, "div.shopee-product-rating__like-count").text.strip() or 0)
                except (NoSuchElementException, ValueError):
                    likes = 0

                reviews.append({
                    "shop_id":        shop_id,
                    "shop_name":      shop_name,
                    "product_name":   product_name,
                    "rating":         rating,
                    "comment":        comment,
                    "has_image":      has_image,
                    "likes_count":    likes,
                    "has_shop_reply": shop_reply is not None,
                    "shop_reply":     shop_reply,
                    "created_at":     created_at,
                    "scraped_at":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                })

            except StaleElementReferenceException:
                continue
            except Exception as e:
                log.warning(f"Parse card lỗi: {e}")
                continue

        if skip_product:
            break

        log.info(f"  Trang {page+1}/{total_pages}: {len(cards)} cards | Tổng: {len(reviews)}")

        if total_pages <= 1 or page >= total_pages - 1:
            break

        if not go_to_next_page(driver):
            log.info("Không có trang tiếp theo")
            break

    return reviews


def save_checkpoint(records: list[dict], shop_name: str):
    """Lưu CSV sau mỗi shop — tránh mất data nếu bị gián đoạn giữa chừng."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, f"{shop_name}_1star.csv")
    pd.DataFrame(records).to_csv(path, index=False, encoding="utf-8-sig")
    log.info(f"[{shop_name}] Đã lưu {len(records)} reviews → {path}")


def merge_all_csv():
    """Gộp tất cả CSV từng shop thành 1 file tổng hợp để phân tích."""
    files = [
        os.path.join(OUTPUT_DIR, f)
        for f in os.listdir(OUTPUT_DIR)
        if f.endswith("_1star.csv")
    ]
    if not files:
        return
    df = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in files], ignore_index=True)
    out = os.path.join(OUTPUT_DIR, "all_shops_1star.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    log.info(f"Gộp xong → {out} | Tổng: {len(df)} records")


# Main

if __name__ == "__main__":
    driver = init_driver()

    try:
        driver.get("https://shopee.vn/buyer/login")
        print("\n" + "=" * 60)
        print(">>> Chrome đã mở trang đăng nhập Shopee")
        print(">>> Đăng nhập xong (kể cả xác minh OTP) thì")
        print(">>> Quay lại terminal này và nhấn Enter để tiếp tục...")
        print("=" * 60 + "\n")
        input("Nhấn Enter khi đã đăng nhập xong: ")
        log.info("Bắt đầu scraping...")

        for shop in SHOPS:
            shop_records = []
            products     = get_product_urls(driver, shop)

            if not products:
                log.warning(f"[{shop['shop_name']}] Không lấy được sản phẩm nào. Bỏ qua.")
                continue

            for idx, product in enumerate(products, 1):
                log.info(f"[{shop['shop_name']}] ({idx}/{len(products)}) {product['product_name'][:60]}")
                reviews = get_1star_reviews(
                    driver,
                    shop["shop_id"],
                    shop["shop_name"],
                    product,
                )
                shop_records.extend(reviews)
                log.info(f"  → {len(reviews)} review 1 sao | Tổng shop: {len(shop_records)}")
                time.sleep(random.uniform(20, 35))

            save_checkpoint(shop_records, shop["shop_name"])

        merge_all_csv()
        log.info("Hoàn tất scraping!")

    finally:
        driver.quit()