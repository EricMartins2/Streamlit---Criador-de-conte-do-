import json
from pathlib import Path


def get_creator_transcriptions(creator_name: str) -> str:
    """Lê os reels transcritos de um creator e devolve todos em um único texto.

    Args:
        creator_name: Nome da pasta do creator (ex: jeffnippard, kallaway, rourkeheath).
    """
    with open("transcriptions.json", encoding="utf-8") as f:
        data = json.load(f)

    if creator_name not in data:
        return f"Creator '{creator_name}' não encontrado. Disponíveis: {', '.join(data)}"

    return "\n\n".join(
        f"Transcript {i}\n{item['transcription'].strip()}"
        for i, item in enumerate(data[creator_name], 1)
    )


def list_available_creators() -> str:
    """Lista os creators disponíveis no arquivo de transcrições."""
    with open("transcriptions.json", encoding="utf-8") as f:
        data = json.load(f)
    return f"Criadores disponíveis: {', '.join(data)}"


#list_available_creators()


#print(get_creator_transcriptions("jeffnippard"))

