import asyncio
import aiohttp
from bs4 import BeautifulSoup
import csv
import os
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
from xml.dom import minidom
import random

INPUT_CSV = "kamery_agregaty_links.csv"
OUTPUT_XML = "kamery_agregaty_detailed_data.xml"
CONCURRENCY_LIMIT = 1
BASE_URL = "https://prshop.by"

async def fetch_product_page(session, url, semaphore):
    async with semaphore:
        retries = 3
        for attempt in range(retries):
            print(f"Fetching product details: {url} (Attempt {attempt+1}/{retries})")
            try:
                # Добавим случайную задержку перед запросом, чтобы сымитировать человека
                await asyncio.sleep(random.uniform(2.0, 5.0))
                async with session.get(url, timeout=20) as response:
                    if response.status == 429:
                        print(f"Rate limited (429) for {url}. Waiting 15 seconds...")
                        await asyncio.sleep(15)
                        continue
                    response.raise_for_status()
                    html = await response.text()
                    return html, url
            except Exception as e:
                print(f"Error fetching {url}: {e}")
                await asyncio.sleep(2)  # Дополнительная задержка при ошибке
        return None, url

def parse_product_details(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Название
    name_elem = soup.select_one('[data-qaid="product_name"]')
    name = name_elem.get_text(strip=True) if name_elem else "N/A"
    
    # 2. Цена
    price_elem = soup.select_one('[data-qaid="product_price"]')
    price = price_elem.get_text(strip=True) if price_elem else "N/A"
    
    # 3. Картинки (собираем все из указанного блока)
    image_links = []
    for img in soup.select('.cs-image-holder__image-link img'):
        img_src = img.get('src')
        if img_src:
            # Можно очистить от превью-префиксов для получения оригинала, если нужно
            # Но берем как есть в разметке
            image_links.append(img_src)
    images_str = ", ".join(list(set(image_links))) # Убираем дубли
    
    # 4. Описание
    desc_elem = soup.select_one('[data-qaid="product_description"]')
    description = desc_elem.get_text(separator="\n", strip=True) if desc_elem else "N/A"
    
    # 5. Характеристики
    characteristics = []
    char_table = soup.select_one('table.b-product-info')
    if char_table:
        for tr in char_table.find_all('tr'):
            cells = tr.find_all(['td', 'th'])
            if len(cells) == 2:
                key = cells[0].get_text(strip=True)
                val = cells[1].get_text(strip=True)
                characteristics.append(f"{key}: {val}")
            elif len(cells) == 1:
                characteristics.append(f"--- {cells[0].get_text(strip=True)} ---")
    chars_str = "\n".join(characteristics)
    
    # 6. Спецификации (файлы)
    spec_links = []
    specs_block = soup.select('ul[data-qaid="specs_block"] a')
    for a in specs_block:
        href = a.get('href')
        if href:
            spec_links.append(urljoin(BASE_URL, href))
    specs_str = ", ".join(spec_links)
    
    return {
        "URL": url,
        "Name": name,
        "Price": price,
        "Images": images_str,
        "Description": description,
        "Characteristics": chars_str,
        "Specifications": specs_str
    }

async def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found. Please run the link parser first.")
        return

    # Читаем ссылки из CSV
    urls = []
    with open(INPUT_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader) # Пропускаем заголовок
        for row in reader:
            if row:
                urls.append(row[0])

    print(f"Loaded {len(urls)} URLs to parse.")
    
    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
    results_data = []

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        tasks = [fetch_product_page(session, url, semaphore) for url in urls]
        
        pages = await asyncio.gather(*tasks)
        
        for html, url in pages:
            if html:
                details = parse_product_details(html, url)
                results_data.append(details)
            else:
                print(f"Skipping {url} due to fetch error.")

    # Сохраняем результат в XML
    root = ET.Element("Products")
    for item in results_data:
        product_elem = ET.SubElement(root, "Product")
        for key, val in item.items():
            child = ET.SubElement(product_elem, key)
            child.text = str(val) if val is not None else ""
            
    xmlstr = minidom.parseString(ET.tostring(root, encoding='utf-8')).toprettyxml(indent="    ", encoding="utf-8")
    
    with open(OUTPUT_XML, mode='wb') as f:
        f.write(xmlstr)

    print(f"Successfully saved detailed data for {len(results_data)} products to {OUTPUT_XML}")

if __name__ == "__main__":
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
