import requests

def get_my_ip():
    try:
        response = requests.get('https://api.ipify.org', timeout=10)
        my_ip = response.text.strip()
        print(f"Ваш внешний IP-адрес: {my_ip}")
        return my_ip
    except Exception as e:
        print(f"Ошибка при получении IP: {e}")
        return None

if __name__ == "__main__":
    get_my_ip()