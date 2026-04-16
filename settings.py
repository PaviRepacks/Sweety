# Scrapy settings for Sweety Shopping Search Engine
# For more information see: https://docs.scrapy.org/en/latest/topics/settings.html

BOT_NAME = "sweety"

SPIDER_MODULES = ["sweety.spiders"]
NEWSPIDER_MODULE = "sweety.spiders"

# ==================== ZYTE CLOUD CONFIGURATION ====================
# Enable Zyte API integration
SCRAPY_ZYTE_API_ENABLED = True

# Your Zyte API key (set via environment variable or here)
# ZYTE_API_KEY = "YOUR_ZYTE_API_KEY_HERE"

# Zyte API configuration
ZYTE_API_TRANSPARENT_MODE = True  # Automatically use Zyte for all requests
ZYTE_API_AUTOMAP_PARAMS = {
    'browserHtml': True,  # Get rendered HTML from browser
    'screenshot': False,  # Don't capture screenshots by default
    'actions': [],
}

# Zyte API default parameters for all requests
ZYTE_API_DEFAULT_PARAMS = {
    'browserHtml': True,
    'javascript': True,
    'httpResponseBody': True,
}

# ==================== CRAWL SETTINGS ====================
# Obey robots.txt rules
ROBOTSTXT_OBEY = False  # Usually False for e-commerce crawling, adjust as needed

# Configure maximum concurrent requests
CONCURRENT_REQUESTS = 16
CONCURRENT_REQUESTS_PER_DOMAIN = 8

# Configure a delay for requests for the same website
DOWNLOAD_DELAY = 1
RANDOMIZE_DOWNLOAD_DELAY = True

# Disable cookies (enabled by default)
COOKIES_ENABLED = True

# Override the default request headers
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
}

# ==================== USER AGENT ROTATION ====================
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# User agent rotation (if not using Zyte)
USER_AGENT_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_1) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
]

# ==================== MIDDLEWARE CONFIGURATION ====================
DOWNLOADER_MIDDLEWARES = {
    # Zyte API middleware (highest priority)
    'scrapy_zyte_api.ScrapyZyteAPIDownloaderMiddleware': 633,
    
    # User agent rotation middleware
    # 'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
    # 'sweety.middlewares.RandomUserAgentMiddleware': 400,
    
    # Retry middleware
    'scrapy.downloadermiddlewares.retry.RetryMiddleware': 550,
    
    # HTTP cache middleware
    'scrapy.downloadermiddlewares.httpcache.HttpCacheMiddleware': 900,
}

SPIDER_MIDDLEWARES = {
    'scrapy_zyte_api.ScrapyZyteAPISpiderMiddleware': 100,
    'sweety.middlewares.SweetySpiderMiddleware': 543,
}

# ==================== ITEM PIPELINES ====================
ITEM_PIPELINES = {
    # Image download pipeline
    'scrapy.pipelines.images.ImagesPipeline': 100,
    
    # Data cleaning and validation pipeline
    'sweety.pipelines.DataCleaningPipeline': 200,
    
    # Duplicate filter pipeline
    'sweety.pipelines.DuplicatesPipeline': 300,
    
    # Price normalization pipeline
    'sweety.pipelines.PriceNormalizationPipeline': 400,
    
    # Database storage pipeline (MongoDB/PostgreSQL/MySQL)
    'sweety.pipelines.DatabasePipeline': 500,
    
    # JSON export pipeline (for backup/testing)
    'sweety.pipelines.JsonExportPipeline': 600,
}

# ==================== IMAGE PIPELINE SETTINGS ====================
IMAGES_STORE = '/home/claude/sweety_crawler/data/images'
IMAGES_URLS_FIELD = 'image_urls'
IMAGES_RESULT_FIELD = 'images'
IMAGES_THUMBS = {
    'small': (50, 50),
    'medium': (200, 200),
    'large': (500, 500),
}
IMAGES_EXPIRES = 90  # Days
IMAGES_MIN_HEIGHT = 100
IMAGES_MIN_WIDTH = 100

# ==================== RETRY SETTINGS ====================
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# ==================== HTTPCACHE SETTINGS ====================
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 86400  # 1 day
HTTPCACHE_DIR = '/home/claude/sweety_crawler/data/httpcache'
HTTPCACHE_IGNORE_HTTP_CODES = [404, 500, 502, 503]
HTTPCACHE_STORAGE = 'scrapy.extensions.httpcache.FilesystemCacheStorage'

# ==================== AUTOTHROTTLE SETTINGS ====================
# Enable and configure the AutoThrottle extension
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0
AUTOTHROTTLE_DEBUG = False

# ==================== DATABASE CONFIGURATION ====================
# MongoDB configuration
MONGODB_URI = "mongodb://localhost:27017"
MONGODB_DATABASE = "sweety_products"
MONGODB_COLLECTION = "products"

# PostgreSQL configuration (alternative)
# POSTGRES_URI = "postgresql://user:password@localhost:5432/sweety_db"

# MySQL configuration (alternative)
# MYSQL_HOST = "localhost"
# MYSQL_PORT = 3306
# MYSQL_USER = "root"
# MYSQL_PASSWORD = "password"
# MYSQL_DB = "sweety_db"

# ==================== EXPORT SETTINGS ====================
FEED_EXPORT_ENCODING = 'utf-8'
FEEDS = {
    '/home/claude/sweety_crawler/data/output/products_%(time)s.jsonl': {
        'format': 'jsonlines',
        'encoding': 'utf-8',
        'store_empty': False,
        'overwrite': False,
        'fields': [
            'product_id', 'name', 'brand', 'category', 'price', 
            'original_price', 'discount_percentage', 'rating', 
            'review_count', 'in_stock', 'source_url', 'source_website',
            'scraped_at'
        ],
    },
}

# ==================== LOGGING ====================
LOG_LEVEL = 'INFO'
LOG_FILE = '/home/claude/sweety_crawler/data/logs/scrapy.log'
LOG_ENCODING = 'utf-8'
LOG_STDOUT = False

# ==================== TELNET CONSOLE ====================
TELNETCONSOLE_ENABLED = False

# ==================== EXTENSIONS ====================
EXTENSIONS = {
    'scrapy.extensions.telnet.TelnetConsole': None,
    'scrapy.extensions.logstats.LogStats': 500,
    'scrapy.extensions.corestats.CoreStats': 500,
}

# ==================== DNS TIMEOUT ====================
DNS_TIMEOUT = 60

# ==================== COMPRESSION ====================
COMPRESSION_ENABLED = True

# ==================== MEMUSAGE EXTENSION ====================
MEMUSAGE_ENABLED = True
MEMUSAGE_LIMIT_MB = 2048
MEMUSAGE_WARNING_MB = 1536

# ==================== CLOSESPIDER ====================
# Stop spider after certain conditions
# CLOSESPIDER_TIMEOUT = 0
# CLOSESPIDER_ITEMCOUNT = 10000
# CLOSESPIDER_PAGECOUNT = 0
# CLOSESPIDER_ERRORCOUNT = 0

# ==================== DEPTH SETTINGS ====================
DEPTH_LIMIT = 5
DEPTH_PRIORITY = 1
DEPTH_STATS_VERBOSE = True

# ==================== REQUEST FINGERPRINTING ====================
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_INDENT = 2

# Set settings whose default value is deprecated to a future-proof value
FEEDS_STORE_EMPTY = False
