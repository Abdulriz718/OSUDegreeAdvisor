import logging
from typing import List, Optional
import httpx

from app.core.config import settings
from app.schemas.chat import ChatMessage, ChatRequest, ChatResponse, Citation
from app.services.retrieval import retrieval_service

logger = logging.getLogger(__name__)


class RAGService:
    """End-to-end RAG pipeline for answering degree and course questions with citations."""

    def __init__(self):
        self.api_key = settings.LLM_API_KEY.strip()
        self.model = settings.LLM_MODEL
        self.provider = settings.LLM_PROVIDER.lower()

    def generate_response(self, request: ChatRequest) -> ChatResponse:
        """Run retrieval and generate grounded response with citations."""
        query = request.message.strip()

        # Extract metadata filters if passed in request
        min_level = request.filters.min_level if request.filters else None
        max_level = request.filters.max_level if request.filters else None

        # 1. Retrieve top matching chunks using hybrid search
        scored_chunks = retrieval_service.search(
            query=query,
            top_k=4,
            min_level=min_level,
            max_level=max_level
        )

        # 2. Extract citations
        citations: List[Citation] = retrieval_service.chunks_to_citations(scored_chunks)

        # 3. Check for specific course prerequisite lookup
        detected_codes = retrieval_service.extract_course_codes_from_query(query)
        is_prereq_query = any(w in query.lower() for w in ["prereq", "need before", "require", "take before", "can i take"])

        # 4. Generate answer: use external LLM if API key provided, else synthesize grounded answer
        if self.api_key and self.provider == "openai":
            try:
                answer = self._call_openai_llm(query, scored_chunks, request.history)
                return ChatResponse(answer=answer, citations=citations)
            except Exception as e:
                logger.warning(f"OpenAI API call failed ({e}). Falling back to grounded synthesizer.")

        # Grounded synthesized answer
        answer = self._synthesize_grounded_answer(query, scored_chunks, detected_codes, is_prereq_query)
        return ChatResponse(answer=answer, citations=citations)

    def _synthesize_grounded_answer(
        self,
        query: str,
        scored_chunks: list,
        detected_codes: List[str],
        is_prereq_query: bool
    ) -> str:
        """Synthesize answer grounded directly in retrieved chunks."""
        if not scored_chunks:
            return (
                "I could not locate specific records matching your query in the OSU CSE course catalog or degree checklists. "
                "Please check the course number (e.g., CSE 2221, CSE 3902) or specify your degree track."
            )

        # If user asks what they need before taking a course
        if is_prereq_query and detected_codes:
            target_code = detected_codes[0]
            prereq_info = retrieval_service.get_prerequisites_for_course(target_code)
            if prereq_info and prereq_info["prerequisites"]:
                prereqs = prereq_info["prerequisites"]
                expr = prereq_info["prerequisite_expression"]
                bullet_points = "\n".join([f"- **{p}**" for p in prereqs])
                return (
                    f"To take **{target_code}** ({prereq_info['title']}), you must satisfy the following prerequisites:\n\n"
                    f"{bullet_points}\n\n"
                    f"**Prerequisite Summary:** `{expr}`\n\n"
                    f"Additionally, students must meet major enrollment standing requirements (CSE, CIS, Data Analytics, or approved engineering major)."
                )

        # General answers synthesized from top retrieved chunks
        top_chunk, _ = scored_chunks[0]
        sections = []
        for chunk, score in scored_chunks[:3]:
            sections.append(f"### {chunk.title}\n{chunk.content}")

        context_summary = "\n\n".join(sections)
        return (
            f"Based on the official OSU Computer Science curriculum documents:\n\n"
            f"{context_summary}\n\n"
            f"*Please refer to the source citations below for full syllabus and checklist details.*"
        )

    def _call_openai_llm(self, query: str, scored_chunks: list, history: Optional[List[ChatMessage]]) -> str:
        """Query OpenAI API with context chunks and citation instructions."""
        context_parts = []
        for i, (chunk, _) in enumerate(scored_chunks, start=1):
            context_parts.append(f"[Source {i} - {chunk.title}]\n{chunk.content}")

        context_str = "\n\n".join(context_parts)

        system_prompt = (
            "You are an academic advisor for Ohio State University (OSU) Computer Science & Engineering (CSE) students. "
            "Answer the student's question accurately using ONLY the provided official context excerpts. "
            "Be clear about prerequisite chains, course codes, credit hours, and degree tracks. "
            "Cite which courses or checklist documents your answers come from."
        )

        messages = [{"role": "system", "content": system_prompt}]

        if history:
            for msg in history[-4:]:
                messages.append({"role": msg.role, "content": msg.content})

        user_content = f"Official OSU Catalog & Degree Context:\n{context_str}\n\nStudent Question: {query}"
        messages.append({"role": "user", "content": user_content})

        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2
        }

        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]


rag_service = RAGService()
