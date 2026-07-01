"""Chat API endpoints with DeepSeek-style streaming reasoning."""

import asyncio
import json
import re
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.core.router import route, parse_intents
from app.tools.web_search import WebSearchTool
from app.core.llm import LLMClient

router = APIRouter()
web_tool = WebSearchTool()


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    use_web: bool = False
    deep_thinking: bool = True


@router.post("/send")
async def send_message(req: ChatRequest):
    """Non-streaming chat – returns the full answer."""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    prompt = await _build_prompt(req)
    response, _ = await route(prompt, user_id=req.conversation_id or "dashboard")
    return {"response": response, "conversation_id": req.conversation_id or "default"}


@router.post("/stream")
async def stream_message(req: ChatRequest):
    """
    Streaming chat – sends reasoning first, then the final answer.
    The frontend displays the reasoning in a collapsible "thinking" box.
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    prompt = await _build_prompt(req)

    async def event_stream():
        # 1. Emit the user message for the chat UI
        yield f"data: {json.dumps({'type': 'user_message', 'content': req.message})}\n\n"

        # 2. Stream the LLM response
        client = LLMClient()
        try:
            ollama = client._get_client()
            stream = ollama.chat(
                model=client.model,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
                options={"temperature": 0.7},
            )

            reasoning_buffer = []
            answer_buffer = []
            in_answer = False

            for chunk in stream:
                try:
                    token = chunk.get("message", {}).get("content", "")
                except (ValueError, ConnectionError, TimeoutError) as e:
                    continue
                if not token:
                    continue

                # Look for the marker that separates reasoning from answer
                if "<answer>" in token:
                    in_answer = True
                    # Send any remaining reasoning
                    if reasoning_buffer:
                        yield f"data: {json.dumps({'type': 'reasoning_final', 'content': ''.join(reasoning_buffer)})}\n\n"
                    continue

                if not in_answer:
                    reasoning_buffer.append(token)
                    # Stream reasoning every few tokens
                    if len(reasoning_buffer) % 5 == 0:
                        yield f"data: {json.dumps({'type': 'reasoning', 'content': ''.join(reasoning_buffer)})}\n\n"
                else:
                    answer_buffer.append(token)
                    yield f"data: {json.dumps({'type': 'answer', 'content': token})}\n\n"

            # Final flush
            if reasoning_buffer:
                yield f"data: {json.dumps({'type': 'reasoning_final', 'content': ''.join(reasoning_buffer)})}\n\n"
            if answer_buffer:
                yield f"data: {json.dumps({'type': 'answer_final', 'content': ''.join(answer_buffer)})}\n\n"

        except (ValueError, ConnectionError, TimeoutError) as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


async def _build_prompt(req: ChatRequest) -> str:
    """Build the prompt with optional web context, memory context, and deep-thinking instructions."""
    from app.memory.knowledge_store import knowledge

    message = req.message.strip()
    web_context = ""

    if req.use_web:
        web_tool.reset_counter("chat")
        results = web_tool.search(message, num_results=3)
        for r in results[:2]:
            content = web_tool.fetch_page(r["url"])
            if content:
                web_context += f"Source: {r['url']}\n{content[:500]}\n\n"

    # Inject memory context
    memory_context = ""
    past_research = knowledge.search_research(message)
    past_lessons = knowledge.get_lessons(5, success_only=True)

    if past_research:
        memory_context += "Relevant past research:\n"
        for r in past_research[:3]:
            memory_context += f"- {r.get('topic')}: {r.get('summary', '')[:200]}\n"
    if past_lessons:
        memory_context += "Past successes:\n"
        for l in past_lessons[:3]:
            memory_context += f"- {l.get('summary')}\n"

    if req.deep_thinking:
        return f"""You are Nexus, a highly intelligent AI assistant. Think deeply before answering.

First, reason through the problem step-by-step. Consider multiple angles, analyze the information, and work through the logic carefully.

Then, when your reasoning is complete, output "<answer>" followed by your final, concise answer.

{memory_context}

{web_context if web_context else ""}
User: {message}

Think step-by-step and then answer:"""

    return f"""{memory_context}\n\n{web_context if web_context else ""}User: {message}"""


@router.get("/", status_code=200)
async def list_chats() -> dict:
    return {"chats": [], "message": "Chat endpoints placeholder"}


@router.post("/", status_code=201)
async def create_chat(message: str = "", use_llm: bool = False) -> dict:
    if not message:
        return {"intent": None, "worker": None, "message": "No message provided"}

    intents = parse_intents(message)
    top_intent = intents[0][0] if intents else "chat"
    top_confidence = intents[0][1] if intents else 0.0

    response = None
    if use_llm:
        from app.core.llm import ask_llm
        response = await ask_llm(message)

    return {
        "intent": top_intent,
        "confidence": top_confidence,
        "llm_response": response,
        "message": f"Intent classified: {top_intent} (confidence: {top_confidence:.2f})"
    }
