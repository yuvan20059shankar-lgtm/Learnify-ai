"""
Learnify AI 2.0 - Provider Registry
Manages all 5 AI providers in priority order:
1. OpenAI -> 2. Gemini -> 3. Groq -> 4. OpenRouter -> 5. Ollama (Local)
"""
from typing import Dict, List, Optional
from app.core.config import settings
from app.services.ai.base_provider import BaseAIProvider
from app.services.ai.openai_provider import OpenAIProvider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.anthropic_provider import AnthropicProvider
from app.services.ai.groq_provider import GroqProvider
from app.services.ai.openrouter_provider import OpenRouterProvider
from app.services.ai.ollama_provider import OllamaProvider


class ProviderRegistry:
    def __init__(self):
        self._providers: Dict[str, BaseAIProvider] = {
            "openai": OpenAIProvider(),
            "gemini": GeminiProvider(),
            "anthropic": AnthropicProvider(),
            "groq": GroqProvider(),
            "openrouter": OpenRouterProvider(),
            "ollama": OllamaProvider(),
        }

    def all_providers(self) -> List[BaseAIProvider]:
        return sorted(self._providers.values(), key=lambda p: p.priority)

    def get(self, provider_id: str) -> Optional[BaseAIProvider]:
        return self._providers.get((provider_id or "").strip().lower())

    def get_ordered_configured(self, preferred_provider: Optional[str] = None) -> List[BaseAIProvider]:
        ordered = self.all_providers()
        pref_id = (preferred_provider or settings.DEFAULT_AI_PROVIDER or "").strip().lower()
        configured = [p for p in ordered if p.is_configured()]
        if pref_id:
            pref = next((p for p in configured if p.id == pref_id), None)
            if pref:
                configured = [pref] + [p for p in configured if p.id != pref_id]
        return configured

    def get_active_provider(self, preferred_provider: Optional[str] = None) -> Optional[BaseAIProvider]:
        configured = self.get_ordered_configured(preferred_provider)
        return configured[0] if configured else None

    def list_statuses(self) -> List[Dict]:
        return [p.get_status() for p in self.all_providers()]

    def list_verified_statuses(self) -> List[Dict]:
        """Verify actual provider connectivity before reporting a provider as active."""
        verified: List[Dict] = []
        for p in self.all_providers():
            st = p.get_status()
            if st.get("configured"):
                if p.id == "ollama":
                    # get_status() already verified live /api/tags reachability & installed models
                    reachable = bool(st.get("server_running") and st.get("available_models"))
                    st["reachable"] = reachable
                    st["active"] = reachable
                    st["health_message"] = (
                        f"Ollama server reachable ({len(st.get('available_models', []))} model(s))"
                        if reachable
                        else "Ollama server not reachable"
                    )
                else:
                    try:
                        probe = p.test_connection()
                        reachable = bool(probe.get("connected") or probe.get("ok"))
                        st["reachable"] = reachable
                        st["active"] = reachable
                        st["health_message"] = probe.get("message", "")
                    except Exception as exc:
                        st["reachable"] = False
                        st["active"] = False
                        st["health_message"] = str(exc)[:120]
            else:
                st["reachable"] = False
                st["active"] = False
                st["health_message"] = "Not configured"
            verified.append(st)
        return verified


provider_registry = ProviderRegistry()
