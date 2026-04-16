import scrapy
from itemloaders import ItemLoader
from sweety.items import ProductItem
from urllib.parse import urljoin, urlparse
import json
import re


class GenericSpider(scrapy.Spider):
    """
    Generic e-commerce spider that can crawl any website
    Uses Schema.org Product markup and common e-commerce patterns
    
    Usage:
        scrapy crawl generic -a start_url="https://example.com/search?q=laptop" -a max_pages=5
    """
    
    name = 'generic'
    
    custom_settings = {
        'CONCURRENT_REQUESTS': 8,
        'DOWNLOAD_DELAY': 2,
    }
    
    def __init__(self, start_url=None, search_query='', max_pages=10, *args, **kwargs):
        super(GenericSpider, self).__init__(*args, **kwargs)
        
        if not start_url:
            raise ValueError("start_url is required")
        
        self.start_url = start_url
        self.search_query = search_query
        self.max_pages = int(max_pages)
        self.pages_crawled = 0
        
        # Extract domain
        parsed = urlparse(start_url)
        self.allowed_domains = [parsed.netloc.replace('www.', '')]
        self.base_url = f"{parsed.scheme}://{parsed.netloc}"
    
    def start_requests(self):
        """Start crawling from the provided URL"""
        yield scrapy.Request(
            url=self.start_url,
            callback=self.parse,
            meta={
                'zyte_api_automap': {
                    'browserHtml': True,
                    'javascript': True,
                },
            }
        )
    
    def parse(self, response):
        """Parse page - detect if it's a listing or product page"""
        # Try to detect Schema.org Product
        json_ld = response.css('script[type="application/ld+json"]::text').getall()
        
        has_product = False
        for script in json_ld:
            try:
                data = json.loads(script)
                # Handle both single product and list
                items = data if isinstance(data, list) else [data]
                
                for item in items:
                    if isinstance(item, dict):
                        item_type = item.get('@type', '')
                        if item_type == 'Product':
                            has_product = True
                            yield from self.parse_schema_product(item, response)
            except:
                continue
        
        # If no structured data, try generic selectors
        if not has_product:
            # Check if this looks like a product page
            if self.is_product_page(response):
                yield from self.parse_product_page(response)
            else:
                # Assume it's a listing page
                yield from self.parse_listing_page(response)
    
    def is_product_page(self, response):
        """Heuristic to detect if page is a product page"""
        # Check for common product page indicators
        indicators = [
            response.css('[itemprop="price"]'),
            response.css('.price, .product-price, [class*="price"]'),
            response.css('button:contains("Add to Cart"), button:contains("Buy Now")'),
            response.css('[itemprop="name"][itemprop*="product"]'),
        ]
        return any(indicators)
    
    def parse_listing_page(self, response):
        """Parse product listing/search results page"""
        self.pages_crawled += 1
        
        # Common selectors for product links
        product_selectors = [
            'a[href*="/product/"]',
            'a[href*="/p/"]',
            'a[href*="/item/"]',
            'a[href*="/dp/"]',
            '.product-link',
            '.product a',
            '[class*="product"] a[href]',
        ]
        
        product_links = []
        for selector in product_selectors:
            links = response.css(f'{selector}::attr(href)').getall()
            if links:
                product_links.extend(links)
        
        # Deduplicate
        unique_links = list(dict.fromkeys(product_links))[:20]
        
        for link in unique_links:
            product_url = urljoin(response.url, link)
            
            # Filter out non-product URLs
            if any(x in product_url for x in ['category', 'search', 'cart', 'checkout', 'account']):
                continue
            
            yield scrapy.Request(
                url=product_url,
                callback=self.parse,
                meta={
                    'zyte_api_automap': {
                        'browserHtml': True,
                        'javascript': True,
                    },
                }
            )
        
        # Pagination
        if self.pages_crawled < self.max_pages:
            next_selectors = [
                'a[rel="next"]::attr(href)',
                'a.next::attr(href)',
                'a:contains("Next")::attr(href)',
                'link[rel="next"]::attr(href)',
            ]
            
            for selector in next_selectors:
                next_page = response.css(selector).get()
                if next_page:
                    next_url = urljoin(response.url, next_page)
                    yield scrapy.Request(
                        url=next_url,
                        callback=self.parse,
                        meta={
                            'zyte_api_automap': {
                                'browserHtml': True,
                                'javascript': True,
                            },
                        }
                    )
                    break
    
    def parse_schema_product(self, data, response):
        """Parse product from Schema.org JSON-LD"""
        loader = ItemLoader(item=ProductItem(), response=response)
        
        # Name
        if data.get('name'):
            loader.add_value('name', data['name'])
        
        # Brand
        if data.get('brand'):
            brand = data['brand']
            if isinstance(brand, dict):
                loader.add_value('brand', brand.get('name'))
            else:
                loader.add_value('brand', brand)
        
        # Description
        if data.get('description'):
            loader.add_value('description', data['description'])
        
        # Price
        offers = data.get('offers', {})
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        
        if offers.get('price'):
            loader.add_value('price', offers['price'])
        
        if offers.get('priceCurrency'):
            loader.add_value('currency', offers['priceCurrency'])
        
        # Availability
        availability = offers.get('availability', '')
        if 'InStock' in availability:
            loader.add_value('in_stock', True)
        elif 'OutOfStock' in availability:
            loader.add_value('in_stock', False)
        
        # Rating
        rating = data.get('aggregateRating', {})
        if rating.get('ratingValue'):
            loader.add_value('rating', rating['ratingValue'])
        if rating.get('reviewCount'):
            loader.add_value('review_count', rating['reviewCount'])
        
        # Images
        if data.get('image'):
            images = data['image']
            if isinstance(images, list):
                loader.add_value('image_urls', images)
                loader.add_value('main_image', images[0] if images else None)
            else:
                loader.add_value('image_urls', [images])
                loader.add_value('main_image', images)
        
        # SKU
        if data.get('sku'):
            loader.add_value('sku', data['sku'])
        
        # Source
        loader.add_value('source_url', response.url)
        
        # Search keywords
        if self.search_query:
            loader.add_value('search_keywords', [self.search_query])
        
        yield loader.load_item()
    
    def parse_product_page(self, response):
        """Parse product page using generic selectors"""
        loader = ItemLoader(item=ProductItem(), response=response)
        
        # Try multiple selectors for each field
        
        # Name
        name_selectors = [
            'h1::text',
            '[itemprop="name"]::text',
            '.product-name::text',
            '.product-title::text',
            'meta[property="og:title"]::attr(content)',
        ]
        for selector in name_selectors:
            name = response.css(selector).get()
            if name:
                loader.add_value('name', name)
                break
        
        # Price
        price_selectors = [
            '[itemprop="price"]::attr(content)',
            '[itemprop="price"]::text',
            '.price::text',
            '[class*="price"]::text',
            'meta[property="product:price:amount"]::attr(content)',
        ]
        for selector in price_selectors:
            price = response.css(selector).get()
            if price:
                loader.add_value('price', price)
                break
        
        # Currency
        currency = response.css('[itemprop="priceCurrency"]::attr(content)').get()
        if currency:
            loader.add_value('currency', currency)
        else:
            loader.add_value('currency', 'INR')
        
        # Description
        desc_selectors = [
            '[itemprop="description"]::text',
            '.product-description::text',
            'meta[name="description"]::attr(content)',
        ]
        for selector in desc_selectors:
            desc = response.css(selector).getall()
            if desc:
                loader.add_value('description', desc)
                break
        
        # Images
        image_selectors = [
            '[itemprop="image"]::attr(src)',
            '[itemprop="image"]::attr(content)',
            'meta[property="og:image"]::attr(content)',
            '.product-image img::attr(src)',
        ]
        for selector in image_selectors:
            images = response.css(selector).getall()
            if images:
                loader.add_value('image_urls', images)
                loader.add_value('main_image', images[0])
                break
        
        # Brand
        brand = response.css('[itemprop="brand"]::text, meta[property="product:brand"]::attr(content)').get()
        if brand:
            loader.add_value('brand', brand)
        
        # Rating
        rating = response.css('[itemprop="ratingValue"]::text, [itemprop="ratingValue"]::attr(content)').get()
        if rating:
            loader.add_value('rating', rating)
        
        # Source
        loader.add_value('source_url', response.url)
        
        # Search keywords
        if self.search_query:
            loader.add_value('search_keywords', [self.search_query])
        
        yield loader.load_item()
