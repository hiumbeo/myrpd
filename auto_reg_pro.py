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

# ==========================================
# CẤU HÌNH CỦA MÀY Ở ĐÂY
# ==========================================
NUM_ACCOUNTS = 3 # Số lượng acc muốn tạo
PASSWORD = "KaelVipPro123@" # Mật khẩu acc Discord
PREFIX = "kael" # Tiền tố username

# (Tùy chọn) Proxy - Định dạng ip:port hoặc user:pass@ip:port
# Nếu không có Proxy thì để là None
PROXY = None # Ví dụ: "127.0.0.1:8080" hoặc "user:pass@127.0.0.1:8080"

# (Tùy chọn) API Giải Captcha (Khuyên dùng CapMonster hoặc 2Captcha)
# Nếu không có thì tool sẽ dừng lại 30s để mày tự click tay
CAPTCHA_API_KEY = "" # Điền key CapMonster vào đây
CAPTCHA_SERVICE = "capmonster" # "capmonster" hoặc "2captcha"

# ==========================================

def get_captcha_token(sitekey, url):
    if not CAPTCHA_API_KEY:
        return None
    print("  -> Dang gui Captcha cho AI giai...")
    try:
        if CAPTCHA_SERVICE == "capmonster":
            # Tạo task
            task_payload = {
                "clientKey": CAPTCHA_API_KEY,
                "task": {
                    "type": "HCaptchaTaskProxyless",
                    "websiteURL": url,
                    "websiteKey": sitekey
                }
            }
            res = requests.post("https://api.capmonster.cloud/createTask", json=task_payload).json()
            if res.get("errorId") != 0:
                print(f"  -> Loi tao task: {res}")
                return None
            task_id = res["taskId"]
            
            # Chờ kết quả
            for _ in range(30):
                time.sleep(2)
                result = requests.post("https://api.capmonster.cloud/getTaskResult", json={"clientKey": CAPTCHA_API_KEY, "taskId": task_id}).json()
                if result.get("status") == "ready":
                    return result["solution"]["gRecaptchaResponse"]
            return None
    except Exception as e:
        print(f"  -> Loi giai captcha: {e}")
        return None

def gen_username():
    return f"{PREFIX}{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}"

def get_temp_mail():
    try:
        r = requests.get("https://api.tempmail.lol/generate", timeout=10)
        data = r.json()
        return data.get("address"), data.get("token")
    except Exception as e:
        print(f"[-] Loi tao mail: {e}")
    return None, None

def create_driver(proxy):
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    if proxy:
        if "@" in proxy:
            user_pass, ip_port = proxy.split("@")
            user, pwd = user_pass.split(":")
            ip, port = ip_port.split(":")
            
            manifest_json = """
            {
                "version": "1.0.0",
                "manifest_version": 2,
                "name": "Chrome Proxy",
                "permissions": ["proxy", "tabs", "unlimitedStorage", "storage", "<all_urls>", "webRequest", "webRequestBlocking"],
                "background": {"scripts": ["background.js"]},
                "minimum_chrome_version":"22.0.0"
            }
            """
            background_js = """
            var config = {
                    mode: "fixed_servers",
                    rules: {
                      singleProxy: {
                        scheme: "http",
                        host: "%s",
                        port: parseInt(%s)
                      },
                      bypassList: ["localhost"]
                    }
                  };
            chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});
            function callbackFn(details) {
                return {
                    authCredentials: {
                        username: "%s",
                        password: "%s"
                    }
                };
            }
            chrome.webRequest.onAuthRequired.addListener(
                        callbackFn,
                        {urls: ["<all_urls>"]},
                        ['blocking']
            );
            """ % (ip, port, user, pwd)
            
            pluginfile = 'proxy_auth_plugin.zip'
            with zipfile.ZipFile(pluginfile, 'w') as zp:
                zp.writestr("manifest.json", manifest_json)
                zp.writestr("background.js", background_js)
            options.add_extension(pluginfile)
        else:
            options.add_argument(f'--proxy-server=http://{proxy}')
            
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def check_and_verify(mail_token, timeout=60):
    print("  -> Cho mail xac nhan...", end="", flush=True)
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"https://api.tempmail.lol/inbox/{mail_token}", timeout=10)
            if r.status_code == 200:
                for mail in r.json():
                    if "discord" in mail.get("from", "").lower():
                        body = mail.get("body", "")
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
    driver = create_driver(PROXY)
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
            
            # --- GIẢI CAPTCHA ---
            captcha_token = get_captcha_token("f5561ba9-8f1e-40ca-9e68-6b8aa015b4b8", driver.current_url)
            if captcha_token:
                # Nhét token vào trang ẩn (nếu có)
                script = f"""
                    document.querySelector('textarea[name="h-captcha-response"]').value = "{captcha_token}";
                    document.querySelector('textarea[name="g-recaptcha-response"]').value = "{captcha_token}";
                """
                driver.execute_script(script)
                time.sleep(1)
                print("  -> Da dien Captcha Token.")
            else:
                print("  -> [!!!] NHIN LEN MAN HINH VA CLICK CAPTCHA TRONG 20S [!!!]")
                time.sleep(20) # Chờ mày click tay
            
            # Bấm nút Đăng ký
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
        
        driver.delete_all_cookies()
        time.sleep(3)
        
    driver.quit()
    print(f"\n[+] Xong! Thanh cong {success}/{NUM_ACCOUNTS}. Token luu o tokens.txt")

if __name__ == "__main__":
    run()
