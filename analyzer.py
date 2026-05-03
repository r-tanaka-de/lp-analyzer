import google.generativeai as genai
from pathlib import Path


def _load_prompt(name: str) -> str:
    return (Path(__file__).parent / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def _generate(prompt: str, api_key: str, max_tokens: int = 4000) -> str:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        generation_config=genai.GenerationConfig(max_output_tokens=max_tokens),
    )
    response = model.generate_content(prompt)
    return response.text


def analyze_step1(
    own_content: str,
    own_url: str,
    goal: str,
    competitors: list[dict],
    api_key: str = "",
) -> str:
    comp_text = ""
    for i, c in enumerate(competitors, 1):
        comp_text += f"\n### 競合{i}: {c['url']}\n{c['content']}\n"

    prompt = _load_prompt("step1_mapping").format(
        own_url=own_url,
        goal=goal,
        own_content=own_content,
        competitors=comp_text,
    )
    return _generate(prompt, api_key, max_tokens=3000)


def analyze_step2(
    own_url: str,
    goal: str,
    competitor_url: str,
    competitor_content: str,
    api_key: str = "",
) -> str:
    prompt = _load_prompt("step2_detail").format(
        own_url=own_url,
        goal=goal,
        competitor_url=competitor_url,
        competitor_content=competitor_content,
    )
    return _generate(prompt, api_key, max_tokens=4000)


def generate_strategy(
    own_url: str,
    goal: str,
    step1_result: str,
    step2_results: list[str],
    api_key: str = "",
) -> str:
    step2_text = "\n\n---\n\n".join(step2_results)

    prompt = _load_prompt("strategy").format(
        own_url=own_url,
        goal=goal,
        step1_result=step1_result,
        step2_results=step2_text,
    )
    return _generate(prompt, api_key, max_tokens=4000)
