import os
import time
import pandas as pd
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

CSV_FILE = "waffle_hut_menu_prompts.csv"
BASE_DIR = os.getcwd()
IMAGE_FOLDER = os.path.join(BASE_DIR, "waffle_images")
PROFILE_PATH = os.path.join(BASE_DIR, "gemini_bot_session")

for folder in [IMAGE_FOLDER, PROFILE_PATH]:
    if not os.path.exists(folder):
        os.makedirs(folder)

options = Options()
options.add_argument(f"--user-data-dir={PROFILE_PATH}")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--no-sandbox")

def run_gemini_automation():
    driver = None
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        df = pd.read_csv(CSV_FILE)
        driver.get("https://gemini.google.com/app")
        wait = WebDriverWait(driver, 60)

        try:
            input_box_selector = "div[contenteditable='true']"
            input_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, input_box_selector)))
        except:
            print("\n🚨 Please log in to Gemini manually in the browser window.")
            input_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, input_box_selector)))

        generation_count = 0

        for index, row in df.iloc[2:].iterrows():
            filename = row['filename']
            prompt_text = row['prompt']
            save_path = os.path.join(IMAGE_FOLDER, f"{filename}.png")

            if os.path.exists(save_path):
                print(f"⏩ Skipping {filename} (Already exists)")
                continue

            if generation_count > 0 and generation_count % 6 == 0:
                print(f"🧹 Session Bloat detected. Refreshing page to clear cache...")
                driver.refresh()
                time.sleep(5)
                input_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[contenteditable='true']")))

            print(f"\n Processing Item {generation_count + 1}: {filename}")

            input_box = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "div[contenteditable='true']")))
            input_box.click()
            driver.execute_script("arguments[0].innerText = '';", input_box) # Hard clear
            time.sleep(0.5)
            input_box.send_keys(prompt_text)
            time.sleep(1)
            input_box.send_keys(Keys.ENTER)

            generation_count += 1
            if generation_count % 6 == 0:
                print(f"Long break (45s) for item #{generation_count}...")
                time.sleep(45)
            else:
                print(f"Standard break (18s)...")
                time.sleep(18)

            try:
                script = """
                let responses = document.querySelectorAll('model-response');
                if (responses.length === 0) return null;
                let lastResponse = responses[responses.length - 1];
                let imgs = lastResponse.querySelectorAll('img');
                let bestImg = null;
                let maxArea = 0;

                imgs.forEach(img => {
                    let src = img.src || "";
                    let area = img.naturalWidth * img.naturalHeight;
                    // Filter: Not a profile pic AND high resolution
                    if (!src.includes('profile') && !src.includes('avatar') && img.naturalWidth > 350) {
                        if (area > maxArea) {
                            maxArea = area;
                            bestImg = src;
                        }
                    }
                });
                return bestImg;
                """
                target_url = driver.execute_script(script)

                if target_url:
                    img_data = requests.get(target_url, timeout=30).content
                    with open(save_path, 'wb') as f:
                        f.write(img_data)
                    print(f"Saved to waffle_images/{filename}.png")
                else:
                    print(f"Image not found. Gemini might be slow or blocked.")

            except Exception as e:
                print(f"Download Error: {e}")

            time.sleep(2)

    except Exception as e:
        print(f"Browser Error: {e}")
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    run_gemini_automation()