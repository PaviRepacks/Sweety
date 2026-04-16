import scrapy
from itemloaders.processors import TakeFirst, MapCompose, Join
from w3lib.html import remove_tags
import re


def clean_price(value):
    """Extract numeric price from string"""
    if not value:
        return None
    # Remove currency symbols and extract number
    cleaned = re.sub(r'[^\d.,]', '', str(value))
    # Handle different decimal formats
    cleaned = cleaned.replace(',', '')
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def clean_text(value):
    """Clean text fields"""
    if not value:
        return None
    return ' '.join(str(value).split())


def normalize_url(value):
    """Ensure URL is absolute"""
    if not value:
        return None
    value = str(value).strip()
    if not value.startswith('http'):
        return None
    return value


class ProductItem(scrapy.Item):
    """Main product item for e-commerce search engine"""
    
    # Unique identifier
    product_id = scrapy.Field(output_processor=TakeFirst())
    sku = scrapy.Field(output_processor=TakeFirst())
    
    # Basic product info
    name = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    brand = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    category = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    subcategory = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    
    # Description
    description = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=Join(' ')
    )
    short_description = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    
    # Pricing
    price = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    original_price = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    discount_percentage = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    currency = scrapy.Field(output_processor=TakeFirst())
    
    # Availability
    in_stock = scrapy.Field(output_processor=TakeFirst())
    stock_quantity = scrapy.Field(output_processor=TakeFirst())
    
    # Images
    image_urls = scrapy.Field(
        input_processor=MapCompose(normalize_url)
    )
    images = scrapy.Field()
    main_image = scrapy.Field(
        input_processor=MapCompose(normalize_url),
        output_processor=TakeFirst()
    )
    
    # Ratings & Reviews
    rating = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    review_count = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    
    # Specifications
    specifications = scrapy.Field()
    features = scrapy.Field()
    color = scrapy.Field(output_processor=TakeFirst())
    size = scrapy.Field(output_processor=TakeFirst())
    
    # Source information
    source_url = scrapy.Field(
        input_processor=MapCompose(normalize_url),
        output_processor=TakeFirst()
    )
    source_website = scrapy.Field(output_processor=TakeFirst())
    
    # Metadata
    scraped_at = scrapy.Field(output_processor=TakeFirst())
    last_updated = scrapy.Field(output_processor=TakeFirst())
    
    # SEO
    meta_title = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    meta_description = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    
    # Additional fields
    search_keywords = scrapy.Field()
    seller_name = scrapy.Field(output_processor=TakeFirst())
    shipping_info = scrapy.Field(output_processor=TakeFirst())
    delivery_time = scrapy.Field(output_processor=TakeFirst())
