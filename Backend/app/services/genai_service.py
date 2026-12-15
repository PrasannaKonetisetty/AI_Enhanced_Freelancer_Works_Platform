
"""Generative AI service for the Freelancer Works Platform.

Supports Ollama, OpenAI-compatible APIs and template fallback.
"""

import json
import os
import urllib.error
import urllib.request
from typing import Any


def _post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: int
) -> dict[str, Any]:

    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")

        result = json.loads(raw)

        if not isinstance(result, dict):
            raise RuntimeError("Unexpected AI provider response.")

        return result

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(
            f"AI provider returned HTTP {exc.code}: {detail or exc.reason}"
        ) from exc

    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Could not connect to AI provider: {exc.reason}"
        ) from exc

    except (TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            f"AI provider timed out or returned invalid JSON: {exc}"
        ) from exc


def _call_ollama(system_prompt: str, user_prompt: str) -> str:

    base_url = os.getenv(
        "OLLAMA_BASE_URL", "http://localhost:11434"
    ).rstrip("/")

    model = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip()

    timeout = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

    if not model:
        raise RuntimeError("OLLAMA_MODEL is empty.")

    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "options": {
            "temperature": 0.2,
            "num_predict": 400
        },
    }

    data = _post_json(
        f"{base_url}/api/chat",
        payload,
        headers={},
        timeout=timeout,
    )

    content = data.get("message", {}).get("content", "")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Ollama returned an empty response.")

    return content.strip()


def _call_openai_compatible(
    system_prompt: str,
    user_prompt: str
) -> str:

    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing.")

    base_url = os.getenv(
        "OPENAI_BASE_URL", "https://api.openai.com/v1"
    ).rstrip("/")

    model = os.getenv(
        "OPENAI_MODEL", "gpt-4o-mini"
    ).strip()

    timeout = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

    payload = {
        "model": model,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    data = _post_json(
        f"{base_url}/chat/completions",
        payload,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout,
    )

    try:
        content = data["choices"][0]["message"]["content"]

    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "Unexpected OpenAI-compatible response."
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("AI provider returned an empty response.")

    return content.strip()


def _call_llm(
    system_prompt: str,
    user_prompt: str
) -> tuple[str | None, str]:

    provider = os.getenv(
        "LLM_PROVIDER", "ollama"
    ).strip().lower()

    if provider in {"ollama", "ollama_local"}:
        return _call_ollama(
            system_prompt, user_prompt
        ), "ollama_local"

    if provider in {"openai", "openai_compatible"}:
        return _call_openai_compatible(
            system_prompt, user_prompt
        ), "openai_compatible"

    if provider in {"template", "fallback"}:
        return None, "contextual_template_fallback"

    raise RuntimeError(
        f"Unsupported LLM_PROVIDER: {provider}"
    )


def generate_content(kind: str, context: dict) -> dict:

    instructions = {
        "proposal": (
            "Write a personalized, honest and professional "
            "freelance proposal for this specific project."
        ),

        "profile_summary": (
            "Write a professional freelancer profile summary "
            "using only the supplied profile information."
        ),

        "project_description": (
            "Improve the supplied project description. "
            "Do not guess missing facts."
        ),

        "client_message": (
            "Write a polite personalized client communication message."
        ),

        "portfolio_description": (
            "Write a clear portfolio project description "
            "using only the supplied project information."
        ),
    }

    if kind not in instructions:
        raise ValueError("Unsupported generation type.")

    system = """
You are a professional writing assistant for a freelance marketplace.

GENERAL RULES:

1. Use only information supplied in the context.
2. Never invent skills or qualifications.
3. Never invent years of experience.
4. Never invent clients or completed projects.
5. Never invent achievements or guarantees.
6. Do not use placeholders such as [Client], [Your Name],
   [skills], or [experience_years].
7. If information is missing, omit it.
8. Use natural, clear and professional language.
9. Mention portfolio evidence only when supplied.
10. Be honest about missing skills.
11. Never exaggerate the freelancer's qualifications.
12. Return only the requested draft.

STRICT PROPOSAL RULES:

1. Never use placeholders such as [Client], [Your Name],
   or [Company Name].

2. Never claim expertise based only on a listed skill.

3. Never claim immediate availability unless an exact
   start date is provided.

4. Never promise project completion within a deadline
   unless the freelancer explicitly confirms it.

5. Never claim budget acceptance unless the freelancer
   explicitly confirms it.

6. Never invent portfolio projects or previous experience.

7. Clearly acknowledge missing required skills.

8. Do not hide skill gaps or exaggerate qualifications.

9. Use only information supplied in the context.

10. If information is missing, omit that statement.

11. Do not assume currency when the project data
    does not specify one.

12. Do not claim that the freelancer has reviewed or
    accepted terms unless explicitly confirmed.

13. Do not describe a freelancer as an expert or specialist
    without supporting evidence.

14. Keep the proposal concise and relevant to the project.
"""

    prompt = f"""
TASK:
{instructions[kind]}

ACTUAL INFORMATION:
{json.dumps(context, ensure_ascii=False, indent=2)}

FOR A FREELANCE PROPOSAL:

- Start with a professional greeting.
- Do not use a placeholder for the client's name.
- Mention the actual project title.
- Mention relevant skills from the freelancer profile.
- Explain how those skills relate to the project.
- Mention relevant portfolio work if provided.
- Do not claim skills listed as missing.
- Do not invent experience.
- Do not promise a deadline or budget acceptance.
- Do not claim immediate availability without confirmation.
- Do not invent a currency.
- Acknowledge relevant skill gaps honestly.
- End with a polite invitation to discuss the project.
- Do not leave placeholders in the response.

Generate the final draft now.
"""

    generated, provider = _call_llm(
        system, prompt
    )

    if generated:
        return {
            "content": generated,
            "provider": provider,
            "needs_review": True,
        }

    # Template fallback

    if kind == "proposal":

        skills = context.get("skills") or "Not specified"
        title = context.get("project_title") or "the project"
        bio = context.get("bio") or ""

        years = context.get("experience_years")

        experience = (
            f"I have {years} year(s) of experience."
            if years is not None else ""
        )

        generated = (
            f"Hello,\n\n"
            f"I am interested in working on {title}. "
            f"My listed skills include {skills}. "
            f"{experience} {bio}\n\n"
            f"I would be happy to discuss the requirements "
            f"and next steps.\n\nThank you."
        )

    elif kind == "profile_summary":

        generated = (
            f"{context.get('headline') or 'Freelancer'} "
            f"with skills in {context.get('skills') or 'not specified'}. "
            f"Experience: {context.get('experience_years', 'not specified')} "
            f"year(s). {context.get('bio') or ''}"
        )

    elif kind == "project_description":

        generated = (
            f"{context.get('title', 'Project')}\n\n"
            f"{context.get('description', '')}\n\n"
            f"Category: {context.get('category') or 'Needs client confirmation'}\n"
            f"Required skills: {context.get('required_skills') or 'Needs client confirmation'}\n"
            f"Duration: {context.get('duration') or 'Needs client confirmation'}"
        )

    elif kind == "client_message":

        generated = (
            f"Hello {context.get('recipient_name') or 'there'},\n\n"
            f"I am reaching out regarding "
            f"{context.get('project_title') or 'the project'}. "
            f"{context.get('message_goal') or 'I would be happy to discuss the requirements and next steps.'}\n\n"
            f"Thank you."
        )

    else:

        generated = (
            f"{context.get('title', 'Portfolio project')}\n\n"
            f"{context.get('description') or 'Add the project details here.'}\n"
            f"Technologies: {context.get('technologies') or 'Not specified'}"
        )

    return {
        "content": generated.strip(),
        "provider": "contextual_template_fallback",
        "needs_review": True,
    }
