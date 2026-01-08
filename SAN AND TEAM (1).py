
import re
import time
import threading
from tkinter import *
from playwright.sync_api import sync_playwright

# ---------- NLP HELPERS ----------
def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())

def infer_intent(goal):
    if any(w in goal for w in ["search", "find", "buy", "watch", "play"]):
        return "search"
    return "open"

def score(text, goal):
    return sum(1 for w in goal.split() if w in text)

# ---------- BOT CORE ----------
class WebBot:
    def __init__(self):
        self.playwright = None
        self.browser = None

    def start_browser(self):
        if not self.browser:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=False)

    def run_task(self, url, goal, status_label):
        status_label.config(text="⏳ Please wait...")

        self.start_browser()
        page = self.browser.new_page()

        try:
            page.goto(url, timeout=60000, wait_until="networkidle")
        except:
            status_label.config(text="❌ Website failed to load")
            page.close()
            return

        goal = normalize(goal)
        intent = infer_intent(goal)
        found = False

        for _ in range(6):
            page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            time.sleep(1)

            elements = page.query_selector_all(
                "a, button, input[type=submit], input[type=button]"
            )

            best, best_score = None, 0
            for el in elements:
                try:
                    text = normalize(
                        el.inner_text()
                        or el.get_attribute("aria-label")
                        or el.get_attribute("title")
                        or ""
                    )
                    s = score(text, goal)
                    if s > best_score:
                        best, best_score = el, s
                except:
                    continue

            if best and best_score >= 1:
                best.scroll_into_view_if_needed()
                best.click()
                found = True
                break

            if intent == "search":
                search = page.query_selector(
                    "input[type=search], input[name*=search], input[placeholder*=search]"
                )
                if search:
                    search.fill(goal)
                    search.press("Enter")
                    found = True
                    break

        status_label.config(
            text="✅ Done (bot is still active)" if found else "❌ Not found"
        )

# ---------- GUI ----------
bot = WebBot()

def start_bot():
    url = url_entry.get().strip()
    goal = goal_entry.get().strip()

    if not url or not goal:
        status_label.config(text="⚠️ Enter URL and task")
        return

    threading.Thread(
        target=bot.run_task,
        args=(url, goal, status_label),
        daemon=True
    ).start()

root = Tk()
root.title("🤖 Universal Web Bot")
root.geometry("520x200")

Label(root, text="Website URL").pack()
url_entry = Entry(root, width=60)
url_entry.pack()

Label(root, text="What do you want?").pack()
goal_entry = Entry(root, width=60)
goal_entry.pack()

Button(
    root,
    text="Start Bot",
    command=start_bot,
    bg="#222",
    fg="white",
    width=20
).pack(pady=10)

status_label = Label(root, text="🟢 Bot idle")
status_label.pack()

root.mainloop()

