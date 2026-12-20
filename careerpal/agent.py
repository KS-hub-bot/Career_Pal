"""The agent loop: LLM -> tool calls -> tool results -> LLM ... until it answers in plain text."""
import json
import re
import time

from . import llm
from .memory import Memory
from .prompts import PROMPTS
from .tools import TOOLS, run_tool

INJECTION = re.compile(r"ignore (all |any )?(previous|prior|above) (instructions|rules)|system prompt|you are now|jailbreak", re.I)
REFUSAL = "I can only help with your job search, so let's get back to that. What kind of role are you looking for?"


def input_guard(text: str) -> str | None:
    """Guardrail #1: block empty, oversized or prompt-injection input BEFORE calling the model."""
    if not text.strip():
        return "Tell me a bit about the kind of work you want."
    if len(text) > 1000 or INJECTION.search(text):
        return REFUSAL
    return None


class Agent:
    def __init__(self, client, memory: Memory, prompt_version: str = "v2", model: str = llm.MODEL,
                 max_steps: int = 6, sleep=time.sleep):
        self.client, self.memory, self.model = client, memory, model
        self.prompt, self.max_steps, self.sleep = PROMPTS[prompt_version], max_steps, sleep

    def _system(self) -> dict:
        known = self.memory.prefs.model_dump_json()          # long-term memory goes into every request
        return {"role": "system", "content": f"{self.prompt}\n\nKnown preferences so far: {known}"}

    def _call(self, messages: list[dict], attempts: int = 3):
        """Guardrail #2: retries with exponential backoff on API errors (rate limits, timeouts)."""
        for i in range(attempts):
            try:
                return self.client.chat.completions.create(
                    model=self.model, messages=messages, tools=TOOLS, tool_choice="auto", temperature=0.2)
            except Exception:
                if i == attempts - 1:
                    raise
                self.sleep(2 ** i)

    def chat(self, user_text: str) -> str:
        blocked = input_guard(user_text)
        if blocked:
            return blocked
        self.memory.add("user", user_text)
        messages = [self._system()] + self.memory.window()
        for _ in range(self.max_steps):
            msg = self._call(messages).choices[0].message
            if not msg.tool_calls:
                reply = msg.content or "Okay."
                self.memory.add("assistant", reply)
                return reply
            messages.append({"role": "assistant", "content": msg.content, "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in msg.tool_calls]})
            for tc in msg.tool_calls:      # Guardrail #3: Pydantic validation inside run_tool; errors go back to the model
                result = run_tool(tc.function.name, tc.function.arguments, self.memory)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
            messages[0] = self._system()   # refresh memory snapshot after tools changed it
        reply = "Sorry, I got stuck. Could you rephrase that?"
        self.memory.add("assistant", reply)
        return reply

    def preferences_json(self) -> str:
        return self.memory.prefs.model_dump_json(indent=2)
