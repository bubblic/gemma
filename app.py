from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from gemma_client import ChatSettings, OllamaGemmaClient, OllamaError, build_messages


class GemmaApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Gemma 4 E4B Local Chat")
        self.root.geometry("980x760")
        self.client = OllamaGemmaClient()
        self.history: list[dict[str, str]] = []
        self.busy = False

        self.model_var = tk.StringVar(value="gemma4:e4b")
        self.temperature_var = tk.StringVar(value="0.7")
        self.context_var = tk.StringVar(value="8192")
        self.thinking_var = tk.BooleanVar(value=True)
        self.show_thinking_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Checking Ollama...")

        self._build_ui()
        self.root.after(150, self.check_ollama)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        settings = ttk.LabelFrame(outer, text="Runtime")
        settings.pack(fill="x")

        ttk.Label(settings, text="Model").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        ttk.Entry(settings, textvariable=self.model_var, width=24).grid(
            row=0, column=1, padx=8, pady=8, sticky="w"
        )

        ttk.Label(settings, text="Temperature").grid(
            row=0, column=2, padx=8, pady=8, sticky="w"
        )
        ttk.Entry(settings, textvariable=self.temperature_var, width=10).grid(
            row=0, column=3, padx=8, pady=8, sticky="w"
        )

        ttk.Label(settings, text="Context").grid(row=0, column=4, padx=8, pady=8, sticky="w")
        ttk.Entry(settings, textvariable=self.context_var, width=10).grid(
            row=0, column=5, padx=8, pady=8, sticky="w"
        )

        ttk.Checkbutton(settings, text="Thinking Mode", variable=self.thinking_var).grid(
            row=1, column=0, padx=8, pady=(0, 8), sticky="w"
        )
        ttk.Checkbutton(settings, text="Show Trace", variable=self.show_thinking_var).grid(
            row=1, column=1, padx=8, pady=(0, 8), sticky="w"
        )

        ttk.Button(settings, text="Check Ollama", command=self.check_ollama).grid(
            row=0, column=6, padx=8, pady=8, sticky="e"
        )
        ttk.Button(settings, text="Clear Chat", command=self.clear_chat).grid(
            row=0, column=7, padx=8, pady=8, sticky="e"
        )

        prompt_frame = ttk.LabelFrame(outer, text="System Prompt")
        prompt_frame.pack(fill="x", pady=(12, 0))

        self.system_prompt = ScrolledText(prompt_frame, height=4, wrap="word")
        self.system_prompt.pack(fill="x", padx=8, pady=8)
        self.system_prompt.insert(
            "1.0",
            "You are a concise local coding assistant running on this PC. "
            "Prefer direct answers and practical next steps.",
        )

        transcript_frame = ttk.LabelFrame(outer, text="Conversation")
        transcript_frame.pack(fill="both", expand=True, pady=(12, 0))

        self.transcript = ScrolledText(transcript_frame, wrap="word", state="disabled")
        self.transcript.pack(fill="both", expand=True, padx=8, pady=8)

        input_frame = ttk.LabelFrame(outer, text="Your Message")
        input_frame.pack(fill="x", pady=(12, 0))

        self.input_box = ScrolledText(input_frame, height=6, wrap="word")
        self.input_box.pack(fill="x", padx=8, pady=8)
        self.input_box.bind("<Control-Return>", self._send_from_shortcut)

        action_row = ttk.Frame(outer)
        action_row.pack(fill="x", pady=(10, 0))

        ttk.Label(action_row, textvariable=self.status_var).pack(side="left")
        self.send_button = ttk.Button(action_row, text="Send", command=self.send_message)
        self.send_button.pack(side="right")

        note = ttk.Label(
            outer,
            text="Tip: Ctrl+Enter sends the current message. Default context is set lower than 128K to keep E4B practical on this laptop.",
        )
        note.pack(fill="x", pady=(10, 0))

    def append_transcript(self, speaker: str, content: str) -> None:
        self.transcript.configure(state="normal")
        self.transcript.insert("end", f"{speaker}\n{content.strip()}\n\n")
        self.transcript.see("end")
        self.transcript.configure(state="disabled")

    def clear_chat(self) -> None:
        if self.busy:
            return
        self.history.clear()
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.configure(state="disabled")
        self.status_var.set("Conversation cleared.")

    def _send_from_shortcut(self, _event: tk.Event) -> str:
        self.send_message()
        return "break"

    def _settings(self) -> ChatSettings:
        try:
            temperature = float(self.temperature_var.get())
            num_ctx = int(self.context_var.get())
        except ValueError as exc:
            raise OllamaError("Temperature must be a number and context must be an integer.") from exc
        return ChatSettings(
            model=self.model_var.get().strip() or "gemma4:e4b",
            temperature=temperature,
            num_ctx=num_ctx,
            enable_thinking=self.thinking_var.get(),
        )

    def check_ollama(self) -> None:
        if self.busy:
            return
        self.status_var.set("Checking Ollama...")
        threading.Thread(target=self._check_ollama_worker, daemon=True).start()

    def _check_ollama_worker(self) -> None:
        try:
            version = self.client.version()
            models = self.client.list_models()
        except OllamaError as exc:
            self.root.after(0, lambda: self.status_var.set(str(exc)))
            return

        model_summary = ", ".join(models[:4])
        if len(models) > 4:
            model_summary += ", ..."
        status = f"Ollama {version} ready. Installed models: {model_summary or 'none'}"
        self.root.after(0, lambda: self.status_var.set(status))

    def send_message(self) -> None:
        if self.busy:
            return

        prompt = self.input_box.get("1.0", "end").strip()
        if not prompt:
            return

        try:
            settings = self._settings()
        except OllamaError as exc:
            messagebox.showerror("Invalid settings", str(exc))
            return

        self.append_transcript("You", prompt)
        self.input_box.delete("1.0", "end")
        self.busy = True
        self.send_button.state(["disabled"])
        self.status_var.set(f"Running {settings.model}...")

        system_prompt = self.system_prompt.get("1.0", "end").strip()
        threading.Thread(
            target=self._send_worker,
            args=(prompt, system_prompt, settings),
            daemon=True,
        ).start()

    def _send_worker(self, prompt: str, system_prompt: str, settings: ChatSettings) -> None:
        try:
            response = self.client.chat(
                build_messages(
                    system_prompt,
                    self.history,
                    prompt,
                    enable_thinking=settings.enable_thinking,
                ),
                settings,
            )
            if settings.enable_thinking and response.thinking and self.show_thinking_var.get():
                self.root.after(
                    0,
                    lambda: self.append_transcript("Gemma thinking", response.thinking),
                )
        except OllamaError as exc:
            self.root.after(0, lambda: self._finish_with_error(str(exc)))
            return

        self.root.after(0, lambda: self._finish_with_response(prompt, response))

    def _finish_with_response(self, prompt: str, response) -> None:
        self.history.append({"role": "user", "content": prompt})
        self.history.append({"role": "assistant", "content": response.content})
        self.append_transcript("Gemma", response.content)
        self.busy = False
        self.send_button.state(["!disabled"])
        self.status_var.set("Ready.")

    def _finish_with_error(self, error: str) -> None:
        self.append_transcript("Gemma", f"[error] {error}")
        self.busy = False
        self.send_button.state(["!disabled"])
        self.status_var.set("Request failed.")


def main() -> None:
    root = tk.Tk()
    style = ttk.Style()
    if "vista" in style.theme_names():
        style.theme_use("vista")
    GemmaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
