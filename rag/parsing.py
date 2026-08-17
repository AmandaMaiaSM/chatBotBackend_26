"""Extração de texto de PDF (pdfplumber) e Word (python-docx), com remoção de
cabeçalho/rodapé repetido e marcação de seções, para sustentar um chunking
sensível à estrutura do documento."""
from pathlib import Path

import pdfplumber
from docx import Document as DocxDocument


def _detectar_linhas_repetidas(linhas_por_pagina: list[list[str]], limiar: float = 0.6) -> set[str]:
    """Linhas que aparecem como primeira/última linha em muitas páginas costumam
    ser cabeçalho/rodapé (numeração, nome do órgão, etc.) — não são conteúdo."""
    if len(linhas_por_pagina) < 3:
        return set()

    contagem: dict[str, int] = {}
    for linhas in linhas_por_pagina:
        candidatas = {linhas[0].strip(), linhas[-1].strip()} if linhas else set()
        for candidata in candidatas:
            if candidata:
                contagem[candidata] = contagem.get(candidata, 0) + 1

    total_paginas = len(linhas_por_pagina)
    return {linha for linha, n in contagem.items() if n / total_paginas >= limiar}


def extrair_paginas_pdf(caminho: Path) -> list[dict]:
    """Retorna uma lista de {"pagina": int, "texto": str}, já sem ruído de cabeçalho/rodapé."""
    with pdfplumber.open(str(caminho)) as pdf:
        paginas_brutas = [(i, (pagina.extract_text() or "")) for i, pagina in enumerate(pdf.pages, start=1)]

    linhas_por_pagina = [texto.split("\n") for _, texto in paginas_brutas]
    ruido = _detectar_linhas_repetidas(linhas_por_pagina)

    resultado = []
    for (numero, _texto), linhas in zip(paginas_brutas, linhas_por_pagina):
        linhas_limpas = [linha for linha in linhas if linha.strip() not in ruido]
        texto_limpo = "\n".join(linhas_limpas).strip()
        if texto_limpo:
            resultado.append({"pagina": numero, "texto": texto_limpo})
    return resultado


def extrair_secoes_docx(caminho: Path) -> list[dict]:
    """Usa os estilos de parágrafo (Heading 1/2/...) do Word para agrupar o texto
    por seção. Retorna uma lista de {"secao": str | None, "texto": str}."""
    documento = DocxDocument(str(caminho))

    secoes: list[dict] = []
    secao_atual = {"secao": None, "paragrafos": []}

    for paragrafo in documento.paragraphs:
        texto = paragrafo.text.strip()
        if not texto:
            continue
        estilo = (paragrafo.style.name or "").lower() if paragrafo.style else ""
        if estilo.startswith("heading") or estilo.startswith("título"):
            if secao_atual["paragrafos"]:
                secoes.append(secao_atual)
            secao_atual = {"secao": texto, "paragrafos": []}
        else:
            secao_atual["paragrafos"].append(texto)

    if secao_atual["paragrafos"]:
        secoes.append(secao_atual)

    return [
        {"secao": s["secao"], "texto": "\n".join(s["paragrafos"])}
        for s in secoes
        if s["paragrafos"]
    ]
