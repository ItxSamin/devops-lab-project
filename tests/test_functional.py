import os
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

APP_URL = os.getenv("APP_URL", "http://localhost:30080")

@pytest.fixture
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    drv = webdriver.Chrome(options=options)
    yield drv
    drv.quit()

def test_homepage_loads(driver):
    try:
        driver.get(APP_URL)
        assert "TaskFlow" in driver.title or "TaskFlow" in driver.page_source
    except Exception:
        driver.save_screenshot("failure_homepage.png")
        raise

def test_register_and_login_form_present(driver):
    try:
        driver.get(APP_URL)
        assert driver.find_element(By.NAME, "username").is_displayed()
        assert driver.find_element(By.NAME, "password").is_displayed()
    except Exception:
        driver.save_screenshot("failure_form.png")
        raise
