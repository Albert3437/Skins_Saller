import requests
import time
from loguru import logger


class PriceDumper:
    def __init__(self, api_key):
        self.logger = logger.add("debug_2.log", rotation="10 MB")
        self.PUBLIC_KEY = api_key

    def get_sell_orders(self, item_name):
        endpoint = f"https://market.csgo.com/api/v2/search-item-by-hash-name"
        params = {
        "key": self.PUBLIC_KEY,
        "hash_name": item_name
        }
        try:
            response = requests.get(endpoint, params=params)
            response.raise_for_status()
            data = response.json()
            return data['data']#[0]['price']
        except Exception as e:
            logger.error(f"Error fetching sell orders for {item_name}: {e}")
            return []


    def set_min_price(self, item_id, price):
        endpoint = f"https://market.csgo.com/api/v2/set-price"
        params = {
        "key": self.PUBLIC_KEY,
        "item_id": item_id,
        "price": price,
        "cur": "USD"
        }
        try:
            response = requests.get(endpoint, params=params)
            response.raise_for_status()
            data = response.json()
            logger.info((data, price))
        except Exception as e:
            logger.error(f"Error setting price for item {item_id}: {e}")


    def get_items(self):
        endpoint = f"https://market.csgo.com/api/v2/items"
        params = {
            "key": self.PUBLIC_KEY,
        }
        try:
            response = requests.get(endpoint, params=params)
            response.raise_for_status()
            data = response.json()
            return data['items']
        except Exception as e:
            logger.error(f"Error fetching items: {e}")
            return []


    def set_absolute_min_prices(self):
        items = self.get_items()
        absolute_prices = {}
        for item in items:
            if item['status'] == '1':
                hash_name = item['market_hash_name']
                absolute_prices[hash_name] = float(input(f"Enter absolute min price for {hash_name}: "))*1000
        return absolute_prices
            

    def main(self):
        absolut_prices = self.set_absolute_min_prices()
        while True:
            items = self.get_items()
            for item in items:
                if item['status'] == '1':
                    item_id = int(item['instanceid'])
                    hash_name = item['market_hash_name']
                    sell_orders = self.get_sell_orders(hash_name)

                    for order in sell_orders:
                        
                        sell_order_id = order['instance']
                        sell_order_price = order['price']
                        absolute_min_price = absolut_prices[hash_name]

                        if item_id == sell_order_id:
                            break
                        elif sell_order_price > absolute_min_price:
                            sell_order_price -= 1
                            self.set_min_price(item['item_id'], sell_order_price)
                            time.sleep(1)
                            break
            time.sleep(60)


if __name__ == "__main__":
    price_dumper = PriceDumper()
    price_dumper.main()
