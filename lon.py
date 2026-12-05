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

def create_driver():
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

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
    driver = create_driver()
    success = 0
    for i in range(NUM_ACCOUNTS):
        print(f"\n[{i+1}/{NUM_ACCOUNTS}] Dang chay...")
        
        email, mail_token = get_temp_mail()
        if not email: 
            continue
        
        username = gen_username()
        print(f"  -> Mail: {email} | User: {username}")
        
        try:
            driver.get("https://discord.com/register")
            wait = WebDriverWait(driver, 20) # Tăng thời gian chờ
            email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
            
            email_input.send_keys(email)
            time.sleep(0.5)
            driver.find_element(By.NAME, "global_name").send_keys(username.upper())
            time.sleep(0.5)
            driver.find_element(By.NAME, "username").send_keys(username)
            time.sleep(0.5)
            driver.find_element(By.NAME, "password").send_keys(PASSWORD)
            time.sleep(1)
            
            # --- XỬ LÝ NGÀY THÁNG NĂM SINH (CHỐNG LAG) ---
            print("  -> Dang chon Ngay/Thang/Nam sinh...")
            try:
                # Cuộn xuống đáy để thấy phần DOB
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
                
                # 1. Chọn Month
                month_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='button' and (contains(text(), 'Month') or contains(text(), 'Tháng'))]")))
                driver.execute_script("arguments[0].click();", month_btn)
                time.sleep(1)
                month_opt = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and (contains(text(), 'January') or contains(text(), 'Tháng 1'))]")))
                driver.execute_script("arguments[0].click();", month_opt)
                time.sleep(1)

                # 2. Chọn Day
                day_btn = driver.find_element(By.XPATH, "//div[@role='button' and (contains(text(), 'Day') or contains(text(), 'Ngày'))]")
                driver.execute_script("arguments[0].click();", day_btn)
                time.sleep(1)
                day_opt = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and text()='15']")))
                driver.execute_script("arguments[0].click();", day_opt)
                time.sleep(1)

                # 3. Chọn Year
                year_btn = driver.find_element(By.XPATH, "//div[@role='button' and (contains(text(), 'Year') or contains(text(), 'Năm'))]")
                driver.execute_script("arguments[0].click();", year_btn)
                time.sleep(1)
                year_opt = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and text()='2000']")))
                driver.execute_script("arguments[0].click();", year_opt)
                
                time.sleep(1)
                print("  -> [+] Chon DOB thanh cong (15/01/2000)")
            except Exception as e:
                print(f"  -> [-] Loi chon DOB: {e}")
            # ----------------------------------------------
            
            print("\n  -> [!!!] NHIN LEN MAN HINH VA CLICK CAPTCHA [!!!]")
            print("  -> (Tool se doi den khi nao m giai xong Captcha...)")
            
            # --- VÒNG LẶP CHỜ CAPTCHA (KHÔNG GIỚI HẠN THỜI GIAN) ---
            captcha_solved = False
            start_wait = time.time()
            while time.time() - start_wait < 300: # Đợi tối đa 5 phút, đủ cho mày giải
                try:
                    submit_btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
                    # Nếu nút Submit không bị disable (mờ đi) -> Tức là Captcha đã giải xong
                    if submit_btn.get_attribute("disabled") is None:
                        captcha_solved = True
                        break
                except:
                    pass
                time.sleep(2) # Cứ 2s check 1 lần

            if not captcha_solved:
                print("  -> [-] Het 5 phut, m giai captcha qua cham. Bo qua acc nay.")
                continue

            # Submit
            print("  -> [+] Da giai xong Captcha, dang submit...")
            submit_btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            driver.execute_script("arguments[0].click();", submit_btn)
            time.sleep(10) # Đợi load trang
            # ----------------------------------------------
            
            if "channels/@me" in driver.current_url:
                print("  -> [+] Dang ky thanh cong!")
                token = driver.execute_script("return localStorage.getItem('token');").replace('"', '')
                if check_and_verify(mail_token):
                    with open("tokens.txt", "a") as f:
                        f.write(f"{email}|{PASSWORD}|{token}\n")
                    success += 1
            else:
                print("  -> [-] That bai (Captcha sai hoac IP bi block).")
        except Exception as e:
            print(f"  -> [!] Loi: {e}")
        
        driver.delete_all_cookies()
        time.sleep(3)
        
    driver.quit()
    print(f"\n[+] Xong! Thanh cong {success}/{NUM_ACCOUNTS}. Token luu o tokens.txt")

if __name__ == "__main__":
    run()
