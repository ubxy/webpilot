from agent import run_browser_agent

if __name__ == "__main__":
    run_browser_agent(
        start_url="https://google.com/",
        command="Open a online text editor and write a bengali story",
        keep_open=True
    )