import requests
import time
import telebot
from loguru import logger
import subprocess

api_key = 'Enter_your_api_key_here'
BOT_TOKEN = "Enter_your_bot_token_here"  # <<< Вставь сюда токен своего бота
USER_ID = "Enter_your_user_id_here"
# Демо код #
#__________________________________________________________________________________________________________________________________#
#
# Рабочий код #

class ASFManager:
    def __init__(self):
        self.logger = logger.add("debug_asf.log", rotation="10 MB")

    def start_asf(self):
        ASF_PATH = '/home/albert/asf'            # Путь к папке, где лежит ArchiSteamFarm
        ASF_EXECUTABLE = './ArchiSteamFarm'      # Имя исполняемого файла
        try:
            asf_process = subprocess.Popen([ASF_EXECUTABLE], cwd=ASF_PATH)
            print(f"Процесс ASF запущен с PID: {asf_process.pid}")
        except Exception as e:
            print(f"Неизвестная ошибка при запуске ASF: {e}")
            return
        time.sleep(15)
        bot_name = "main_account"
        url = f'http://127.0.0.1:1242/Api/Bot/{bot_name}/Pause'
        json={
            "Permanent": True
        }
        try:
            response = requests.post(url, json=json)
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Ошибка при паузе бота ASF: {e}")
        

    def confirmations_request(self):
        BOT_NAME = "main_account"
        endpoint_url = f"http://127.0.0.1:1242/Api/Bot/{BOT_NAME}/TwoFactorAuthentication/Confirmations"
        try:
            response = requests.get(endpoint_url)
            response.raise_for_status()
            logger.info(f"Пришли подтверждения: {response.json()}")
        except Exception as e:
            logger.error(f"Ошибка подтверждений: {e}")


    def accept_confirmations_request(self):
        COMMAND = "2faok main_account"
        asf_url = "http://127.0.0.1:1242/Api/Command"
        payload = {"Command": COMMAND}
        try:
            response = requests.post(asf_url, json=payload)
            response.raise_for_status()
            logger.info(f"Принято: {response.json()}")
        except Exception as e:
            logger.error(f"Ошибка принятия: {e}")



class PriceDumper:
    def __init__(self, api_key):
        self.logger = logger.add("debug_2.log", rotation="10 MB")
        self.PUBLIC_KEY = api_key
        self.BOT_TOKEN = BOT_TOKEN  # <<< Вставь сюда токен своего бота
        self.USER_ID = USER_ID
        self.asf_manager = ASFManager()
        self.SECURE_COOKIE = 'Enter_your_steam_login_secure_cookie_here'  # <<< Вставь сюда свой steamLoginSecure cookie
        self.old_time = 0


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


    def get_history(self):
        url = "https://market.csgo.com/api/v2/history"
        params = {"key": self.PUBLIC_KEY}
        data = self._request(requests.get, url=url, params=params)
        return data['data']


    def ping(self):
        sec_in_day = 80000

        steam_url = 'https://steamcommunity.com/pointssummary/ajaxgetasyncconfig'
        url = "https://market.csgo.com/api/v2/ping-new"
        headers = {'Cookie': f'steamLoginSecure={self.SECURE_COOKIE};'}
        
        if time.time() - self.old_time > sec_in_day:
            self.steam_token = self._request(requests.get, headers=headers, url=steam_url)['data']['webapi_token']
            logger.info("Обновлен steam_token")
            self.old_time = time.time()
        
        params = {"key": self.PUBLIC_KEY}
        json = {"access_token": self.steam_token}
        data = self._request(requests.post, url=url, params=params, json=json)
        return data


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
        self.asf_manager.start_asf()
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
                        if not item['settlement']:
                            time.sleep(20)
                            self.asf_manager.confirmations_request()
                            self.asf_manager.accept_confirmations_request()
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
                            sell_order_price -= 1
                            self.set_min_price(item['item_id'], sell_order_price)
                            time.sleep(1)
                            break
            if n % 3 == 0:
                self.ping()
            time.sleep(60)

if __name__ == "__main__":
    # НАДО ЗАДОКУМЕНТИРОВАТЬ
    # НАДО ДОБАВИТЬ ОТКЛЮЧЕНИЕ ДЕМПИНГА ОТДЕЛЬНЫХ СКИНОВ
    api_key = 'api_key' 
    price_dumper = PriceDumper(api_key)
    price_dumper.main()
