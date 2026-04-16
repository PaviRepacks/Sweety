import random
import logging
from scrapy import signals
from scrapy.exceptions import NotConfigured

logger = logging.getLogger(__name__)


class SweetySpiderMiddleware:
    """Custom spider middleware for Sweety"""
    
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_spider_input(self, response, spider):
        return None

    def process_spider_output(self, response, result, spider):
        for i in result:
            yield i

    def process_spider_exception(self, response, exception, spider):
        pass

    def process_start_requests(self, start_requests, spider):
        for r in start_requests:
            yield r

    def spider_opened(self, spider):
        logger.info(f'Spider opened: {spider.name}')


class RandomUserAgentMiddleware:
    """Rotate user agents"""
    
    def __init__(self, user_agents):
        self.user_agents = user_agents
    
    @classmethod
    def from_crawler(cls, crawler):
        user_agents = crawler.settings.get('USER_AGENT_LIST')
        if not user_agents:
            raise NotConfigured('USER_AGENT_LIST not configured')
        return cls(user_agents)
    
    def process_request(self, request, spider):
        request.headers['User-Agent'] = random.choice(self.user_agents)
