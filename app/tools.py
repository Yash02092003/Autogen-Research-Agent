import re
from app import config
from app.schemas import Evidence

STOPWORDS = set("a an and are as at be by can do does explain for from how in is it its main of on or "
                "should that the their they this to use used what when which why with".split())

def words(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]", text.lower())
    return {t[:-1] if len(t) > 3 and t.endswith("s") else t for t in tokens if t not in STOPWORDS}

def search_local_documents(query: str, top_k: int = 4) -> list[Evidence]:
    terms = words(query)
    needed = min(2 , len(terms))
    hits = []
    for path in sorted(config.KNOWLEDGE_DIR.glob("*.md")):
        paragraphs = re.split(r"\n\s*\n", path.read_text(encoding='utf-8').strip())
        title = words(paragraphs[0]) if paragraphs[0].startswith("#") else set()
        for index, paragraph in enumerate(paragraphs):
            if paragraph.startswith("#"):
                continue
            score = len(terms & (words(paragraph) | title))
            if terms and score >= needed:
                hits.append((score, Evidence(source_id=f"{path.name}#p{index}", file_name=path.name, excerpt=paragraph)))

    hits.sort(key=lambda h : h[0], reverse=True)
    return [evidence for _, evidence in hits[:top_k]]

