from __future__ import annotations

import argparse
import sys

from gemma_client import ChatSettings, OllamaGemmaClient, OllamaError, build_messages


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Chat with local Gemma 4 E4B through Ollama."
    )
    parser.add_argument("--api-url", default="http://localhost:11434")
    parser.add_argument("--model", default="gemma4:e4b")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--num-ctx", type=int, default=8192)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument(
        "--no-think",
        action="store_true",
        help="Disable Gemma 4 thinking mode.",
    )
    parser.add_argument(
        "--hide-thinking",
        action="store_true",
        help="Keep thinking mode enabled but do not print the reasoning trace.",
    )
    parser.add_argument(
        "--system",
        default="You are a concise local coding assistant running on this PC.",
    )
    parser.add_argument("--ask", help="Run a single prompt and exit.")
    parser.add_argument(
        "--prompt-file",
        help="Read a single prompt from a UTF-8 text file and exit.",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read a single prompt from standard input and exit.",
    )
    return parser


def interactive_chat(args: argparse.Namespace) -> int:
    client = OllamaGemmaClient(args.api_url)
    settings = ChatSettings(
        model=args.model,
        temperature=args.temperature,
        num_ctx=args.num_ctx,
        request_timeout=args.timeout,
        enable_thinking=not args.no_think,
    )
    history: list[dict[str, str]] = []

    try:
        version = client.version()
    except OllamaError as exc:
        print(f"Connection error: {exc}")
        return 1

    thinking_status = "on" if settings.enable_thinking else "off"
    print(f"Connected to Ollama {version} using model {settings.model}")
    print(f"Thinking mode: {thinking_status}")
    print("Commands: /clear, /health, /exit")

    while True:
        prompt = input("\nYou> ").strip()
        if not prompt:
            continue
        if prompt == "/exit":
            return 0
        if prompt == "/clear":
            history.clear()
            print("History cleared.")
            continue
        if prompt == "/health":
            try:
                models = ", ".join(client.list_models())
                print(f"Ollama OK. Installed models: {models}")
            except OllamaError as exc:
                print(f"Health check failed: {exc}")
            continue

        try:
            response = client.chat(
                build_messages(
                    args.system,
                    history,
                    prompt,
                    enable_thinking=settings.enable_thinking,
                ),
                settings,
            )
        except OllamaError as exc:
            print(f"Gemma error: {exc}")
            continue

        history.append({"role": "user", "content": prompt})
        history.append({"role": "assistant", "content": response.content})
        if settings.enable_thinking and response.thinking and not args.hide_thinking:
            print(f"Thinking> {response.thinking}")
        print(f"Gemma> {response.content}")


def single_prompt(args: argparse.Namespace) -> int:
    client = OllamaGemmaClient(args.api_url)
    settings = ChatSettings(
        model=args.model,
        temperature=args.temperature,
        num_ctx=args.num_ctx,
        request_timeout=args.timeout,
        enable_thinking=not args.no_think,
    )
    prompt = resolve_single_prompt(args)
    try:
        response = client.chat(
            build_messages(
                args.system,
                [],
                prompt,
                enable_thinking=settings.enable_thinking,
            ),
            settings,
        )
    except OllamaError as exc:
        print(f"Gemma error: {exc}")
        return 1
    if settings.enable_thinking and response.thinking and not args.hide_thinking:
        print("Thinking:")
        print(response.thinking)
        print()
    print(response.content)
    return 0


def resolve_single_prompt(args: argparse.Namespace) -> str:
    if args.ask:
        return args.ask
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as handle:
            return handle.read()
    if args.stdin:
        return sys.stdin.read()
    raise ValueError("No single prompt source was provided.")


def main() -> int:
    args = build_parser().parse_args()
    if sum(bool(value) for value in (args.ask, args.prompt_file, args.stdin)) > 1:
        print("Use only one of --ask, --prompt-file, or --stdin.")
        return 1
    if args.ask or args.prompt_file or args.stdin:
        return single_prompt(args)
    return interactive_chat(args)


if __name__ == "__main__":
    raise SystemExit(main())
