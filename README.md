# PRShop Product Parser

Async product parser demo for collecting product links and exporting detailed product data.

## What it does

- Collects product links from category pages.
- Handles pagination through `rel="next"`.
- Parses product details: title, price, images, description and characteristics.
- Exports results to XML.
- Uses delays and retry handling for more stable scraping.

## Stack

- Python
- asyncio
- aiohttp
- BeautifulSoup
- CSV
- XML

## My role

Implemented link discovery, async page loading, product detail extraction and XML export.

## Run

```bash
pip install -r requirements.txt
python parse_links.py
python parse_products.py
```

`sample_links.csv` is included as a small example of the links stage.

## What I would improve

- Move source URLs and output paths to config.
- Add logging instead of console prints.
- Add validation for required product fields.
- Add CSV/XLSX export in addition to XML.
- Add tests for product detail extraction.
