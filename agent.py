import re
import json
import difflib
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from ai_assistant import instruct


MAX_STEPS = 10
NETWORK_TIMEOUT = 8000
DOM_STABILIZATION = 700
MAX_ELEMENTS = 100
MAX_TEXT_LENGTH = 3500
MAX_DIFF_LENGTH = 10000


def clean_js(code):
    code = str(code).strip()
    if code.upper().strip("` \n") == "OK":
        return None
    match = re.search(
        r"```(?:javascript|js)?\s*(.*?)```",
        code,
        re.IGNORECASE | re.DOTALL
    )
    if match:
        code = match.group(1).strip()
    return code.strip()


def get_dom_state(page, retries=5):
    for attempt in range(retries):
        try:
            if page.is_closed():
                return None
            page.wait_for_load_state("domcontentloaded", timeout=15000)
            state = page.evaluate("""
            () => {
                const visible = (el) => {
                    const rect = el.getBoundingClientRect();
                    const style = getComputedStyle(el);
                    return (
                        rect.width > 0 &&
                        rect.height > 0 &&
                        style.display !== 'none' &&
                        style.visibility !== 'hidden'
                    );
                };
                const selectors = [
                    'a', 'button', 'input', 'textarea', 'select',
                    '[role="button"]', '[role="link"]',
                    '[contenteditable="true"]'
                ].join(',');
                const elements = Array.from(
                    document.querySelectorAll(selectors)
                )
                .filter(visible)
                .slice(0, 100)
                .map((el, index) => ({
                    index,
                    tag: el.tagName.toLowerCase(),
                    type: el.getAttribute('type'),
                    role: el.getAttribute('role'),
                    name: el.getAttribute('name'),
                    id: el.id || null,
                    placeholder: el.getAttribute('placeholder'),
                    aria_label: el.getAttribute('aria-label'),
                    text: (el.innerText || el.value || '').trim().slice(0, 250),
                    href: el.getAttribute('href'),
                    value: el.value || null,
                    disabled: el.disabled || false
                }));
                return {
                    url: location.href,
                    title: document.title,
                    ready_state: document.readyState,
                    body_text: (document.body?.innerText || '').slice(0, 3500),
                    elements
                };
            }
            """)
            return state
        except Exception as e:
            print(f"DOM extraction attempt {attempt + 1}/{retries}: {e}")
            try:
                page.wait_for_timeout(1000)
            except Exception:
                return None
    return None


def get_dom_diff(old_state, new_state):
    if not old_state:
        return json.dumps(new_state, indent=2)
    old_text = json.dumps(old_state, indent=2, ensure_ascii=False)
    new_text = json.dumps(new_state, indent=2, ensure_ascii=False)
    diff = "\n".join(
        difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile="previous_state",
            tofile="current_state",
            lineterm=""
        )
    )
    if not diff:
        return (
            "No observable DOM changes detected.\n"
            f"Current URL: {new_state['url']}\n"
            f"Document state: {new_state['ready_state']}\n"
            "Consider whether the previous action succeeded "
            "without changing the DOM."
        )
    if len(diff) > MAX_DIFF_LENGTH or len(diff) > len(new_text):
        return (
            "DOM changed significantly. Current compact DOM:\n"
            + new_text[:MAX_DIFF_LENGTH]
        )
    return diff[:MAX_DIFF_LENGTH]


def wait_for_page(page, timeout=60000):
    try:
        try:
            page.wait_for_load_state("commit", timeout=5000)
        except PlaywrightTimeoutError:
            pass
        try:
            page.wait_for_load_state("domcontentloaded", timeout=timeout)
        except PlaywrightTimeoutError:
            print("DOM content loading timed out")
        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except PlaywrightTimeoutError:
            print("Network still active")
        page.wait_for_timeout(1000)
        return True
    except Exception as e:
        print("Page synchronization error:", e)
        return False


def execute_ai_js(page, js_code):
    js_code = clean_js(js_code)
    if not js_code:
        return False, "No JavaScript generated."
    print("\nExecuting JavaScript...")
    navigation = {"detected": False}

    def on_navigation(frame):
        if frame == page.main_frame:
            navigation["detected"] = True

    page.on("framenavigated", on_navigation)
    execution_error = None
    try:
        result = page.evaluate(
            """
            async (code) => {
                const execute = new Function(
                    "return (async () => {" + code + "})()"
                );
                return await execute();
            }
            """,
            js_code
        )
        print("Execution result:", result)
    except Exception as e:
        execution_error = str(e)
        if navigation["detected"]:
            print("Execution context changed during navigation.")
        else:
            page.remove_listener("framenavigated", on_navigation)
            return False, execution_error
    finally:
        try:
            page.remove_listener("framenavigated", on_navigation)
        except Exception:
            pass
    wait_for_page(page)
    if navigation["detected"]:
        print("Full page navigation detected.")
    return True, execution_error or "Execution successful."


def create_prompt(command, initial_state):
    return [
        {
            "role": "system",
            "content": f"""
You are an autonomous browser JavaScript action generator.

USER TASK:
{command}

YOUR RESPONSIBILITY:

Analyze the browser state and generate JavaScript
to perform the next logical action.

RULES:

1. You receive compact DOM information, not necessarily
   the entire page HTML.

2. Generate JavaScript for ONE logical action at a time.

3. You may click, fill, select, navigate or interact
   with visible page elements. Close popups if blocking the process.  

4. Use actual attributes and element information
   available in the supplied DOM state.

5. Never invent selectors, IDs or element attributes.

6. Do not repeat previously completed actions.

7. Do not submit forms unless explicitly requested.

8. If the previous action caused an error, correct it.

9. If no DOM changes occurred, analyze the current
   state before deciding the next action.

10. If the requested task is fully completed,
    respond with exactly:
    OK

OUTPUT:

Return executable JavaScript only.
No Markdown.
No explanations.
No code fences.
No unnecessary actions.
"""
        },
        {
            "role": "user",
            "content": (
                "INITIAL BROWSER STATE:\n"
                + json.dumps(initial_state, ensure_ascii=False)
            )
        }
    ]


def _pause_before_close(keep_open):
    """Block before shutting down so the user can inspect the browser."""
    if not keep_open:
        return
    try:
        input("\nBrowser left open. Press Enter to close it...")
    except (EOFError, KeyboardInterrupt):
        pass


def run_browser_agent(start_url: str, command: str, user_data_dir: str = "./user",
                      headless: bool = False, max_steps: int = MAX_STEPS,
                      keep_open: bool = True):
    """
    Run the autonomous browser agent.

    Args:
        start_url: URL to open at start.
        command: Natural-language task for the agent.
        user_data_dir: Persistent context directory.
        headless: Whether to run headless.
        max_steps: Max iterations before stopping.
        keep_open: If True, block on input() before closing the browser
                   so you can inspect the final state.

    Returns:
        dict with keys: completed (bool), final_url, final_title
    """
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=headless,
            args=["--disable-http2"]
        )
        page = context.new_page()
        result = {"completed": False, "final_url": None, "final_title": None}

        try:
            response = page.goto(start_url, wait_until="domcontentloaded", timeout=60000)
            print("Status:", response.status if response else "No response")
            wait_for_page(page)

            previous_state = get_dom_state(page)
            if not previous_state:
                raise Exception("Unable to extract initial DOM.")

            print("\nInitial URL:", previous_state["url"])
            print("Initial title:", previous_state["title"])

            prompt = create_prompt(command, previous_state)

            for step in range(1, max_steps + 1):
                print(f"Step {step}/{max_steps}")
                js_code = str(instruct(prompt)).strip()
                print("\nAI GENERATED:\n", js_code)

                if clean_js(js_code) is None:
                    print("\nTASK COMPLETED.")
                    result["completed"] = True
                    break

                prompt.append({"role": "assistant", "content": js_code})
                success, message = execute_ai_js(page, js_code)
                if not success:
                    print("Action failed:", message)
                    continue

                wait_for_page(page)
                current_state = get_dom_state(page, retries=5)
                if not current_state:
                    print("Unable to extract updated DOM.")
                    break

                dom_changes = get_dom_diff(previous_state, current_state)
                print("\nDOM CHANGE SIZE:", len(dom_changes))

                prompt.append({
                    "role": "user",
                    "content": (
                        f"Result OF Step {step}\n"
                        f"Status: {message}\n"
                        f"Current URL: {current_state['url']}\n"
                        f"Current title: {current_state['title']}\n"
                        "DOM Change / Current State:\n"
                        + dom_changes
                    )
                })
                previous_state = current_state
            else:
                print("\nMaximum steps reached.")

            result["final_url"] = page.url
            result["final_title"] = page.title()
            print("FINAL BROWSER STATE")
            print("URL:", result["final_url"])
            print("Title:", result["final_title"])

        except Exception as e:
            print("\nAUTOMATION ERROR:", str(e))

        finally:
            # Keep the browser alive for inspection before tearing down.
            # This must run BEFORE context.close(), and inside the
            # `with sync_playwright()` block so Playwright stays up.
            if not headless:
                _pause_before_close(keep_open)
            context.close()

        return result

