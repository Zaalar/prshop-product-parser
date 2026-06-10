import asyncio
import aiohttp
from bs4 import BeautifulSoup
import csv
from urllib.parse import urljoin

URLS_TO_PARSE = [
    "https://prshop.by/g10797088-kamery-agregaty"
]

BASE_URL = "https://prshop.by"
CSV_FILENAME = "kamery_agregaty_links.csv"
CONCURRENCY_LIMIT = 5  # Шаг (concurrency) = 5


all_links = set()
visited_pages = set()

async def worker(name, session, queue):
    while True:
        url = await queue.get()
        if url in visited_pages:
            queue.task_done()
            continue
            
        visited_pages.add(url)
        print(f"[{name}] Fetching: {url}")
        
        try:
            async with session.get(url, timeout=15) as response:
                response.raise_for_status()
                html = await response.text()
                
                soup = BeautifulSoup(html, 'html.parser')
                
                # Парсинг ссылок на товары
                for a in soup.select('a.cs-goods-title'):
                    href = a.get('href')
                    if href:
                        all_links.add(urljoin(BASE_URL, href))
                        
                # Поиск следующей страницы пагинации
                next_page_link = soup.find('link', rel='next')
                if next_page_link and next_page_link.get('href'):
                    next_url = urljoin(BASE_URL, next_page_link.get('href'))
                    if next_url not in visited_pages:
                        await queue.put(next_url)
                        
        except Exception as e:
            print(f"[{name}] Error fetching {url}: {e}")
            
        queue.task_done()

async def main():
    queue = asyncio.Queue()
    
    # Добавляем стартовые URL в очередь
    for url in URLS_TO_PARSE:
        await queue.put(url)
    
    # Использование aiohttp для асинхронных запросов
    async with aiohttp.ClientSession() as session:
        # Создаем worker-задачи
        tasks = []
        for i in range(CONCURRENCY_LIMIT):
            task = asyncio.create_task(worker(f"Worker-{i+1}", session, queue))
            tasks.append(task)
        
        # Ждем завершения обработки всей очереди
        await queue.join()
        
        # Отменяем worker'ов после того, как очередь пуста
        for task in tasks:
            task.cancel()

    print(f"Total unique product links found: {len(all_links)}")
    
    # Сохраняем в CSV
    with open(CSV_FILENAME, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["Product Link"])
        for link in all_links:
            writer.writerow([link])
            
    print(f"Links have been saved to {CSV_FILENAME}")

if __name__ == "__main__":
    # В Windows могут быть проблемы с закрытием цикла событий, устанавливаем правильную политику
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(main())
