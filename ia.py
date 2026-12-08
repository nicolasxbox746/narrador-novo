
import asyncio
import logging
import time
from pathlib import Path

import httpx
from dotenv import dotenv_values
from google.genai import errors, types


# ============================================================
# CONFIGURACOES
# ============================================================

BASE = Path(__file__).resolve().parent
env = dotenv_values(BASE / ".env")

GROQ_API_KEY = (env.get("GROQ_API_KEY") or "").strip()
OPENROUTER_API_KEY = (
    env.get("OPENROUTER_API_KEY") or ""
).strip()

GROQ_MODEL = "openai/gpt-oss-120b"
OPENROUTER_MODEL = "openrouter/free"

GROQ_URL = (
    "https://api.groq.com/openai/v1/chat/completions"
)

OPENROUTER_URL = (
    "https://openrouter.ai/api/v1/chat/completions"
)

MAX_TOKENS = 2000
TIMEOUT = 60

log = logging.getLogger("NarradorIA")

# Compartilhado entre os dois sistemas.
fila_ia = asyncio.Lock()

# Disponibilidade temporaria dos provedores.
indisponivel_ate = {}
falhas_consecutivas = {}


# ============================================================
# ERROS
# ============================================================

class IAIndisponivel(RuntimeError):
    pass


class RespostaInvalida(RuntimeError):
    pass


class ConteudoBloqueado(RuntimeError):
    pass


# ============================================================
# CONTROLE DE DISPONIBILIDADE
# ============================================================

def disponivel(provedor):
    return time.monotonic() >= indisponivel_ate.get(
        provedor, 0
    )


def registrar_sucesso(provedor):
    falhas_consecutivas.pop(provedor, None)
    indisponivel_ate.pop(provedor, None)


def registrar_falha(provedor, codigo=None):
    quantidade = (
        falhas_consecutivas.get(provedor, 0) + 1
    )

    falhas_consecutivas[provedor] = quantidade

    if codigo in (401, 403):
        espera = 600

    elif codigo == 429:
        espera = min(
            900, 60 * (2 ** min(quantidade - 1, 4))
        )

    else:
        espera = min(
            300, 30 * (2 ** min(quantidade - 1, 4))
        )

    indisponivel_ate[provedor] = (
        time.monotonic() + espera
    )

    log.warning(
        "%s indisponivel. Codigo: %s. "
        "Nova tentativa permitida em %ss.",
        provedor,
        codigo or "sem codigo HTTP",
        espera
    )


# ============================================================
# CONVERSAO DO HISTORICO
# ============================================================

def converter_mensagens(prompt, conteudo):
    mensagens = [
        {
            "role": "system",
            "content": prompt
        }
    ]

    if isinstance(conteudo, str):
        mensagens.append({
            "role": "user",
            "content": conteudo
        })

        return mensagens

    for item in conteudo:
        papel = (
            "assistant"
            if item.role == "model"
            else "user"
        )

        textos = []

        for parte in item.parts or []:
            texto = getattr(parte, "text", None)

            if texto:
                textos.append(texto)

        if textos:
            mensagens.append({
                "role": papel,
                "content": "\n".join(textos)
            })

    return mensagens


# ============================================================
# GEMINI
# ============================================================

async def gerar_gemini(
    cliente,
    modelo,
    prompt,
    conteudo,
    temperatura
):
    resposta = await cliente.aio.models.generate_content(
        model=modelo,
        contents=conteudo,
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            temperature=temperatura,
            max_output_tokens=MAX_TOKENS
        )
    )

    feedback = getattr(
        resposta, "prompt_feedback", None
    )

    bloqueio = getattr(
        feedback, "block_reason", None
    )

    if bloqueio and str(bloqueio).split(".")[-1] not in (
        "BLOCK_REASON_UNSPECIFIED",
        "UNSPECIFIED",
        "0"
    ):
        raise ConteudoBloqueado(
            "Solicitacao bloqueada pelo Gemini."
        )

    for candidato in resposta.candidates or []:
        motivo = str(
            candidato.finish_reason
        ).split(".")[-1]

        if motivo in (
            "SAFETY",
            "BLOCKLIST",
            "PROHIBITED_CONTENT",
            "SPII",
            "RECITATION"
        ):
            raise ConteudoBloqueado(
                "Geracao bloqueada pelo Gemini."
            )

        if motivo == "MAX_TOKENS":
            raise RespostaInvalida(
                "Resposta Gemini incompleta."
            )

    texto = (resposta.text or "").strip()

    if not texto:
        raise RespostaInvalida(
            "Resposta Gemini vazia."
        )

    return texto


# ============================================================
# GROQ E OPENROUTER
# ============================================================

async def gerar_compatível(
    provedor,
    url,
    chave,
    modelo,
    prompt,
    conteudo,
    temperatura
):
    headers = {
        "Authorization": f"Bearer {chave}",
        "Content-Type": "application/json"
    }

    dados = {
        "model": modelo,
        "messages": converter_mensagens(
            prompt, conteudo
        ),
        "temperature": temperatura,
        "stream": False
    }

    if provedor == "Groq":
        dados["max_completion_tokens"] = MAX_TOKENS
        dados["reasoning_effort"] = "low"

    elif provedor == "OpenRouter":
        # Nunca utilizar um modelo pago.
        if modelo != "openrouter/free":
            raise ValueError(
                "Modelo OpenRouter nao autorizado."
            )

        dados["max_tokens"] = MAX_TOKENS

    async with httpx.AsyncClient(
        timeout=TIMEOUT
    ) as cliente:
        resposta = await cliente.post(
            url,
            headers=headers,
            json=dados
        )

        resposta.raise_for_status()

        try:
            resultado = resposta.json()
        except ValueError:
            raise RespostaInvalida(
                "Resposta JSON invalida."
            ) from None

    escolhas = resultado.get("choices") or []

    if not escolhas:
        raise RespostaInvalida(
            "A API nao retornou uma escolha."
        )

    escolha = escolhas[0]

    motivo = escolha.get("finish_reason")

    if motivo == "content_filter":
        raise ConteudoBloqueado(
            "Conteudo bloqueado pelo provedor."
        )

    if motivo != "stop":
        raise RespostaInvalida(
            "Geracao incompleta ou inesperada."
        )

    mensagem = escolha.get("message") or {}

    if mensagem.get("refusal"):
        raise ConteudoBloqueado(
            "Solicitacao recusada pelo provedor."
        )

    texto = mensagem.get("content")

    if not isinstance(texto, str) or not texto.strip():
        raise RespostaInvalida(
            "A API retornou texto vazio."
        )

    return texto.strip()


# ============================================================
# SISTEMA PRINCIPAL DE FALLBACK
# ============================================================

async def gerar_texto(
    cliente_gemini,
    modelo_gemini,
    prompt,
    conteudo,
    temperatura=0.7
):
    async with fila_ia:

        provedores = []

        if cliente_gemini is not None:
            provedores.append("Gemini")

        if GROQ_API_KEY:
            provedores.append("Groq")

        if OPENROUTER_API_KEY:
            provedores.append("OpenRouter")

        for provedor in provedores:

            if not disponivel(provedor):
                continue

            try:
                log.info(
                    "Gerando texto com %s.",
                    provedor
                )

                if provedor == "Gemini":
                    texto = await asyncio.wait_for(
                        gerar_gemini(
                            cliente_gemini,
                            modelo_gemini,
                            prompt,
                            conteudo,
                            temperatura
                        ),
                        timeout=TIMEOUT
                    )

                elif provedor == "Groq":
                    texto = await asyncio.wait_for(
                        gerar_compatível(
                            provedor,
                            GROQ_URL,
                            GROQ_API_KEY,
                            GROQ_MODEL,
                            prompt,
                            conteudo,
                            temperatura
                        ),
                        timeout=TIMEOUT
                    )

                else:
                    texto = await asyncio.wait_for(
                        gerar_compatível(
                            provedor,
                            OPENROUTER_URL,
                            OPENROUTER_API_KEY,
                            OPENROUTER_MODEL,
                            prompt,
                            conteudo,
                            temperatura
                        ),
                        timeout=TIMEOUT
                    )

                registrar_sucesso(provedor)

                log.info(
                    "Texto gerado com sucesso por %s.",
                    provedor
                )

                return texto

            except ConteudoBloqueado:
                # Nao usar outra IA para contornar
                # bloqueios explicitos de seguranca.
                raise

            except errors.APIError as erro:
                codigo = getattr(erro, "code", None)

                registrar_falha(provedor, codigo)

            except httpx.HTTPStatusError as erro:
                codigo = erro.response.status_code

                registrar_falha(provedor, codigo)

            except (
                httpx.RequestError,
                asyncio.TimeoutError,
                RespostaInvalida
            ):
                registrar_falha(provedor)

        raise IAIndisponivel(
            "Nenhuma IA disponivel no momento. "
            "A geracao devera ser tentada novamente."
        )
