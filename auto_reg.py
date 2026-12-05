import time
import random
import string
import requests
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

NUM_ACCOUNTS = 3
PASSWORD = "KaelVipPro123@"
PREFIX = "kael"

def gen_username():
    return f"{PREFIX}{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}"

def get_temp_mail():
    try:
        domains = requests.get("https://api.mail.tm/domains", timeout=10).json()["hydra:member"]
        domain = domains[0]["domain"]
        email = f"{''.join(random.choices(string.ascii_lowercase + string.digits, k=10))}@{domain}"
        password = f"Kael{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}"
        payload = {"address": email, "password": password}
        
        if requests.post("https://api.mail.tm/accounts", json=payload, timeout=10).status_code == 201:
            token = requests.post("https://api.mail.tm/token", json=payload, timeout=10).json().get("token")
            return email, token
    except Exception as e:
        print(f"[-] Loi tao mail: {e}")
    return None, None

def create_driver():
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def check_and_verify(mail_token, timeout=60):
    print("  -> Cho mail...", end="", flush=True)
    start = time.time()
    headers = {"Authorization": f"Bearer {mail_token}"}
    while time.time() - start < timeout:
        try:
            r = requests.get("https://api.mail.tm/messages", headers=headers, timeout=10)
            if r.status_code == 200:
                for mail in r.json()["hydra:member"]:
                    if "discord" in mail.get("from", {}).get("address", "").lower():
                        msg = requests.get(f"https://api.mail.tm/messages/{mail['id']}", headers=headers, timeout=10).json()
                        body = msg.get("text", "") or (msg.get("html", [""])[0])
                        match = re.search(r'https://click\.discord\.com/ls/click\?upn=[^\s"\'<>]+', body)
                        if match:
                            link = match.group(0).replace("&amp;", "&")
                            print("\n  -> Tim thay link! Dang verify...")
                            if requests.get(link, timeout=15).status_code in [200, 302]:
                                print("  -> [+] Verify Thanh cong!")
                                return True
            time.sleep(3)
            print(".", end="", flush=True)
        except:
            pass
    print("\n  -> [-] Het gio.")
    return False

def run():
    driver = create_driver()
    success = 0
    for i in range(NUM_ACCOUNTS):
        print(f"\n[{i+1}/{NUM_ACCOUNTS}] Dang chay...")
        email, mail_token = get_temp_mail()
        if not email: continue
        
        username = gen_username()
        print(f"  -> Mail: {email} | User: {username}")
        
        try:
            driver.get("https://discord.com/register")
            wait = WebDriverWait(driver, 15)
            email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
            email_input.send_keys(email)
            driver.find_element(By.NAME, "global_name").send_keys(username.upper())
            driver.find_element(By.NAME, "username").send_keys(username)
            driver.find_element(By.NAME, "password").send_keys(PASSWORD)
            
            print("  -> Da dien form. Nhin len man hinh giai Captcha trong 15s...")
            time.sleep(15)
            
            driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            print("  -> Da submit, cho Discord xu ly...")
            time.sleep(8)
            
            if "channels/@me" in driver.current_url:
                print("  -> [+] Dang ky thanh cong!")
                token = driver.execute_script("return localStorage.getItem('token');").replace('"', '')
                if check_and_verify(mail_token):
                    with open("tokens.txt", "a") as f:
                        f.write(f"{email}|{PASSWORD}|{token}\n")
                    success += 1
            else:
                print("  -> [-] That bai (Captcha hoac IP).")
        except Exception as e:
            print(f"  -> [!] Loi: {e}")
        
        driver.delete_all_cookies()
        time.sleep(3)
        
    driver.quit()
    print(f"\n[+] Xong! Thanh cong {success}/{NUM_ACCOUNTS}. Token luu o tokens.txt")

if __name__ == "__main__":
    run()
