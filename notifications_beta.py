import requests
import time
import telebot
from loguru import logger


class PriceDumper:
    def __init__(self, api_key):
        self.logger = logger.add("debug_2.log", rotation="10 MB")
        self.PUBLIC_KEY = api_key
        self.BOT_TOKEN = "Enter_Your_Telegram_Bot_Token_Here"  # <<< Вставь сюда токен своего бота
        self.USER_ID = "Enter_Your_Telegram_User_ID_Here"  # <<< Вставь сюда свой USER ID в телеграмме


    def _request(self, request, **kwargs):
        for _ in range(5):
            try:
                response = request(**kwargs)
                response.raise_for_status()
                data = response.json()
                return data
            except Exception as e:
                logger.error(f"{e}")
            time.sleep(2)


    def get_sell_orders(self, item_name):
        url = f"https://market.csgo.com/api/v2/search-item-by-hash-name"
        params = {"key": self.PUBLIC_KEY, "hash_name": item_name}
        data = self._request(requests.get, url=url, params=params)
        return data['data']


    def set_min_price(self, item_id, price):
        url = f"https://market.csgo.com/api/v2/set-price"
        params = {"key": self.PUBLIC_KEY, "item_id": item_id, "price": price, "cur": "USD"}
        data = self._request(requests.get, url=url, params=params)
        logger.info((data, price))
        return data


    def get_items(self):
        url = f"https://market.csgo.com/api/v2/items"
        params = {"key": self.PUBLIC_KEY}
        data = self._request(requests.get, url=url, params=params)
        return data['items']


    def ping(self):
        cookies = 'Enter_Your_SteamLoginSecure_Cookie_Here'  # <<< Вставь сюда свой steamLoginSecure cookie
        steam_url = 'https://steamcommunity.com/pointssummary/ajaxgetasyncconfig'
        url = "https://market.csgo.com/api/v2/ping-new"
        headers = {'Cookie': f'steamLoginSecure={cookies};'}
        steam_token = self._request(requests.get, headers=headers, url=steam_url)
        print(steam_token)
        params = {"key": self.PUBLIC_KEY}
        json = {"access_token": steam_token['data']['webapi_token']}
        data = self._request(requests.post, url=url, params=params, json=json)
        print(data)
        return data
    
    def get_history(self):
        url = "https://market.csgo.com/api/v2/history"
        params = {"key": self.PUBLIC_KEY}
        data = self._request(requests.get, url=url, params=params)
        return data['data']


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
        old_data = []
        n = 0
        price_step = 1

        while True:
            history = self.get_history()
            for item in history:
                if item not in old_data and n > 0:
                    try:
                        bot = telebot.TeleBot(self.BOT_TOKEN)
                        message_text = f"🎉 Продажа! {item['market_hash_name']}"
                        bot.send_message(self.USER_ID, message_text)
                    except Exception as e:
                        self.logger.error(f"❌ Произошла ошибка: {e}")
            n+=1
            old_data = history
            time.sleep(1)


            items = self.get_items()
            for item in items:
                if item['status'] == '1':
                    item_id = int(item['instanceid'])
                    hash_name = item['market_hash_name']
                    item_price = item['price']*1000
                    sell_orders = self.get_sell_orders(hash_name)

                    for order in sell_orders:
                        sell_order_id = order['instance']
                        sell_order_price = order['price']
                        absolute_min_price = absolut_prices[hash_name]

                        if item_id == sell_order_id:
                            continue
                        elif sell_order_price-item_price == price_step:
                            break
                        elif sell_order_price > absolute_min_price:
                            sell_order_price -= price_step
                            self.set_min_price(item['item_id'], sell_order_price)
                            time.sleep(1)
                            break
            time.sleep(60)





def sell_notifications(api_key):
    old_data = []
    BOT_TOKEN = "Enter_Your_Telegram_Bot_Token_Here"  # <<< Вставь сюда токен своего бота
    USER_ID = "Enter_Your_Telegram_User_ID_Here"  # <<< Вставь сюда свой USER ID в телеграмме
    n = 0
    url = "https://market.csgo.com/api/v2/history"
    params = {"key": api_key}
    while True:
        try:
            try:
                response = requests.get(url, params=params)
                response.raise_for_status()
                data = response.json()['data']
            except requests.RequestException as e:
                print(f"Ошибка при запросе истории: {e}")

            for item in data:
                if item not in old_data:
                    print(item)
                    if n > 0:
                        try:
                            bot = telebot.TeleBot(BOT_TOKEN)
                            message_text = f"🎉 Продажа! {item['market_hash_name']}"
                            bot.send_message(USER_ID, message_text)
                        except Exception as e:
                            print(f"❌ Произошла ошибка: {e}")
        except Exception as e:
            print(f"❌ Произошла ошибка: {e}")
        n+=1
        old_data = data
        time.sleep(60)



if __name__ == "__main__":
    api_key = 'Enter_Your_API_Key_Here'  # <<< Вставь сюда свой API ключ
    price_dumper = PriceDumper(api_key)
    price_dumper.ping()