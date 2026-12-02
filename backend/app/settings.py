from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT_DIR / "config.yaml"


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    pdf_path: Path
    knowledge_base_path: Path
    bm25_index_path: Path
    logs_dir: Path
    qwen_api_key: Optional[str]
    qwen_base_url: str
    qwen_model: str
    reranker_model: str
    bm25_top_k: int
    rerank_top_k: int
    final_top_k: int
    max_attached_refs: int
    # ── query-time multimodal (VLM) ──────────────────────────────────────
    vlm_api_key: Optional[str]
    vlm_base_url: str
    vlm_model: str
    page_image_dir: Path
    page_image_dpi: int
    summary_cache_path: Path
    # ── agent / figure budgets ───────────────────────────────────────────
    max_images: int
    figure_ceiling: int
    routing_mode: str              # "agentic" | "linear"
    agent_max_steps: int
    graph_fanout: int
    graph_depth: int
    graph_reserve: int
    enable_evidence_gating: bool
    # ── figure crop (display) ────────────────────────────────────────────
    crop_enabled: bool
    crop_dpi: Optional[int]
    crop_padding: float
    crop_min_area: float
    crop_prefer: str
    display_max_figures: int
    crop_vlm_max_area: float
    crop_vlm_dedup_guard: bool
    # ── knowledge graph ──────────────────────────────────────────────────
    knowledge_graph_path: Path
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: Optional[str]
    neo4j_database: str
    neo4j_clear: bool
    neo4j_batch_size: int
    chunk_index_path: Path
    chunk_embedding_model: str
    chunk_embedding_index_path: Path
    chunk_embedding_meta_path: Path
    # ── multi-source guideline ───────────────────────────────────────────
    source_key: str = "nccn"          # nccn | csco | eha
    enable_vlm: bool = True
    enable_flowchart: bool = True
    enable_kg: bool = True
    enable_molecular_evidence: bool = True
    # Default data-source mode for molecular evidence triggered from the main QA
    # pipeline: mock (no network) | live (real ClinVar/CIViC/...) | hybrid.
    molecular_provider_mode_default: str = "mock"
    # Max seconds the main answer waits for the concurrent molecular sub-agent.
    molecular_wait_timeout_s: float = 25.0
    source_label: str = "NCCN B 细胞淋巴瘤指南"
    # ── PubMed secondary literature (abstract-only) ──────────────────────
    literature_enabled_default: bool = False
    literature_candidate_k: int = 30
    literature_final_top_k: int = 5
    literature_recent_years: int = 5
    literature_esearch_timeout_s: float = 2.0
    literature_efetch_timeout_s: float = 3.0
    literature_cache_dir: Path = Path("data/cache/pubmed")
    ncbi_email: str = "dlbcl-evidence@example.com"
    ncbi_api_key: Optional[str] = None
    ncbi_tool: str = "dlbcl-evidence"
    # Experiment / policy knobs (production defaults keep current behavior)
    allow_labeled_parametric: bool = False
    relevance_gate_threshold: float = 0.0
    gate_min_keep: int = 0
    penalize_reference_pages: bool = False
    generate_temperature: float = 0.1
    answer_policy: str = "guideline_only"  # guideline_only | hybrid


def _first_pdf(root_dir: Path) -> Path:
    pdfs = sorted(root_dir.glob("*.pdf"))
    if not pdfs:
        return root_dir / "NCCN_B_Cell_Lymphomas.pdf"
    return pdfs[0]


def _load_config_yaml(path: Path = CONFIG_PATH) -> dict[str, Any]:
    if yaml is None or not path.exists():
        return {}
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


def _nested_get(cfg: dict[str, Any], *keys: str, default: Any = None) -> Any:
    current: Any = cfg
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def _resolve_path(value: str | Path, root_dir: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = root_dir / path
    return path


def _cfg_or_env(
    cfg: dict[str, Any],
    env_key: str,
    default: Any,
    *yaml_keys: str,
) -> Any:
    env_val = os.getenv(env_key)
    if env_val is not None and str(env_val).strip() != "":
        return env_val
    yaml_val = _nested_get(cfg, *yaml_keys) if yaml_keys else None
    if yaml_val is not None:
        return yaml_val
    return default


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _bridge_config_to_env(cfg: dict[str, Any]) -> None:
    """Expose config.yaml values to legacy os.getenv callers when env is unset."""
    bridges: list[tuple[str, tuple[str, ...], Any]] = [
        ("NCCN_PDF_PATH", ("paths", "pdf"), None),
        ("KNOWLEDGE_BASE_PATH", ("paths", "knowledge_base"), None),
        ("BM25_INDEX_PATH", ("paths", "bm25_index"), None),
        ("TRACE_LOG_DIR", ("paths", "logs"), None),
        ("PAGE_IMAGE_DIR", ("paths", "page_images"), None),
        ("SUMMARY_CACHE_PATH", ("paths", "summary_cache"), None),
        ("KNOWLEDGE_GRAPH_PATH", ("paths", "knowledge_graph"), None),
        ("QWEN_BASE_URL", ("qwen", "base_url"), None),
        ("QWEN_MODEL", ("qwen", "model"), None),
        ("VLM_BASE_URL", ("vlm", "base_url"), None),
        ("VLM_MODEL", ("vlm", "model"), None),
        ("RERANKER_MODEL", ("reranker", "model"), None),
        ("BM25_TOP_K", ("retrieval", "bm25_top_k"), None),
        ("RERANK_TOP_K", ("retrieval", "rerank_top_k"), None),
        ("FINAL_TOP_K", ("retrieval", "final_top_k"), None),
        ("TARGET_DISEASE_SCOPE", ("disease_scope",), None),
        ("MAX_ATTACHED_REFS", ("retrieval", "max_attached_refs"), None),
        ("MAX_IMAGES", ("max_images",), None),
        ("FIGURE_CEILING", ("figure_ceiling",), None),
        ("ROUTING_MODE", ("routing_mode",), None),
        ("AGENT_MAX_STEPS", ("agent_max_steps",), None),
        ("GRAPH_FANOUT", ("graph", "fanout"), None),
        ("GRAPH_DEPTH", ("graph", "depth"), None),
        ("GRAPH_RESERVE", ("graph", "reserve"), None),
        ("PAGE_IMAGE_DPI", ("page_image_dpi",), None),
        ("ENABLE_EVIDENCE_GATING", ("enable_evidence_gating",), None),
        ("CROP_ENABLED", ("crop", "enabled"), None),
        ("CROP_DPI", ("crop", "dpi"), None),
        ("CROP_PADDING", ("crop", "padding"), None),
        ("CROP_MIN_AREA", ("crop", "min_area"), None),
        ("CROP_PREFER", ("crop", "prefer"), None),
        ("DISPLAY_MAX_FIGURES", ("display_max_figures",), None),
        ("CROP_VLM_MAX_AREA", ("crop", "vlm_max_area"), None),
        ("CROP_VLM_DEDUP_GUARD", ("crop", "vlm_dedup_guard"), None),
    ]
    for env_key, yaml_keys, _default in bridges:
        if os.getenv(env_key) is not None:
            continue
        val = _nested_get(cfg, *yaml_keys)
        if val is None:
            continue
        os.environ.setdefault(env_key, str(val))


def load_settings() -> Settings:
    if load_dotenv:
        load_dotenv(ROOT_DIR / ".env", encoding="utf-8-sig")

    cfg = _load_config_yaml()
    _bridge_config_to_env(cfg)

    pdf_path_env = os.getenv("NCCN_PDF_PATH")
    if pdf_path_env:
        pdf_path = _resolve_path(pdf_path_env, ROOT_DIR)
    else:
        pdf_path = _first_pdf(ROOT_DIR)

    crop_dpi_raw = _cfg_or_env(cfg, "CROP_DPI", None, "crop", "dpi")
    crop_dpi: Optional[int]
    if crop_dpi_raw is None or str(crop_dpi_raw).strip().lower() in ("", "null", "none"):
        crop_dpi = None
    else:
        crop_dpi = int(crop_dpi_raw)

    page_image_dpi = int(_cfg_or_env(cfg, "PAGE_IMAGE_DPI", "150", "page_image_dpi"))

    return Settings(
        root_dir=ROOT_DIR,
        pdf_path=pdf_path,
        knowledge_base_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "KNOWLEDGE_BASE_PATH",
                ROOT_DIR / "data" / "processed" / "dlbcl_knowledge_base.json",
                "paths",
                "knowledge_base",
            ),
            ROOT_DIR,
        ),
        bm25_index_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "BM25_INDEX_PATH",
                ROOT_DIR / "data" / "indexes" / "bm25_index.pkl",
                "paths",
                "bm25_index",
            ),
            ROOT_DIR,
        ),
        logs_dir=_resolve_path(
            _cfg_or_env(cfg, "TRACE_LOG_DIR", ROOT_DIR / "logs" / "runs", "paths", "logs"),
            ROOT_DIR,
        ),
        qwen_api_key=(
            os.getenv("QWEN_API_KEY")
            or os.getenv("QWEN_APIKEY")
            or os.getenv("DASHSCOPE_API_KEY")
            or os.getenv("DASHSCOPE_APIKEY")
            or os.getenv("ALIYUN_API_KEY")
            or os.getenv("DEEPSEEK_API_KEY")
            or os.getenv("DEEPSEEK_APIKEY")
        ),
        qwen_base_url=str(
            _cfg_or_env(
                cfg,
                "QWEN_BASE_URL",
                os.getenv("DEEPSEEK_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
                "qwen",
                "base_url",
            )
        ),
        qwen_model=str(
            _cfg_or_env(
                cfg,
                "QWEN_MODEL",
                os.getenv("DEEPSEEK_MODEL", "qwen-plus"),
                "qwen",
                "model",
            )
        ),
        reranker_model=str(_cfg_or_env(cfg, "RERANKER_MODEL", "lexical", "reranker", "model")),
        bm25_top_k=int(_cfg_or_env(cfg, "BM25_TOP_K", "40", "retrieval", "bm25_top_k")),
        rerank_top_k=int(_cfg_or_env(cfg, "RERANK_TOP_K", "16", "retrieval", "rerank_top_k")),
        final_top_k=int(_cfg_or_env(cfg, "FINAL_TOP_K", "6", "retrieval", "final_top_k")),
        max_attached_refs=int(
            _cfg_or_env(cfg, "MAX_ATTACHED_REFS", "6", "retrieval", "max_attached_refs")
        ),
        vlm_api_key=os.getenv("VLM_API_KEY") or os.getenv("DASHSCOPE_API_KEY"),
        vlm_base_url=str(
            _cfg_or_env(
                cfg,
                "VLM_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "vlm",
                "base_url",
            )
        ),
        vlm_model=str(_cfg_or_env(cfg, "VLM_MODEL", "qwen-vl-max", "vlm", "model")),
        page_image_dir=_resolve_path(
            _cfg_or_env(
                cfg,
                "PAGE_IMAGE_DIR",
                ROOT_DIR / "data" / "cache" / "page_images",
                "paths",
                "page_images",
            ),
            ROOT_DIR,
        ),
        page_image_dpi=page_image_dpi,
        summary_cache_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "SUMMARY_CACHE_PATH",
                ROOT_DIR / "data" / "cache" / "page_summaries.json",
                "paths",
                "summary_cache",
            ),
            ROOT_DIR,
        ),
        max_images=int(
            _cfg_or_env(
                cfg,
                "MAX_IMAGES",
                _cfg_or_env(cfg, "FIGURE_CEILING", "4", "figure_ceiling"),
                "max_images",
            )
        ),
        figure_ceiling=int(
            _cfg_or_env(
                cfg,
                "FIGURE_CEILING",
                _cfg_or_env(cfg, "MAX_IMAGES", "4", "max_images"),
                "figure_ceiling",
            )
        ),
        routing_mode=str(
            _cfg_or_env(cfg, "ROUTING_MODE", "agentic", "routing_mode")
        ).strip().lower(),
        agent_max_steps=int(_cfg_or_env(cfg, "AGENT_MAX_STEPS", "4", "agent_max_steps")),
        graph_fanout=int(_cfg_or_env(cfg, "GRAPH_FANOUT", "3", "graph", "fanout")),
        graph_depth=int(_cfg_or_env(cfg, "GRAPH_DEPTH", "1", "graph", "depth")),
        graph_reserve=int(_cfg_or_env(cfg, "GRAPH_RESERVE", "2", "graph", "reserve")),
        enable_evidence_gating=_as_bool(
            _cfg_or_env(cfg, "ENABLE_EVIDENCE_GATING", "true", "enable_evidence_gating"),
            default=True,
        ),
        enable_molecular_evidence=_as_bool(
            _cfg_or_env(cfg, "ENABLE_MOLECULAR_EVIDENCE", "true", "enable_molecular_evidence"),
            default=True,
        ),
        molecular_provider_mode_default=str(
            _cfg_or_env(
                cfg,
                "MOLECULAR_PROVIDER_MODE_DEFAULT",
                "mock",
                "molecular_provider_mode_default",
            )
        ).strip().lower(),
        molecular_wait_timeout_s=float(
            _cfg_or_env(cfg, "MOLECULAR_WAIT_TIMEOUT_S", "25", "molecular_wait_timeout_s")
        ),
        crop_enabled=_as_bool(_cfg_or_env(cfg, "CROP_ENABLED", "true", "crop", "enabled"), default=True),
        crop_dpi=crop_dpi,
        crop_padding=float(_cfg_or_env(cfg, "CROP_PADDING", "0.02", "crop", "padding")),
        crop_min_area=float(_cfg_or_env(cfg, "CROP_MIN_AREA", "0.05", "crop", "min_area")),
        crop_prefer=str(_cfg_or_env(cfg, "CROP_PREFER", "auto", "crop", "prefer")).strip().lower(),
        display_max_figures=int(_cfg_or_env(cfg, "DISPLAY_MAX_FIGURES", "4", "display_max_figures")),
        crop_vlm_max_area=float(_cfg_or_env(cfg, "CROP_VLM_MAX_AREA", "0.8", "crop", "vlm_max_area")),
        crop_vlm_dedup_guard=_as_bool(
            _cfg_or_env(cfg, "CROP_VLM_DEDUP_GUARD", "true", "crop", "vlm_dedup_guard"),
            default=True,
        ),
        knowledge_graph_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "KNOWLEDGE_GRAPH_PATH",
                ROOT_DIR / "data" / "processed" / "knowledge_graph.json",
                "paths",
                "knowledge_graph",
            ),
            ROOT_DIR,
        ),
        neo4j_uri=str(os.getenv("NEO4J_URI", "bolt://localhost:7687")),
        neo4j_user=str(os.getenv("NEO4J_USER", "neo4j")),
        neo4j_password=os.getenv("NEO4J_PASSWORD"),
        neo4j_database=str(os.getenv("NEO4J_DATABASE", "neo4j")),
        neo4j_clear=_as_bool(os.getenv("NEO4J_CLEAR", "0"), default=False),
        neo4j_batch_size=int(os.getenv("NEO4J_BATCH_SIZE", "500")),
        chunk_index_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "CHUNK_INDEX_PATH",
                ROOT_DIR / "data" / "indexes" / "knowledge_chunks.json",
                "paths",
                "chunk_index",
            ),
            ROOT_DIR,
        ),
        chunk_embedding_model=str(_cfg_or_env(cfg, "CHUNK_EMBEDDING_MODEL", "bge-m3", "embedding", "model")),
        chunk_embedding_index_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "CHUNK_EMBEDDING_INDEX_PATH",
                ROOT_DIR / "data" / "indexes" / "knowledge_chunks.faiss",
                "paths",
                "chunk_embedding_index",
            ),
            ROOT_DIR,
        ),
        chunk_embedding_meta_path=_resolve_path(
            _cfg_or_env(
                cfg,
                "CHUNK_EMBEDDING_META_PATH",
                ROOT_DIR / "data" / "indexes" / "knowledge_chunks_meta.json",
                "paths",
                "chunk_embedding_meta",
            ),
            ROOT_DIR,
        ),
        source_key="nccn",
        enable_vlm=True,
        enable_flowchart=True,
        enable_kg=True,
        source_label="NCCN B 细胞淋巴瘤指南",
        literature_enabled_default=_as_bool(
            _cfg_or_env(cfg, "LITERATURE_ENABLED_DEFAULT", "false", "literature", "enabled_default"),
            default=False,
        ),
        literature_candidate_k=int(
            _cfg_or_env(cfg, "LITERATURE_CANDIDATE_K", "30", "literature", "candidate_k")
        ),
        literature_final_top_k=int(
            _cfg_or_env(cfg, "LITERATURE_FINAL_TOP_K", "5", "literature", "final_top_k")
        ),
        literature_recent_years=int(
            _cfg_or_env(cfg, "LITERATURE_RECENT_YEARS", "5", "literature", "recent_years")
        ),
        literature_esearch_timeout_s=float(
            _cfg_or_env(cfg, "LITERATURE_ESEARCH_TIMEOUT_S", "2", "literature", "esearch_timeout_s")
        ),
        literature_efetch_timeout_s=float(
            _cfg_or_env(cfg, "LITERATURE_EFETCH_TIMEOUT_S", "3", "literature", "efetch_timeout_s")
        ),
        literature_cache_dir=_resolve_path(
            _cfg_or_env(
                cfg,
                "LITERATURE_CACHE_DIR",
                ROOT_DIR / "data" / "cache" / "pubmed",
                "literature",
                "cache_dir",
            ),
            ROOT_DIR,
        ),
        ncbi_email=str(
            _cfg_or_env(cfg, "NCBI_EMAIL", "dlbcl-evidence@example.com", "literature", "ncbi_email")
        ),
        ncbi_api_key=os.getenv("NCBI_API_KEY") or None,
        ncbi_tool=str(_cfg_or_env(cfg, "NCBI_TOOL", "dlbcl-evidence", "literature", "ncbi_tool")),
        allow_labeled_parametric=_as_bool(
            _cfg_or_env(cfg, "ALLOW_LABELED_PARAMETRIC", "false", "allow_labeled_parametric"),
            default=False,
        ),
        relevance_gate_threshold=float(
            _cfg_or_env(cfg, "RELEVANCE_GATE_THRESHOLD", "0", "relevance_gate_threshold")
        ),
        gate_min_keep=int(_cfg_or_env(cfg, "GATE_MIN_KEEP", "0", "gate_min_keep")),
        penalize_reference_pages=_as_bool(
            _cfg_or_env(cfg, "PENALIZE_REFERENCE_PAGES", "false", "penalize_reference_pages"),
            default=False,
        ),
        generate_temperature=float(
            _cfg_or_env(cfg, "GENERATE_TEMPERATURE", "0.1", "generate_temperature")
        ),
        answer_policy=str(
            _cfg_or_env(cfg, "ANSWER_POLICY", "guideline_only", "answer_policy")
        ).strip().lower()
        or "guideline_only",
    )


_SOURCE_DEFAULTS: dict[str, dict[str, Any]] = {
    "nccn": {
        "label": "NCCN B 细胞淋巴瘤指南",
        "pdf_glob": "*NCCN*",
        "knowledge_base": "data/processed/dlbcl_knowledge_base.json",
        "bm25_index": "data/indexes/bm25_index.pkl",
        "knowledge_graph": "data/processed/knowledge_graph.json",
        "page_images": "data/cache/page_images",
        "summary_cache": "data/cache/page_summaries.json",
        "enable_vlm": True,
        "enable_flowchart": True,
        "enable_kg": True,
        "enable_molecular_evidence": True,
    },
    "csco": {
        "label": "CSCO 淋巴瘤诊疗指南 2025",
        "pdf_glob": "*CSCO*",
        "knowledge_base": "data/processed/csco_knowledge_base.json",
        "bm25_index": "data/indexes/csco_bm25_index.pkl",
        "knowledge_graph": "data/processed/csco_knowledge_graph.json",
        "page_images": "data/cache/csco_page_images",
        "summary_cache": "data/cache/csco_page_summaries.json",
        "enable_vlm": False,
        "enable_flowchart": False,
        "enable_kg": False,
        "enable_molecular_evidence": True,
    },
    "eha": {
        "label": "EHA 大B细胞淋巴瘤临床实践指南 2025",
        "pdf_glob": "*EHA*",
        "knowledge_base": "data/processed/eha_knowledge_base.json",
        "bm25_index": "data/indexes/eha_bm25_index.pkl",
        "knowledge_graph": "data/processed/eha_knowledge_graph.json",
        "page_images": "data/cache/eha_page_images",
        "summary_cache": "data/cache/eha_page_summaries.json",
        "enable_vlm": False,
        "enable_flowchart": False,
        "enable_kg": False,
        "enable_molecular_evidence": True,
    },
}


def list_source_keys() -> list[str]:
    return list(_SOURCE_DEFAULTS.keys())


def source_paths(source_key: str, settings: Optional[Settings] = None) -> dict[str, Path]:
    """Resolve PDF / KB / BM25 paths for a guideline source."""
    key = (source_key or "nccn").strip().lower()
    if key not in _SOURCE_DEFAULTS:
        raise ValueError(f"Unknown data source: {source_key!r}. Known: {', '.join(_SOURCE_DEFAULTS)}")
    root = settings.root_dir if settings is not None else ROOT_DIR
    cfg = _load_config_yaml()
    src_cfg = _nested_get(cfg, "sources", key, default={}) or {}
    defaults = _SOURCE_DEFAULTS[key]

    def _path(cfg_key: str, default_rel: str) -> Path:
        raw = src_cfg.get(cfg_key) if isinstance(src_cfg, dict) else None
        if not raw and key == "nccn" and settings is not None:
            # Prefer already-resolved NCCN paths from top-level config for backward compat
            mapping = {
                "knowledge_base": settings.knowledge_base_path,
                "bm25_index": settings.bm25_index_path,
                "knowledge_graph": settings.knowledge_graph_path,
                "page_images": settings.page_image_dir,
                "summary_cache": settings.summary_cache_path,
            }
            if cfg_key in mapping:
                return mapping[cfg_key]
        return _resolve_path(raw or default_rel, root)

    pdf_raw = src_cfg.get("pdf") if isinstance(src_cfg, dict) else None
    if pdf_raw:
        pdf_path = _resolve_path(pdf_raw, root)
    elif key == "nccn" and settings is not None:
        pdf_path = settings.pdf_path
    else:
        matches = sorted(root.glob(str(defaults["pdf_glob"])))
        pdf_path = matches[0] if matches else root / f"{key}.pdf"

    return {
        "pdf": pdf_path,
        "knowledge_base": _path("knowledge_base", defaults["knowledge_base"]),
        "bm25_index": _path("bm25_index", defaults["bm25_index"]),
        "knowledge_graph": _path("knowledge_graph", defaults["knowledge_graph"]),
        "page_images": _path("page_images", defaults["page_images"]),
        "summary_cache": _path("summary_cache", defaults["summary_cache"]),
    }


def settings_for_source(source_key: str, base: Optional[Settings] = None) -> Settings:
    """Return a Settings copy bound to one guideline source (paths + capabilities)."""
    from dataclasses import replace

    key = (source_key or "nccn").strip().lower()
    if key not in _SOURCE_DEFAULTS:
        raise ValueError(f"Unknown data source: {source_key!r}")
    base_settings = base or load_settings()
    paths = source_paths(key, base_settings)
    defaults = _SOURCE_DEFAULTS[key]
    cfg = _load_config_yaml()
    src_cfg = _nested_get(cfg, "sources", key, default={}) or {}

    def _cap(name: str) -> bool:
        if isinstance(src_cfg, dict) and name in src_cfg:
            return _as_bool(src_cfg[name], default=bool(defaults[name]))
        return bool(defaults[name])

    label = (
        str(src_cfg.get("label"))
        if isinstance(src_cfg, dict) and src_cfg.get("label")
        else str(defaults["label"])
    )
    return replace(
        base_settings,
        pdf_path=paths["pdf"],
        knowledge_base_path=paths["knowledge_base"],
        bm25_index_path=paths["bm25_index"],
        knowledge_graph_path=paths["knowledge_graph"],
        page_image_dir=paths["page_images"],
        summary_cache_path=paths["summary_cache"],
        source_key=key,
        enable_vlm=_cap("enable_vlm"),
        enable_flowchart=_cap("enable_flowchart"),
        enable_kg=_cap("enable_kg"),
        enable_molecular_evidence=_cap("enable_molecular_evidence"),
        source_label=label,
    )
