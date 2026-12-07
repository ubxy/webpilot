# WebPilot
### Autonomous Browser Automation Powered by AI

WebPilot is an LLM-powered browser automation agent that translates natural language instructions into real browser interactions. Built with **Playwright** and **DeepSeek**, it observes webpage content, understands available interactive elements, generates JavaScript actions, and executes multi-step workflows autonomously.

Unlike traditional browser automation scripts that rely on predefined selectors and fixed execution sequences, WebPilot uses an iterative AI-driven approach to determine what action should be performed next based on the current state of the webpage.

---

## ✨ Key Features

- **Natural Language Task Execution** — Describe a task in plain English instead of writing browser automation scripts.
- **AI-Driven Decision Making** — Uses DeepSeek to analyze browser state and determine the next logical action.
- **Dynamic DOM Analysis** — Extracts visible interactive elements, page metadata, and relevant webpage content.
- **Adaptive Browser Interaction** — Generates JavaScript dynamically to interact with buttons, links, forms, inputs, and other page elements.
- **DOM Change Detection** — Compares previous and current browser states to understand the effects of executed actions.
- **Iterative Execution Loop** — Performs one logical action at a time, evaluates the result, and decides what to do next.
- **Persistent Browser Context** — Maintains browser profile data across executions using Playwright's persistent context.
- **Navigation Awareness** — Detects page navigation and synchronizes browser state after interactions.
- **Configurable Execution** — Supports configurable execution limits, browser visibility, and browser profile directories.

## 🏗️ Architecture

WebPilot follows an observe–reason–act–observe architecture.

```mermaid
flowchart TD
    A["Natural Language Instruction"] --> B["Playwright Browser"]
    B --> C["DOM State Extraction"]
    C --> D["DeepSeek LLM"]
    D --> E["Generate JavaScript Action"]
    E --> F["Execute via Playwright"]
    F --> G["Wait for Page Stabilization"]
    G --> H["Extract Updated DOM"]
    H --> I["DOM Change Detection"]
    I --> J{"Task Completed?"}
    J -->|No| D
    J -->|Yes| K["Return Final Browser State"]
```

### Execution Lifecycle

1. **Task Initialization:** The user provides a starting URL and a natural language instruction.
2. **Browser Initialization:** Playwright launches Chromium using a persistent browser context.
3. **DOM Observation:** WebPilot extracts the current URL, page title, visible interactive elements, and relevant page text.
4. **AI Reasoning:** The browser state and task instructions are provided to DeepSeek.
5. **Action Generation:** The model generates JavaScript for the next logical browser action.
6. **Action Execution:** Playwright executes the generated JavaScript in the active webpage.
7. **State Evaluation:** WebPilot captures the updated DOM and calculates the difference from the previous state.
8. **Iteration:** The updated browser state is sent back to the model for the next decision.
9. **Completion:** The execution loop terminates when the model indicates completion or the maximum number of steps is reached.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and orchestration |
| Playwright | Browser automation and interaction |
| DeepSeek API | LLM-based reasoning and action generation |
| OpenAI Python SDK | API client for DeepSeek |
| JavaScript | Dynamic browser-side execution |

## 📂 Project Structure

```text
webpilot/
│
├── agent.py             # Browser automation engine
├── ai_assistant.py      # DeepSeek API integration
├── run.py               # Application entry point
├── linkedin_scrap.py    # LinkedIn-related automation script
├── .gitignore
└── README.md
```

### Core Modules

**`agent.py`**

Implements the autonomous browser execution engine, including DOM extraction, state comparison, JavaScript execution, navigation handling, and the AI-driven action loop.

**`ai_assistant.py`**

Handles communication with the DeepSeek API and returns AI-generated browser actions.

**`run.py`**

Provides the application entry point, where the starting URL and natural language task are configured.

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Chromium browser (installed through Playwright)
- DeepSeek API key

### 1. Clone the Repository

```bash
git clone https://github.com/ubxy/webpilot.git

cd webpilot
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Linux / macOS**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install playwright openai
```

Install the Chromium browser:

```bash
playwright install chromium
```

### 4. Configure DeepSeek API

Set your API key as an environment variable:

**Linux / macOS**

```bash
export DEEPSEEK_API_KEY="your-api-key"
```

**Windows PowerShell**

```powershell
$env:DEEPSEEK_API_KEY="your-api-key"
```

In `ai_assistant.py`, configure the API client to read the environment variable:

```python
import os
from openai import OpenAI

def instruct(prompt: str) -> str:
    client = OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.com"
    )

    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=prompt,
        stream=False,
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}}
    )

    return response.choices[0].message.content
```

This replaces the placeholder API key in the current implementation.

## 💻 Usage

Open `run.py` and configure the browser task:

```python
from agent import run_browser_agent

if __name__ == "__main__":
    run_browser_agent(
        start_url="https://google.com/",
        command="Open an online text editor and write a Bengali story",
        headless=False,
        max_steps=10,
        keep_open=True
    )
```

Run the application:

```bash
python run.py
```

### Configuration Parameters

| Parameter | Description | Default |
|---|---|---|
| `start_url` | Initial website URL | Required |
| `command` | Natural language task instruction | Required |
| `user_data_dir` | Persistent browser profile directory | `./user` |
| `headless` | Run browser without a visible UI | `False` |
| `max_steps` | Maximum AI execution iterations | `10` |
| `keep_open` | Keep browser open for inspection before closing | `True` |

### Example Tasks

WebPilot is designed to support browser workflows such as:

- Navigating websites and exploring their content.
- Searching for information across web pages.
- Filling out online forms.
- Interacting with dynamic website elements.
- Composing content in online editors.
- Executing multi-step website workflows.

Actual task completion depends on website structure, authentication requirements, available browser controls, and the model's ability to interpret the page.

## 🔐 Security Considerations

WebPilot executes JavaScript generated by an external LLM inside the active browser page. This introduces security considerations that should be addressed before using it in production.

- Only automate websites that you own or are authorized to access.
- Never expose API keys or other secrets in source control.
- Use dedicated browser profiles rather than personal browsing profiles.
- Be cautious when automating financial transactions, account changes, or other sensitive operations.
- Review generated JavaScript before enabling automation on sensitive websites.
- Consider sandboxing browser execution and restricting network access.
- Do not assume that AI-generated actions are safe or correct.

**Important:** The current implementation executes dynamically generated JavaScript using `new Function()`. It should be treated as an experimental automation system, not a security-isolated browser environment.

## ⚙️ Current Limitations

- Execution is bounded by a configurable maximum number of AI iterations.
- Browser interaction depends on the visibility and accessibility of webpage elements.
- Complex websites may require additional DOM handling and synchronization.
- LLM-generated JavaScript may fail or produce unintended actions.
- Authentication and CAPTCHA challenges may require manual intervention.
- The current implementation does not provide a dedicated approval interface for sensitive actions.

## 🗺️ Roadmap

Potential areas for future development:

- [ ] Interactive task execution and monitoring dashboard.
- [ ] Screenshot-based visual browser understanding.
- [ ] Multi-tab and multi-page orchestration.
- [ ] Structured tool calling instead of unrestricted JavaScript generation.
- [ ] Human-in-the-loop approval for sensitive actions.
- [ ] Retry strategies and improved error recovery.
- [ ] Task history and execution logging.
- [ ] Configurable LLM providers and model selection.
- [ ] Browser session management and isolation.
- [ ] Background execution and scheduled workflows.
- [ ] Cloud deployment and remote browser execution.

## 🤝 Contributing

Contributions, bug reports, feature requests, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Submit a pull request with a clear description.

## 📄 License

No license has been specified yet. Please check the repository for licensing information before using, modifying, or distributing this project.

---

**WebPilot** — Turning natural language instructions into browser actions.

[GitHub Repository](https://github.com/ubxy/webpilot)