"""
Interface Streamlit para o agente copywriter.

Como rodar (na mesma pasta do agente.py, transcriptions.json e prompts/):
    pip install streamlit
    streamlit run app_streamlit.py
"""

import json
import os
import uuid
from pathlib import Path

import requests
import streamlit as st

# ----------------------------------------------------------------------------
# Configuração da página
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Estúdio de Roteiros",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

TRANSCRIPTIONS_FILE = Path("transcriptions.json")

# ----------------------------------------------------------------------------
# Estilo
# ----------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=DM+Sans:wght@400;500;600&display=swap');

:root {
    --bg: #07080F;
    --card: #0F1220;
    --card-hover: #141830;
    --line: #232845;
    --text: #E9ECFF;
    --muted: #8A91B8;
    --neon: #00F0FF;
    --neon-2: #FF2BD6;
    --glow: 0 0 0 1px rgba(0, 240, 255, .55), 0 0 18px rgba(0, 240, 255, .35);
    --glow-2: 0 0 0 1px rgba(255, 43, 214, .55), 0 0 18px rgba(255, 43, 214, .35);
}

html, body, [class*="css"], .stMarkdown, .stTextInput, .stChatInput {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(900px 420px at 85% -10%, rgba(255, 43, 214, .16), transparent 60%),
        radial-gradient(800px 400px at 5% 0%, rgba(0, 240, 255, .12), transparent 60%),
        var(--bg);
    color: var(--text);
}
.stApp p, .stApp li, .stApp span, .stApp label, .stApp code { color: var(--text); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 980px; }

/* Sem barra lateral */
section[data-testid="stSidebar"],
div[data-testid="stSidebarCollapsedControl"],
div[data-testid="collapsedControl"] { display: none !important; }

/* Cabeçalho principal */
.hero h1 {
    font-family: 'Bricolage Grotesque', sans-serif;
    font-weight: 800;
    font-size: 3rem;
    line-height: 1.02;
    letter-spacing: -0.03em;
    color: var(--text);
    margin: 0 0 .6rem 0;
}
.hero p {
    color: var(--muted);
    font-size: 1.1rem;
    max-width: 52ch;
    margin: 0 0 1.5rem 0;
}
.hero .marca {
    color: var(--neon);
    text-shadow: 0 0 14px rgba(0, 240, 255, .75), 0 0 36px rgba(0, 240, 255, .35);
}

/* Cartões de formato */
.stButton > button {
    border-radius: 12px;
    font-weight: 600;
}
div[data-testid="stHorizontalBlock"] .stButton > button {
    width: 100%;
    min-height: 92px;
    text-align: left;
    background: var(--card);
    color: var(--text);
    border: 1px solid var(--line);
    white-space: normal;
    transition: box-shadow .15s, border-color .15s, transform .15s;
}
div[data-testid="stHorizontalBlock"] .stButton > button p { color: var(--text); }
div[data-testid="stHorizontalBlock"] .stButton > button:hover {
    background: var(--card-hover);
    border-color: var(--neon);
    box-shadow: var(--glow);
    color: var(--text);
    transform: translateY(-2px);
}
div[data-testid="stHorizontalBlock"] .stButton > button:focus-visible {
    outline: 2px solid var(--neon-2);
    outline-offset: 2px;
}

/* Botão "Nova conversa" */
.stButton > button:not(div[data-testid="stHorizontalBlock"] *) {
    background: transparent;
    color: var(--neon-2);
    border: 1px solid var(--neon-2);
}
.stButton > button:not(div[data-testid="stHorizontalBlock"] *):hover {
    box-shadow: var(--glow-2);
    color: var(--neon-2);
    border-color: var(--neon-2);
}

/* Aviso de formato escolhido */
div[data-testid="stAlert"] {
    background: rgba(0, 240, 255, .08);
    border: 1px solid rgba(0, 240, 255, .4);
    border-radius: 12px;
}

/* Chat */
div[data-testid="stChatMessage"] {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 1rem 1.2rem;
}
div[data-testid="stChatInput"] {
    border-radius: 16px;
    background: var(--card);
    border: 1px solid var(--line);
    transition: box-shadow .15s, border-color .15s;
}
div[data-testid="stChatInput"]:focus-within {
    border-color: var(--neon);
    box-shadow: var(--glow);
}
div[data-testid="stChatInput"] textarea {
    background: transparent;
    color: var(--text);
}
div[data-testid="stChatInput"] textarea::placeholder { color: var(--muted); }
div[data-testid="stChatInput"] button { color: var(--neon); }
div[data-testid="stBottom"], div[data-testid="stBottom"] > div { background: transparent; }

@media (prefers-reduced-motion: reduce) {
    * { transition: none !important; }
}
</style>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# Plano, código de acesso e limite de uso (Supabase)
#   A contagem é feita AQUI, pelo próprio app, antes de gerar o roteiro.
#   Ela não depende da OpenAI nem da Tavily: cada mensagem enviada = 1 requisição.
# ----------------------------------------------------------------------------
PRECO_PLANO = "R$ 4,00"
BENEFICIOS = [
    "Roteiros virais",
    "Referências que viralizaram",
    "5 requisições para o programa",
]
PAUSA_SEG = 5               # pausa mínima entre duas requisições do mesmo código

MENSAGENS = {
    "codigo_invalido": "Código inválido.",
    "inativo": "Este código foi desativado.",
    "expirado": "Este código expirou. Renove sua assinatura.",
    "aguarde": "Aguarde alguns segundos antes de enviar outro pedido.",
    "limite_diario": "Você atingiu o limite de requisições de hoje.",
    "limite_mensal": "Você usou todas as requisições do seu plano neste mês.",
    "erro_servico": "Não foi possível verificar seu acesso agora. Tente novamente em instantes.",
}


def segredo(nome, padrao=None):
    """Lê de .streamlit/secrets.toml (local) ou Settings > Secrets (nuvem)."""
    try:
        return st.secrets[nome]
    except Exception:
        return padrao


# O agente lê as chaves do ambiente (.env). Na nuvem não há .env: copiamos dos Secrets.
for _nome in ("OPENAI_API_KEY", "TAVILY_API_KEY"):
    if segredo(_nome):
        os.environ.setdefault(_nome, str(segredo(_nome)))


def supabase_configurado() -> bool:
    return bool(segredo("SUPABASE_URL")) and bool(segredo("SUPABASE_SERVICE_KEY"))


def supa_rpc(funcao: str, corpo: dict) -> dict:
    chave = str(segredo("SUPABASE_SERVICE_KEY")).strip()
    base = str(segredo("SUPABASE_URL")).strip().rstrip("/")
    if base.endswith("/rest/v1"):
        base = base[: -len("/rest/v1")].rstrip("/")
    resp = requests.post(
        f"{base}/rest/v1/rpc/{funcao}", json=corpo, timeout=15,
        headers={"apikey": chave, "Authorization": f"Bearer {chave}",
                 "Content-Type": "application/json"},
    )
    resp.raise_for_status()
    return resp.json()


def _detalhe(erro: Exception) -> str:
    """Detalhe técnico só aparece se você criar o segredo MODO_DEBUG = true."""
    if not segredo("MODO_DEBUG"):
        return ""
    if isinstance(erro, requests.HTTPError) and erro.response is not None:
        return f" (HTTP {erro.response.status_code}: {erro.response.text[:200]})"
    return f" ({type(erro).__name__})"


def consultar_codigo(codigo: str):
    """O que o código libera e quanto já foi usado (não gasta requisição)."""
    if not codigo.strip():
        return None
    try:
        return supa_rpc("roteiros_status_codigo", {"p_codigo": codigo.strip()})
    except Exception as erro:
        return {"ok": False, "motivo": "erro_servico", "detalhe": _detalhe(erro)}


def reservar_uso(codigo: str):
    """Confere tudo e registra 1 requisição ANTES de chamar o agente."""
    if not codigo.strip():
        return False, "Digite seu código de acesso no campo “Código de acesso” acima."
    try:
        r = supa_rpc("roteiros_reservar_uso", {"p_codigo": codigo.strip(),
                                              "p_pausa_seg": PAUSA_SEG})
        if r.get("ok"):
            return True, ""
        return False, MENSAGENS.get(r.get("motivo"), "Acesso negado.")
    except Exception as erro:
        return False, MENSAGENS["erro_servico"] + _detalhe(erro)


st.markdown(
    """
<style>
div[data-testid="stLinkButton"] a {
    background: transparent; color: var(--neon); border: 1px solid var(--neon);
    border-radius: 12px; font-weight: 600; padding: .6rem 1.4rem;
}
div[data-testid="stLinkButton"] a:hover { box-shadow: var(--glow); color: var(--neon); }
div[data-testid="stRadio"] label p { color: var(--text); }
div[data-testid="stTextInput"] div[data-baseweb="input"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    transition: box-shadow .15s, border-color .15s;
}
div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
    border-color: var(--neon); box-shadow: var(--glow);
}
div[data-testid="stTextInput"] input { background: transparent; color: var(--text); }
div[data-testid="stTextInput"] input::placeholder { color: var(--muted); }
</style>
""",
    unsafe_allow_html=True,
)


def mostrar_plano():
    itens = "".join(
        f'<li style="margin:.45rem 0;font-size:1.05rem;">'
        f'<span style="color:var(--neon);font-weight:700;margin-right:.6rem;">✓</span>{b}</li>'
        for b in BENEFICIOS
    )
    st.markdown(
        f"""
<div class="hero"><h1>Escolha o <span class="marca">plano</span>.</h1></div>
<div style="background:var(--card);border:1px solid var(--line);border-radius:16px;
            padding:1.6rem 1.8rem;max-width:480px;margin-bottom:1rem;">
  <div style="color:var(--muted);font-weight:600;letter-spacing:.08em;">PLANO BÁSICO</div>
  <div style="font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:2.8rem;
              line-height:1.1;margin:.3rem 0 .6rem 0;">{PRECO_PLANO}
    <span style="font-size:1rem;color:var(--muted);font-weight:500;">/ mês</span></div>
  <ul style="list-style:none;padding:0;margin:0;">{itens}</ul>
</div>
""",
        unsafe_allow_html=True,
    )
    url = str(segredo("CHECKOUT_URL", "") or "")
    if url.startswith("http"):
        st.link_button("Assinar agora", url)
    else:
        st.button("Assinar agora", disabled=True, help="Link de pagamento ainda não configurado.")
    st.info("Depois do pagamento aprovado, você recebe um **código de acesso**. "
            "Digite-o na aba Estúdio, em “Código de acesso”.")


# ----------------------------------------------------------------------------
# Dados
# ----------------------------------------------------------------------------
FORMATOS = {
    "🎣 Ganchos": {
        "titulo": "Ganchos",
        "descricao": "10 aberturas para parar o scroll",
        "prompt": "Crie 10 ganchos (primeiros 3 segundos) para Reels sobre o tema: {tema}.",
    },
    "🎬 Roteiro de Reels": {
        "titulo": "Roteiro de Reels",
        "descricao": "Gancho, desenvolvimento e CTA",
        "prompt": "Escreva um roteiro completo de Reels (gancho, desenvolvimento e CTA) sobre: {tema}.",
    },
    "💡 Ideias de conteúdo": {
        "titulo": "Ideias de conteúdo",
        "descricao": "Uma semana de pautas",
        "prompt": "Me dê 7 ideias de Reels para uma semana de conteúdo sobre: {tema}.",
    },
    "✍️ Legenda": {
        "titulo": "Legenda",
        "descricao": "Legenda com CTA e hashtags",
        "prompt": "Escreva uma legenda para um Reels sobre {tema}, com CTA e hashtags.",
    },
}


@st.cache_resource(show_spinner="Carregando o agente…")
def carregar_agente():
    from agente import copywriter  # importa o agente já configurado

    return copywriter


# ----------------------------------------------------------------------------
# Estado da sessão
# ----------------------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None  # prompt vindo dos botões de formato


def nova_conversa():
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.pending = None


# ----------------------------------------------------------------------------
# Navegação (sem barra lateral): Estúdio ou Plano
# ----------------------------------------------------------------------------
pagina = st.radio("Página", ["🎬 Estúdio", "💳 Plano"], horizontal=True,
                  label_visibility="collapsed")
if pagina == "💳 Plano":
    mostrar_plano()
    st.stop()

# ----------------------------------------------------------------------------
# Cabeçalho
# ----------------------------------------------------------------------------
st.markdown(
    """
<div class="hero">
    <h1>Do <span class="marca">tema</span> ao roteiro pronto para gravar.</h1>
    <p>Escolha o formato, diga o assunto e receba o texto pronto.</p>
</div>
""",
    unsafe_allow_html=True,
)

if st.session_state.messages:
    st.button("＋ Nova conversa", on_click=nova_conversa)

# Código de acesso (a barra aparece sempre; o chat só libera com código válido)
codigo = st.text_input(
    "🔑 Código de acesso",
    type="password",
    key="codigo",
    placeholder="Cole aqui o código recebido após o pagamento e aperte Enter",
)
acesso_ok = False   # vira True só com código válido e requisições disponíveis
esgotado = False
if supabase_configurado():
    info = consultar_codigo(codigo)
    if info and info.get("ok"):
        usados, limite = info.get("usados_mes", 0), info.get("limite_mensal", 0)
        esgotado = (usados >= limite) or (info.get("usados_dia", 0) >= info.get("limite_diario", 0))
        acesso_ok = not esgotado
        st.caption(f"✅ Código válido · requisições usadas no mês: {usados}/{limite}")
    elif info:
        st.error(MENSAGENS.get(info.get("motivo"), "Código inválido.")
                 + (info.get("detalhe") or ""))
elif segredo("MODO_DEBUG"):
    st.caption("Supabase não configurado: o chat permanece bloqueado.")

# Cartões de formato (só aparecem enquanto o chat está vazio)
if not st.session_state.messages:
    cols = st.columns(len(FORMATOS))
    for col, (rotulo, info) in zip(cols, FORMATOS.items()):
        with col:
            if st.button(f"{rotulo}\n\n{info['descricao']}", key=f"fmt_{rotulo}",
                         disabled=not acesso_ok):
                st.session_state.pending = info["prompt"]
                st.rerun()

    # Se o usuário clicou num formato, pede o tema
    if st.session_state.pending:
        st.info("Agora escreva o tema do vídeo na caixa de mensagem abaixo.")

# ----------------------------------------------------------------------------
# Histórico do chat
# ----------------------------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🎬" if msg["role"] == "assistant" else None):
        st.markdown(msg["content"])


# ----------------------------------------------------------------------------
# Montagem do prompt enviado ao agente
# ----------------------------------------------------------------------------
def montar_prompt(texto_usuario: str) -> str:
    if st.session_state.pending:
        texto_usuario = st.session_state.pending.format(tema=texto_usuario)
    return texto_usuario


# ----------------------------------------------------------------------------
# Entrada do usuário
# ----------------------------------------------------------------------------
if esgotado:
    placeholder = "Você usou todas as requisições do seu plano"
elif not acesso_ok:
    placeholder = "Digite um código de acesso válido acima para liberar o chat"
elif st.session_state.pending:
    placeholder = "Qual é o tema do vídeo?"
else:
    placeholder = "Peça um roteiro, ganchos, ideias… ou escolha um formato acima"

if entrada := st.chat_input(placeholder, disabled=not acesso_ok):
    # 1) Carrega o agente ANTES de contar: se faltar algum pacote/arquivo de instalação,
    #    o cliente não perde uma das 5 requisições.
    agente, erro_carga = None, None
    try:
        agente = carregar_agente()
    except Exception as e:
        erro_carga = e

    if erro_carga is not None:
        aviso = ("O serviço está indisponível no momento. Tente novamente mais tarde. "
                 "Nenhuma requisição foi descontada.")
        if segredo("MODO_DEBUG"):
            aviso += f"\n\n`{erro_carga}`"
        st.error(aviso)
    else:
        # 2) Conta 1 requisição ANTES de gerar (a verificação final é sempre no servidor)
        liberado, motivo = reservar_uso(codigo)

        if not liberado:
            st.error(motivo)
        else:
            prompt_final = montar_prompt(entrada)
            st.session_state.pending = None

            st.session_state.messages.append({"role": "user", "content": entrada})
            with st.chat_message("user"):
                st.markdown(entrada)

            with st.chat_message("assistant", avatar="🎬"):
                try:
                    def gerar():
                        for chunk in agente.run(
                            prompt_final,
                            stream=True,
                            session_id=st.session_state.session_id,
                        ):
                            conteudo = getattr(chunk, "content", None)
                            if isinstance(conteudo, str) and conteudo:
                                yield conteudo

                    with st.spinner("Escrevendo…"):
                        resposta = st.write_stream(gerar())
                except Exception as e:
                    resposta = "Não consegui gerar a resposta agora. Tente novamente em instantes."
                    if segredo("MODO_DEBUG"):
                        resposta += f"\n\n`{e}`"
                    st.error(resposta)

            st.session_state.messages.append({"role": "assistant", "content": resposta})
            st.rerun()
