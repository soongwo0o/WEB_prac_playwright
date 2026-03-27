import time
import sqlite3
from datetime import datetime
from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError
import pandas as pd

def save_gmarket_bestsellers_html():    
    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(headless=False)
        page : Page = browser.new_page()
        url = "https://www.gmarket.co.kr/n/best"
        page.goto(url, wait_until="networkidle")
        
        for _ in range(5):
            page.keyboard.press(key="PageDown")
            time.sleep(0.5)
            
        html_contents: str = page.content()
        with open("gmarketBestSellers.html", "w", encoding="utf-8") as f:
            f.write(html_contents)
        
def scrap_gmarket_bestsellers():
    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(headless=False)
        page: Page = browser.new_page()
        url = "https://www.gmarket.co.kr/n/best"

        print("G마켓 베스트로 이동중")
        try:
            page.goto(url, wait_until="networkidle", timeout= 10000)
        except TimeoutError:
            print("시간초과")
        
        print("스크롤을 내려 데이터 로드")
        for _ in range(5):
            page.keyboard.press(key="PageDown")
            time.sleep(0.2)
        
        items = page.locator(selector="div.box__best-list > ul > li").all()
        print(f"{len(items)}개의 아이템 탐색")
        # print(type(items[0]))
        
        all_products = []
        for i, item in enumerate(items[:]):
            rankLocator = item.locator("span.box__label-rank")
            titleLocator = item.locator("p.box__item-title")
            if rankLocator.count() == 0 or titleLocator.count() == 0 :
                print(f"{i} : 상품정보가 없는 항목 건너뜀")
                continue
        
            rank = None
            title = None
            originalPrice = None
            salePrice = None
            
            try:
                rank = item.locator(selector_or_locator="span.box__label-rank").inner_text()
                title = item.locator(selector_or_locator="p.box__item-title").inner_text()
                
                originalPriceElement = item.locator(selector_or_locator="div.box__price-original > span.text.text__value")
                
                if originalPriceElement.count() > 0:
                    originalPrice = originalPriceElement.inner_text()
                
                salePrice = item.locator(selector_or_locator="div.box__price-seller > span.text.text__value").inner_text()
            except Exception as e:
                print(f"{i}번째 상품 추출 실패 / error code : {e}")
                
            all_products.append({
                "순위" : rank,
                "상품명" : title,
                "원가" : originalPrice,
                "판매가" : salePrice
            })        
            
        return all_products

if __name__ == "__main__":
    allProducts = scrap_gmarket_bestsellers()
    if allProducts:
        df = pd.DataFrame(allProducts)
        
        # 데이터 정제 : str상태인 판매가, 원가를 정수로 변환
        df["판매가"] = df["판매가"].str.replace(',', '').astype(int)
        
        df["원가"] = df["원가"].str.replace(',', '')
        df["원가"] = pd.to_numeric(df["원가"], errors="coerce")
        df["원가"] = df["원가"].fillna(df["판매가"]).astype(int)
        
        df["수집날짜"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # 정제한 dataframe을 db로 저장
        conn = sqlite3.connect("Gmarket_price.db") # Gmarket_price.db 생성 
        df.to_sql(name="Gmarket_price", con=conn, if_exists="append" , index=False) # 데이터 전달
        
        query = "SELECT * FROM Gmarket_price LIMIT 20"
        saved_pd = pd.read_sql(query, conn)
        print(saved_pd)
        
        conn.close()
        
        # df.to_csv("Gmarket_bestseller.csv", index=False, encoding="utf-8-sig")
        # print("상품 정보를 csv로 저장")
    else:
        print("상품정보를 찾을 수 없음")
        
        