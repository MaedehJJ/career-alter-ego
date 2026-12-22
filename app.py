"""Hugging Face Space entry point: Maede's AI assistant, embedded on majj.ir."""

from __future__ import annotations

import logging
from typing import Any, Iterator

import gradio as gr

from assistant.agent import Assistant
from assistant.config import load_settings
from assistant.memory import VisitorMemory, message_text
from assistant.notify import check as check_telegram, push

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = load_settings()
check_telegram(settings)
assistant = Assistant(settings)

STARTER_QUESTIONS = [
    "What's the project you're proudest of, and why?",
    "How do you decide what to build before writing any code?",
    "How do you evaluate an AI agent before it goes to production?",
    "What are you working on now?",
]

WELCOME = """\
<div class="welcome">
  <p class="welcome-eyebrow">Maede's AI assistant</p>
  <h2>Ask me about Maede's work</h2>
  <p>Projects, the stories behind the numbers, and how she approaches problems.
  I'm an AI, so for anything important, <a href="mailto:{email}">email Maede</a>.</p>
</div>
""".format(email=settings.contact_email)


def chat(message: str, history: list[Any], visitor: VisitorMemory | None) -> Iterator[tuple[str, VisitorMemory]]:
    visitor = visitor if isinstance(visitor, VisitorMemory) else VisitorMemory()
    try:
        for partial in assistant.respond(message, history, visitor):
            yield partial, visitor
    except Exception:  # last line of defence: never show a stack trace to a visitor
        logging.exception("Unexpected error while answering")
        yield (
            "Something went wrong on my side. Please try again, or email Maede at "
            f"{settings.contact_email}.",
            visitor,
        )


def on_feedback(data: gr.LikeData) -> None:
    """Thumbs down sends the answer to Maede, so weak answers can be fixed in the knowledge base."""
    liked = data.liked if isinstance(data.liked, bool) else str(data.liked).lower() in ("true", "like")
    if not liked:
        push(settings, f"A visitor disliked this answer:\n\n{message_text(data.value)[:800]}",
             title="👎 A visitor disliked an answer")


THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.amber,
    neutral_hue=gr.themes.colors.stone,
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    radius_size=gr.themes.sizes.radius_lg,
).set(
    body_background_fill="#0e0c0a",
    body_background_fill_dark="#0e0c0a",
    body_text_color="#f4ede3",
    body_text_color_dark="#f4ede3",
    body_text_color_subdued="#a79d8f",
    body_text_color_subdued_dark="#a79d8f",
    background_fill_primary="#15120f",
    background_fill_primary_dark="#15120f",
    background_fill_secondary="#1a1612",
    background_fill_secondary_dark="#1a1612",
    border_color_primary="#2a241e",
    border_color_primary_dark="#2a241e",
    block_background_fill="transparent",
    block_background_fill_dark="transparent",
    block_border_width="0px",
    input_background_fill="#15120f",
    input_background_fill_dark="#15120f",
    button_primary_background_fill="#e9b45a",
    button_primary_background_fill_dark="#e9b45a",
    button_primary_background_fill_hover="#f0c477",
    button_primary_background_fill_hover_dark="#f0c477",
    button_primary_text_color="#1a1208",
    button_primary_text_color_dark="#1a1208",
    color_accent_soft="#2a2016",
    color_accent_soft_dark="#2a2016",
    link_text_color="#e9b45a",
    link_text_color_dark="#e9b45a",
)

CSS = """
footer { display: none !important; }
html, body { background: #0e0c0a; }
.gradio-container { max-width: 820px !important; margin: 0 auto !important; padding: 12px !important;
  background: transparent !important; }
/* Fill the iframe or phone screen; dvh avoids the mobile address-bar jump */
.gradio-container, .gradio-container > .main { min-height: 100dvh; }
.welcome { text-align: center; padding: 8px 12px; }
.welcome-eyebrow { font-size: 12px; letter-spacing: .16em; text-transform: uppercase; color: #a79d8f; margin: 0 0 6px; }
.welcome h2 { font-size: 22px; margin: 0 0 8px; color: #f4ede3; }
.welcome p { color: #a79d8f; margin: 0 auto; max-width: 30rem; line-height: 1.55; }
.message { font-size: 15px; line-height: 1.6; }
/* Chat area grows to fill the screen so the input stays at the bottom */
.gradio-container .block:has(.bubble-wrap) { flex: 1 1 auto !important; min-height: 0 !important; }
/* Starter questions as tappable cards */
.placeholder-content .examples { gap: 10px !important; }
.placeholder-content button.example { border: 1px solid #2a241e !important; background: #15120f !important;
  border-radius: 14px !important; padding: 12px 16px !important; text-align: left; min-height: 44px;
  transition: border-color .2s, background .2s; }
.placeholder-content button.example:hover, .placeholder-content button.example:focus-visible {
  border-color: rgba(233,180,90,.5) !important; background: #1d1813 !important; }
/* 16px input text stops iOS Safari from zooming in on focus */
textarea, input { font-size: 16px !important; }
@media (max-width: 640px) {
  .gradio-container { padding: 6px !important; }
  .welcome h2 { font-size: 19px; }
}
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
"""

HEAD = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'

with gr.Blocks(title="Maede's AI assistant", fill_height=True) as demo:
    visitor_state = gr.State(VisitorMemory())
    chatbot = gr.Chatbot(
        placeholder=WELCOME,
        height="100%",
        min_height=360,
        layout="bubble",
        buttons=["copy"],
        feedback_options=("Like", "Dislike"),
        show_label=False,
        autoscroll=True,
    )
    gr.ChatInterface(
        fn=chat,
        chatbot=chatbot,
        textbox=gr.Textbox(placeholder="Ask about Maede's work…", max_length=settings.max_message_chars,
                           submit_btn=True, stop_btn=True, show_label=False, lines=1, max_lines=6),
        additional_inputs=[visitor_state],
        additional_outputs=[visitor_state],
        examples=[[question, None] for question in STARTER_QUESTIONS],
        run_examples_on_click=True,
        cache_examples=False,
        fill_height=True,
        autofocus=False,
        concurrency_limit=8,
        api_visibility="private",
    )
    chatbot.like(on_feedback, None, None)


if __name__ == "__main__":
    demo.queue(default_concurrency_limit=8).launch(theme=THEME, css=CSS, head=HEAD, footer_links=[])
