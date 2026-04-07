"""
ingest.py — Document loading, hierarchical chunking, and LanceDB indexing.

Loads legal PDFs from a directory, applies section-aware hierarchical chunking,
and stores both parent (section) and child (clause) nodes in LanceDB with full
source metadata. Retrieval operates on child nodes; citations point to parents.
"""

import argparse
import hashlib
import json
import logging
import re
from pathlib import Path

import yaml
from llama_index.core import SimpleDirectoryReader, StorageContext
from llama_index.core.node_parser import HierarchicalNodeParser, get_leaf_nodes
from llama_index.core.schema import TextNode
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.lancedb import LanceDBVectorStore

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def build_document_id(file_path: Path) -> str:
    """Stable, traceable document ID derived from filename."""
    return file_path.stem.lower().replace(" ", "_")


def load_documents(docs_dir: str) -> list:
    """
    Load PDFs from directory using LlamaIndex SimpleDirectoryReader.
    Attaches document_id and source_path to each document's metadata.
    """
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        raise FileNotFoundError(f"Documents directory not found: {docs_dir}")

    supported_exts = [".pdf", ".txt"]
    doc_files = [f for ext in supported_exts for f in docs_path.glob(f"*{ext}")]
    if not doc_files:
        raise ValueError(
            f"No supported documents (.pdf, .txt) found in {docs_dir}. "
            f"Run download_corpus.py first."
        )

    log.info(f"Loading {len(doc_files)} documents from {docs_dir}")

    reader = SimpleDirectoryReader(
        input_dir=str(docs_path),
        required_exts=supported_exts,
        filename_as_id=True,
    )
    documents = reader.load_data()

    # Load document manifest for dates and additional metadata
    manifest_path = docs_path / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        with open(manifest_path) as f:
            manifest = {doc["document_id"]: doc for doc in json.load(f)}
        log.info(f"Loaded manifest with {len(manifest)} entries")

    # Attach stable document_id and source metadata to each document
    for doc in documents:
        source_path = Path(doc.metadata.get("file_path", ""))
        doc_id = build_document_id(source_path)
        doc.metadata["document_id"] = doc_id
        doc.metadata["source_path"] = str(source_path)
        # Prefer manifest date; fall back to empty string
        doc.metadata["document_date"] = manifest.get(doc_id, {}).get("date", "")

    log.info(f"Loaded {len(documents)} document pages")
    return documents


def build_node_parser(config: dict) -> HierarchicalNodeParser:
    """
    Hierarchical parser: parent nodes (sections) contain child nodes (clauses).

    Child: 256 tokens, 50 overlap — precise retrieval unit, within embedding ceiling.
    Parent: 1024 tokens, no overlap — section boundary is legally meaningful.
    """
    chunking = config["chunking"]
    return HierarchicalNodeParser.from_defaults(
        chunk_sizes=[
            chunking["parent_chunk_size"],
            chunking["child_chunk_size"],
        ],
        chunk_overlap=chunking["child_chunk_overlap"],
    )


def assign_chunk_ids(nodes: list) -> list:
    """
    Assign stable, traceable chunk_ids to all nodes.
    ID is derived from document_id + content hash — deterministic across re-ingestion.
    """
    for node in nodes:
        doc_id = node.metadata.get("document_id", "unknown")
        content_hash = hashlib.md5(node.text.encode()).hexdigest()[:8]
        node.id_ = f"{doc_id}_{content_hash}"
        node.metadata["chunk_id"] = node.id_
    return nodes


def build_section_map(documents: list) -> dict[str, list[tuple[int, str]]]:
    """
    Pre-parse each document's full text to build a sorted list of
    (char_offset, section_name) boundaries.

    Lookup: given a chunk's start_char_idx, find the last boundary whose
    offset is <= that index — that is the section the chunk belongs to.
    This handles chunks that sit entirely within a section with no heading
    in their own text.

    Patterns:
      gdpr           — "Article N" alone on a line
      ccpa           — "1798.NNN." alone on a line
      apache_license — "   N. Title" with 3-space indent
    """
    section_maps: dict[str, list[tuple[int, str]]] = {}

    for doc in documents:
        doc_id = doc.metadata.get("document_id", "")
        text = doc.text
        boundaries: list[tuple[int, str]] = []

        if doc_id == "gdpr":
            for m in re.finditer(r'^Article\s+(\d+)\s*$', text, re.MULTILINE):
                boundaries.append((m.start(), f"Article {m.group(1)}"))

        elif doc_id == "ccpa":
            for m in re.finditer(r'^(1798\.\d+)\.\s*$', text, re.MULTILINE):
                boundaries.append((m.start(), f"Section {m.group(1)}"))

        elif doc_id == "apache_license":
            for m in re.finditer(r'^ {3}(\d+)\.\s+\S', text, re.MULTILINE):
                boundaries.append((m.start(), f"Section {m.group(1)}"))

        section_maps[doc_id] = sorted(boundaries)
        log.info(f"Section map for {doc_id!r}: {len(boundaries)} boundaries found")

    return section_maps


def section_for_offset(char_offset: int, boundaries: list[tuple[int, str]]) -> str:
    """
    Binary-search the boundary list for the section that contains char_offset.
    Returns the section name of the last boundary whose offset <= char_offset.
    """
    lo, hi = 0, len(boundaries) - 1
    result = ""
    while lo <= hi:
        mid = (lo + hi) // 2
        if boundaries[mid][0] <= char_offset:
            result = boundaries[mid][1]
            lo = mid + 1
        else:
            hi = mid - 1
    return result


def extract_paragraph(text: str, document_id: str) -> str:
    """Extract paragraph number from chunk text (used when section comes from the map)."""
    if document_id == "gdpr":
        m = re.search(r'^\s*(\d+)\.\s{2,}', text, re.MULTILINE)
        if m:
            return m.group(1)
    return ""


def enrich_child_metadata(
    leaf_nodes: list,
    all_nodes: list,
    section_maps: dict[str, list[tuple[int, str]]],
) -> list:
    """
    Attach parent_id, section, and paragraph metadata to child nodes.

    Priority:
      1. Section map lookup via node.start_char_idx (covers chunks mid-article)
      2. Regex scan of chunk text (covers chunks that contain a heading)
      3. Regex scan of parent text
    """
    node_map = {node.id_: node for node in all_nodes}

    for node in leaf_nodes:
        parent_id = node.parent_node.node_id if node.parent_node else None
        node.metadata["parent_id"] = parent_id

        doc_id = node.metadata.get("document_id", "")
        boundaries = section_maps.get(doc_id, [])

        section = ""
        paragraph = ""

        # 1. Character-offset lookup — most reliable; works for all mid-article chunks
        char_idx = getattr(node, "start_char_idx", None)
        if char_idx is not None and boundaries:
            section = section_for_offset(char_idx, boundaries)

        # 2. Fallback: regex within the chunk text itself
        if not section:
            m = re.search(r'^Article\s+(\d+)\s*$', node.text, re.MULTILINE) if doc_id == "gdpr" else None
            if m:
                section = f"Article {m.group(1)}"
            elif doc_id == "ccpa":
                m = re.search(r'^(1798\.\d+)\.\s*$', node.text, re.MULTILINE)
                if m:
                    section = f"Section {m.group(1)}"
            elif doc_id == "apache_license":
                m = re.search(r'^ {3}(\d+)\.\s+\S', node.text, re.MULTILINE)
                if m:
                    section = f"Section {m.group(1)}"

        # 3. Fallback: regex within parent text
        if not section and parent_id and parent_id in node_map:
            parent = node_map[parent_id]
            parent_char_idx = getattr(parent, "start_char_idx", None)
            if parent_char_idx is not None and boundaries:
                section = section_for_offset(parent_char_idx, boundaries)

        # Extract paragraph from chunk text
        paragraph = extract_paragraph(node.text, doc_id)

        node.metadata["section"] = section
        node.metadata["paragraph"] = paragraph

    return leaf_nodes


def build_vector_store(config: dict) -> LanceDBVectorStore:
    lancedb_cfg = config["lancedb"]
    return LanceDBVectorStore(
        uri=lancedb_cfg["uri"],
        table_name=lancedb_cfg["table_name"],
    )


def ingest(docs_dir: str, config_path: str = "config.yaml") -> None:
    config = load_config(config_path)

    # Load embedding model
    embed_model = HuggingFaceEmbedding(
        model_name=config["embedding"]["model_name"]
    )
    log.info(f"Loaded embedding model: {config['embedding']['model_name']}")

    # Load and parse documents
    documents = load_documents(docs_dir)

    # Build hierarchical nodes
    node_parser = build_node_parser(config)
    all_nodes = node_parser.get_nodes_from_documents(documents)
    log.info(f"Built {len(all_nodes)} total nodes (parent + child)")

    # Build section boundary map while nodes still have original UUIDs.
    # Must happen before assign_chunk_ids rewrites node.id_, because
    # enrich_child_metadata resolves parent_node.node_id → node_map lookups
    # using those original UUIDs.
    section_maps = build_section_map(documents)

    # Isolate leaf (child) nodes — these are the retrieval units
    leaf_nodes = get_leaf_nodes(all_nodes)
    leaf_nodes = enrich_child_metadata(leaf_nodes, all_nodes, section_maps)

    # Assign stable chunk IDs — must come AFTER enrich_child_metadata so that
    # parent UUID lookups inside that function still resolve correctly.
    all_nodes = assign_chunk_ids(all_nodes)
    log.info(f"Indexing {len(leaf_nodes)} child nodes (retrieval units)")

    # Index child nodes in LanceDB
    vector_store = build_vector_store(config)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Embed and store
    from llama_index.core import VectorStoreIndex
    VectorStoreIndex(
        leaf_nodes,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True,
    )

    # Build FTS index on the text column so that LanceDB hybrid search can use
    # BM25 alongside dense vectors. Without this, LanceDB silently falls back
    # to vector-only mode even when alpha < 1.0 is requested.
    import lancedb
    db = lancedb.connect(config["lancedb"]["uri"])
    table = db.open_table(config["lancedb"]["table_name"])
    table.create_fts_index("text", replace=True)
    log.info("FTS index built on 'text' column — hybrid search enabled")

    log.info("Ingestion complete. Index stored at: %s", config["lancedb"]["uri"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest legal documents into LanceDB")
    parser.add_argument(
        "--docs",
        default="./documents",
        help="Path to directory containing PDF documents",
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file",
    )
    args = parser.parse_args()

    ingest(docs_dir=args.docs, config_path=args.config)
