import time
import random
import string
import requests
import re
import os
import zipfile
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- CẤU HÌNH ---
NUM_ACCOUNTS = 5
PASSWORD = "KaelVipPro123@"
PREFIX = "kael"

# Mảng Proxy của mày đây
PROXIES = [
    "85.137.90.190:80", "206.189.77.238:3128", "64.188.29.191:8080", "69.61.200.104:36181", "47.85.161.37:3128",
    "184.185.2.12:4145", "199.66.183.226:4145", "72.49.49.11:31034", "184.182.240.211:4145", "216.68.128.121:4145",
    "199.66.183.251:4145", "66.42.224.229:41679", "199.66.182.243:4145", "184.182.240.12:4145", "208.102.51.6:58208",
    "45.194.33.12:30001", "137.74.12.203:1080", "199.66.182.232:4145", "45.194.33.12:30002", "160.251.176.185:1080",
    "107.174.30.92:1080", "216.105.143.146:4145", "219.79.192.18:5001", "216.105.130.131:4145", "223.254.131.51:10802"
    # Tao lười chép hết, mày mở file ra thêm nốt mấy con còn lại vào đây
]

def create_driver(proxy):
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    # Cài đặt Proxy
    if proxy:
        options.add_argument(f'--proxy-server=http://{proxy}')
            
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def get_temp_mail():
    try:
        # Dùng API mail.tm nhưng đổi domain khác
        domains_res = requests.get("https://api.mail.tm/domains", timeout=10).json()
        domain = domains_res["hydra:member"][0]["domain"]
        mail_user = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
        mail_pass = "Kael" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        email = f"{mail_user}@{domain}"
        
        payload = {"address": email, "password": mail_pass}
        res = requests.post("https://api.mail.tm/accounts", json=payload, timeout=10)
        
        if res.status_code == 201:
            login_res = requests.post("https://api.mail.tm/token", json=payload, timeout=10)
            token = login_res.json().get("token")
            return email, token
        return None, None
    except Exception as e:
        print(f"[-] Loi tao mail: {e}")
        return None, None

def check_and_verify(mail_token, timeout=60):
    print("  -> Cho mail xac nhan...", end="", flush=True)
    start = time.time()
    headers = {"Authorization": f"Bearer {mail_token}"}
    while time.time() - start < timeout:
        try:
            r = requests.get("https://api.mail.tm/messages", headers=headers, timeout=10)
            if r.status_code == 200:
                inbox = r.json()["hydra:member"]
                for mail in inbox:
                    if "discord" in mail.get("from", {}).get("address", "").lower():
                        msg_id = mail["id"]
                        msg_res = requests.get(f"https://api.mail.tm/messages/{msg_id}", headers=headers, timeout=10).json()
                        body = msg_res.get("text", "")
                        if not body and msg_res.get("html"):
                            body = msg_res["html"][0]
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
    success = 0
    for i in range(NUM_ACCOUNTS):
        print(f"\n[{i+1}/{NUM_ACCOUNTS}] Dang chay...")
        
        current_proxy = random.choice(PROXIES) # Bốc proxy ngẫu nhiên
        print(f"  -> Dung Proxy: {current_proxy}")
        
        driver = create_driver(current_proxy)
        
        email, mail_token = get_temp_mail()
        if not email: 
            driver.quit()
            continue
        
        username = f"{PREFIX}{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}"
        print(f"  -> Mail: {email} | User: {username}")
        
        try:
            driver.get("https://discord.com/register")
            wait = WebDriverWait(driver, 15)
            email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
            
            email_input.send_keys(email)
            time.sleep(0.5)
            driver.find_element(By.NAME, "global_name").send_keys(username.upper())
            time.sleep(0.5)
            driver.find_element(By.NAME, "username").send_keys(username)
            time.sleep(0.5)
            driver.find_element(By.NAME, "password").send_keys(PASSWORD)
            time.sleep(1)
            
            # Nhập Ngày Tháng Năm Sinh
            try:
                month_dropdown = driver.find_element(By.CSS_SELECTOR, "div[aria-label*='Month'], div[aria-label*='Tháng']")
                driver.execute_script("arguments[0].click();", month_dropdown)
                time.sleep(0.5)
                month_opt = driver.find_element(By.XPATH, "//div[@role='option' and (contains(text(), 'January') or contains(text(), 'Tháng 1'))]")
                driver.execute_script("arguments[0].click();", month_opt)
                time.sleep(0.5)

                day_dropdown = driver.find_element(By.CSS_SELECTOR, "div[aria-label*='Day'], div[aria-label*='Ngày']")
                driver.execute_script("arguments[0].click();", day_dropdown)
                time.sleep(0.5)
                day_opt = driver.find_element(By.XPATH, "//div[@role='option' and text()='15']")
                driver.execute_script("arguments[0].click();", day_opt)
                time.sleep(0.5)

                year_dropdown = driver.find_element(By.CSS_SELECTOR, "div[aria-label*='Year'], div[aria-label*='Năm']")
                driver.execute_script("arguments[0].click();", year_dropdown)
                time.sleep(0.5)
                year_opt = driver.find_element(By.XPATH, "//div[@role='option' and text()='2000']")
                driver.execute_script("arguments[0].click();", year_opt)
                time.sleep(1)
            except Exception as e:
                print(f"  -> Loi chon DOB: {e}")
            
            print("  -> Da dien form. Nhin len man hinh giai Captcha trong 20s...")
            time.sleep(20) 
            
            submit_btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            driver.execute_script("arguments[0].click();", submit_btn)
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
                print("  -> [-] That bai (Captcha sai hoac Proxy bi block).")
        except Exception as e:
            print(f"  -> [!] Loi: {e}")
        
        driver.quit()
        time.sleep(3)
        
    print(f"\n[+] Xong! Thanh cong {success}/{NUM_ACCOUNTS}. Token luu o tokens.txt")

if __name__ == "__main__":
    run()
