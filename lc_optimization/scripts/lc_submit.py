"""Submit a solution to Library Checker via headless Chrome (selenium).

Usage: python lc_submit.py <problem_name> <source_file> [--lang "C++23"]
Prints the resulting submission id + reads back the per-case table.
"""
import sys, time, os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service

CHROME = r"E:\chrome\chrome-win64\chrome.exe"
DRIVER = r"E:\chrome\chromedriver-win64\chromedriver.exe"


def make_driver():
    o = Options()
    o.binary_location = CHROME
    o.add_argument("--headless=new")
    o.add_argument("--no-sandbox")
    o.add_argument("--disable-gpu")
    o.add_argument("--window-size=1400,1000")
    o.add_argument("--disable-dev-shm-usage")
    d = webdriver.Chrome(service=Service(DRIVER), options=o)
    return d


def dump_inputs(d, tag):
    print(f"--- {tag}: url={d.current_url}")
    for el in d.find_elements(By.TAG_NAME, "input"):
        print("  input:", el.get_attribute("type"), el.get_attribute("name"),
              el.get_attribute("accept") or "", el.get_attribute("id") or "")
    for el in d.find_elements(By.TAG_NAME, "select"):
        print("  select:", el.get_attribute("name"))
    for el in d.find_elements(By.TAG_NAME, "button"):
        t = (el.text or "").strip()
        if t:
            print("  button:", t)


if __name__ == "__main__":
    problem, src = sys.argv[1], sys.argv[2]
    lang = "C++23"
    for a in sys.argv[3:]:
        if a.startswith("--lang="):
            lang = a.split("=", 1)[1]
    d = make_driver()
    try:
        d.get(f"https://judge.yosupo.jp/problem/{problem}")
        WebDriverWait(d, 30).until(lambda x: x.execute_script("return document.readyState") == "complete")
        time.sleep(6)  # SPA render
        dump_inputs(d, "problem page")
        open(rf"E:\lc_boost\work\_lcpage.html", "w", encoding="utf-8").write(d.page_source)
        print("page source saved")
    finally:
        d.quit()
