import json
import hashlib
import logging
from datetime import datetime
from urllib.parse import urlparse
from scrapy.exceptions import DropItem
from itemadapter import ItemAdapter

logger = logging.getLogger(__name__)

try:
    import pymongo
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    logger.warning("pymongo not installed. MongoDB pipeline will be disabled.")


class DataCleaningPipeline:
    """Clean and validate product data"""
    
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        
        adapter['scraped_at'] = datetime.now().isoformat()
        
        if adapter.get('name'):
            adapter['name'] = adapter['name'].strip()
            if len(adapter['name']) < 3:
                raise DropItem(f"Product name too short: {adapter['name']}")
        else:
            raise DropItem("Missing product name")
        
        if not adapter.get('price'):
            logger.warning(f"Missing price for product: {adapter.get('name')}")
        
        if adapter.get('price') and adapter.get('original_price'):
            original = float(adapter['original_price'])
            current = float(adapter['price'])
            if original > current:
                discount = ((original - current) / original) * 100
                adapter['discount_percentage'] = round(discount, 2)
        
        if adapter.get('source_url'):
            parsed_url = urlparse(adapter['source_url'])
            adapter['source_website'] = parsed_url.netloc.replace('www.', '')
        
        if not adapter.get('product_id'):
            if adapter.get('source_url'):
                hash_input = adapter['source_url']
            else:
                hash_input = f"{adapter.get('name', '')}_{adapter.get('brand', '')}_{adapter.get('source_website', '')}"
            
            adapter['product_id'] = hashlib.md5(hash_input.encode()).hexdigest()
        
        if 'in_stock' in adapter:
            if isinstance(adapter['in_stock'], str):
                adapter['in_stock'] = adapter['in_stock'].lower() in ['true', 'yes', 'in stock', '1', 'available']
        
        if adapter.get('rating'):
            rating = float(adapter['rating'])
            if rating > 5:
                adapter['rating'] = round(rating / 2, 2)
        
        return item


class DuplicatesPipeline:
    """Filter duplicate products"""
    
    def __init__(self):
        self.ids_seen = set()
    
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        product_id = adapter.get('product_id')
        
        if product_id in self.ids_seen:
            raise DropItem(f"Duplicate item found: {product_id}")
        else:
            self.ids_seen.add(product_id)
            return item


class PriceNormalizationPipeline:
    """Normalize prices"""
    
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        
        if not adapter.get('currency'):
            adapter['currency'] = 'INR'
        
        for price_field in ['price', 'original_price']:
            if adapter.get(price_field):
                try:
                    adapter[price_field] = float(adapter[price_field])
                except (ValueError, TypeError):
                    logger.warning(f"Invalid {price_field}: {adapter.get(price_field)}")
                    adapter[price_field] = None
        
        return item


class DatabasePipeline:
    """Store products in MongoDB"""
    
    def __init__(self, mongo_uri, mongo_db, mongo_collection):
        self.mongo_uri = mongo_uri
        self.mongo_db = mongo_db
        self.mongo_collection = mongo_collection
        self.client = None
        self.db = None
    
    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            mongo_uri=crawler.settings.get('MONGODB_URI'),
            mongo_db=crawler.settings.get('MONGODB_DATABASE', 'sweety_products'),
            mongo_collection=crawler.settings.get('MONGODB_COLLECTION', 'products')
        )
    
    def open_spider(self, spider):
        if not MONGODB_AVAILABLE:
            logger.warning("MongoDB pipeline disabled - pymongo not installed")
            return
        
        try:
            self.client = pymongo.MongoClient(self.mongo_uri)
            self.db = self.client[self.mongo_db]
            
            self.db[self.mongo_collection].create_index([
                ('name', pymongo.TEXT),
                ('brand', pymongo.TEXT),
                ('category', pymongo.TEXT),
                ('description', pymongo.TEXT)
            ])
            self.db[self.mongo_collection].create_index('product_id', unique=True)
            self.db[self.mongo_collection].create_index('price')
            self.db[self.mongo_collection].create_index('brand')
            self.db[self.mongo_collection].create_index('category')
            
            logger.info(f"Connected to MongoDB: {self.mongo_db}.{self.mongo_collection}")
        except Exception as e:
            logger.warning(f"Could not connect to MongoDB: {e}")
    
    def close_spider(self, spider):
        if self.client:
            self.client.close()
    
    def process_item(self, item, spider):
        if self.db is None:
            return item
        
        try:
            adapter = ItemAdapter(item)
            self.db[self.mongo_collection].update_one(
                {'product_id': adapter['product_id']},
                {'$set': dict(adapter)},
                upsert=True
            )
        except Exception as e:
            logger.error(f"Error storing item: {e}")
        
        return item


class JsonExportPipeline:
    """Export to JSONL"""
    
    def __init__(self):
        self.file = None
        self.items_count = 0
    
    def open_spider(self, spider):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'/home/claude/sweety_crawler/data/output/products_{spider.name}_{timestamp}.jsonl'
        self.file = open(filename, 'w', encoding='utf-8')
    
    def close_spider(self, spider):
        if self.file:
            self.file.close()
            logger.info(f"Exported {self.items_count} items")
    
    def process_item(self, item, spider):
        if self.file:
            line = json.dumps(dict(ItemAdapter(item)), ensure_ascii=False) + "\n"
            self.file.write(line)
            self.items_count += 1
        return item
