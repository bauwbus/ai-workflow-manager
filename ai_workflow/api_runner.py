from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import requests


SYSTEM_PROMPT = "你是我的 AI 项目助手，请根据上下文完成任务。"


def _error(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _response_path(workspace, project: str, backend_name: str) -> Path:
    return workspace.outputs_dir / f"{project}_{backend_name}_response_latest.md"


def _write_failure_response(
    response_path: Path,
    *,
    project: str,
    backend_name: str,
    prompt_path: Path,
    reason: str,
    provider: str,
    model: str,
) -> None:
    response_path.write_text(
        "\n".join(
            [
                "# API 调用失败",
                "",
                f"项目：{project}",
                f"后端：{backend_name}",
                f"provider：{provider or '-'}",
                f"model：{model or '-'}",
                f"Prompt 文件：{prompt_path.relative_to(prompt_path.parents[1]).as_posix() if len(prompt_path.parents) > 1 else prompt_path.as_posix()}",
                f"失败原因：{reason}",
                "",
                "未获得模型有效回复",
                "",
            ]
        ),
        encoding="utf-8",
    )


def run_openai_compatible_api(
    *,
    workspace,
    project: str,
    backend: dict[str, Any],
    prompt: str,
    prompt_path: Path,
) -> int:
    backend_name = str(backend.get("name", "")).strip() or "(unnamed)"
    provider = str(backend.get("provider", "")).strip()
    base_url = str(backend.get("base_url", "")).strip()
    api_key_env = str(backend.get("api_key_env", "")).strip()
    model = str(backend.get("model", "")).strip()
    temperature_value = backend.get("temperature", 0.2)
    timeout_value = backend.get("timeout", 30)
    response_path = _response_path(workspace, project, backend_name)

    def fail(reason: str) -> int:
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            prompt_path=prompt_path,
            reason=reason,
            provider=provider,
            model=model,
        )
        return _error(reason)

    if not base_url:
        return fail("base_url 为空")
    if not model:
        return fail("model 为空")
    if not api_key_env:
        return fail("api_key_env 为空")

    api_key = os.environ.get(api_key_env)
    if not api_key:
        return fail(f"未设置环境变量 {api_key_env}")

    base_url = base_url.rstrip("/")
    url = f"{base_url}/chat/completions"

    try:
        temperature = float(temperature_value)
    except (TypeError, ValueError):
        temperature = 0.2

    try:
        timeout = float(timeout_value)
    except (TypeError, ValueError):
        timeout = 30.0

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
    except requests.exceptions.Timeout:
        return fail("网络请求超时")
    except requests.exceptions.RequestException as exc:
        return fail(f"网络请求失败：{exc}")

    if response.status_code != 200:
        return fail(f"HTTP 状态码 {response.status_code}")

    try:
        data = response.json()
    except ValueError:
        return fail("响应 JSON 解析失败")

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return fail("响应里没有 choices/message/content")

    if not isinstance(content, str) or not content.strip():
        return fail("响应内容为空")

    response_path.write_text(content, encoding="utf-8")

    print(f"已使用后端: {backend_name}")
    print("后端类型: api")
    print(f"provider: {provider}")
    print(f"model: {model}")
    print(f"Prompt 文件: {prompt_path.relative_to(workspace.root).as_posix()}")
    print(f"Response 文件: {response_path.relative_to(workspace.root).as_posix()}")
    return 0
