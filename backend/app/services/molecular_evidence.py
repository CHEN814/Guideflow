from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Optional, Protocol

import httpx


MappingStatus = Literal["unique", "protein_level_only", "ambiguous", "insufficient", "conflicting"]
EvidenceDecision = Literal["allow", "downgrade", "ask_for_confirmation", "refuse"]
ProviderMode = Literal["mock", "live", "hybrid"]

GENE_ALIASES = {
    "P53": "TP53",
    "C-MYC": "MYC",
    "CMYC": "MYC",
    "BCL-2": "BCL2",
    "BCL-6": "BCL6",
}

DLBCL_DIRECT_TERMS = {
    "dlbcl",
    "diffuse large b-cell lymphoma",
    "diffuse large b cell lymphoma",
    "弥漫大b细胞淋巴瘤",
}

LBCL_NEAR_TERMS = {
    "lbcl",
    "large b-cell lymphoma",
    "large b cell lymphoma",
    "大b细胞淋巴瘤",
}

LYMPHOMA_TERMS = {
    "lymphoma",
    "non-hodgkin lymphoma",
    "b-cell lymphoma",
    "b cell lymphoma",
    "淋巴瘤",
    "非霍奇金淋巴瘤",
}

AMINO_ACID_3_TO_1 = {
    "Ala": "A",
    "Arg": "R",
    "Asn": "N",
    "Asp": "D",
    "Cys": "C",
    "Gln": "Q",
    "Glu": "E",
    "Gly": "G",
    "His": "H",
    "Ile": "I",
    "Leu": "L",
    "Lys": "K",
    "Met": "M",
    "Phe": "F",
    "Pro": "P",
    "Ser": "S",
    "Thr": "T",
    "Trp": "W",
    "Tyr": "Y",
    "Val": "V",
    "Ter": "*",
}

AMINO_ACID_1_TO_3 = {value: key for key, value in AMINO_ACID_3_TO_1.items()}
AMINO_ACID_1_TO_3["*"] = "Ter"


def protein_hgvs_to_3letter(protein_hgvs: Optional[str]) -> Optional[str]:
    """Convert 1-letter protein HGVS (p.L265P) to the 3-letter form (p.Leu265P).

    MyVariant.info snpeff annotations use 3-letter codes, so the fielded
    ``/query`` lookup requires this form. Returns None when unparseable.
    """
    if not protein_hgvs:
        return None
    token = re.sub(r"^p\.", "", protein_hgvs.strip(), flags=re.IGNORECASE)
    match = re.match(r"^([A-Z*])(\d+)([A-Z*]|Ter)$", token, flags=re.IGNORECASE)
    if not match:
        return None
    ref, pos, alt = match.groups()
    ref3 = AMINO_ACID_1_TO_3.get(ref.upper())
    alt3 = AMINO_ACID_1_TO_3.get(alt.upper(), alt if alt.lower() == "ter" else None)
    if not ref3 or not alt3:
        return None
    return f"p.{ref3}{pos}{alt3}"


def myvariant_fielded_query(variant: "NormalizedVariant") -> Optional[str]:
    """Build a fielded MyVariant.info /query string for one variant.

    The ``/variant/hgvs/{GENE:p.V}`` endpoint does not accept gene-anchored
    protein HGVS (it 404s), so both the provider and the resolver go through
    ``/query`` with gene + snpeff consequence fields instead.
    """
    gene = (variant.gene or "").strip()
    if not gene:
        return None
    protein3 = protein_hgvs_to_3letter(variant.protein_hgvs)
    if protein3:
        return f"dbnsfp.genename:{gene} AND snpeff.ann.hgvs_p:{protein3}"
    if variant.cdna_hgvs:
        return f"dbnsfp.genename:{gene} AND snpeff.ann.hgvs_c:{variant.cdna_hgvs}"
    return None

MOCK_KNOWLEDGE: dict[str, list[dict[str, Any]]] = {
    "MYD88|P.L265P": [
        {
            "provider": "CIViC",
            "provider_record_id": "MOCK-CIVIC-MYD88-L265P-001",
            "source_title": "CIViC mock evidence: MYD88 L265P in DLBCL",
            "source_url": "https://civicdb.org/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "predictive / biological",
            "evidence_level": "L3",
            "disease": "Diffuse Large B-Cell Lymphoma",
            "drug": "BTK inhibitor research context",
            "direction": "supports",
            "record_status": "mock_accepted",
            "claim": "MYD88 p.L265P 在 DLBCL 语境下可支持 BCR/TLR/NF-κB 通路异常和分子分型相关解释，但不能单独决定诊断或治疗。",
            "population": "DLBCL 或 LBCL 相关研究人群；MVP mock 数据未核验完整入组条件。",
            "intervention_and_outcome": "涉及 BTK 抑制剂研究背景时需核验治疗线次、联合用药和结局指标。",
            "applicability": "适用于 DLBCL 分子证据解释，不构成患者级用药建议。",
            "limitations": "当前为 MVP mock 证据，需后续接入 CIViC 实时记录和原文核验。",
        },
        {
            "provider": "ClinVar",
            "provider_record_id": "MOCK-CLINVAR-MYD88-L265P-001",
            "source_title": "ClinVar mock variation: MYD88 L265P",
            "source_url": "https://www.ncbi.nlm.nih.gov/clinvar/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "somatic oncogenicity",
            "evidence_level": "database_curated",
            "disease": "Neoplasm / lymphoma context",
            "direction": "supports",
            "record_status": "mock",
            "review_status": "mock review status",
            "star_rating": "mock",
            "submission_conflict": False,
            "last_evaluated": "2026-08-12",
            "claim": "ClinVar 层面可作为体细胞致癌性或变异解释线索，但不能自动等同于 DLBCL 中存在可靶向治疗证据。",
            "population": "数据库记录未提供完整患者级上下文。",
            "intervention_and_outcome": "不适用；ClinVar 记录本身不是治疗试验。",
            "applicability": "用于数据库层面的变异解释，需要结合 DLBCL 直接证据。",
            "limitations": "不能把 ClinVar 致癌性分类直接转化为治疗推荐。",
        },
        {
            "provider": "MyVariant",
            "provider_record_id": "MOCK-MYVARIANT-MYD88-L265P-001",
            "source_title": "MyVariant.info mock annotation: MYD88 L265P",
            "source_url": "https://myvariant.info/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "population frequency / functional prediction",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "mock_accepted",
            "rsid": "rs387907274",
            "allele_freq": 1.2e-05,
            "functional_predictions": "REVEL 0.95（可能致病）、CADD 26.8（高危害）",
            "claim": "MyVariant 聚合注释显示该变异为罕见变异（群体等位基因频率约 0.001%），多个功能预测工具（REVEL/CADD）提示可能显著影响蛋白功能；该注释用于变异解读的辅助参考，不单独构成治疗或诊断结论。",
            "population": "gnomAD/ExAC 等群体数据库汇总，非 DLBCL 患者队列。",
            "intervention_and_outcome": "不适用；群体频率与功能预测不构成治疗证据。",
            "applicability": "用于变异注释与优先级参考，需结合 ClinVar/CIViC 的疾病特异性证据。",
            "limitations": "MVP mock 注释，需接入实时 MyVariant.info 数据并核对版本。",
        },
    ],
    "CD79B|P.Y196H": [
        {
            "provider": "CIViC",
            "provider_record_id": "MOCK-CIVIC-CD79B-Y196H-001",
            "source_title": "CIViC mock evidence: CD79B Y196H in DLBCL",
            "source_url": "https://civicdb.org/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "predictive / biological",
            "evidence_level": "L3",
            "disease": "Diffuse Large B-Cell Lymphoma",
            "drug": "BTK inhibitor research context",
            "direction": "supports",
            "record_status": "mock_accepted",
            "claim": "CD79B p.Y196H 可作为 BCR 信号通路异常相关证据，和 MYD88 共突变时具有分子分型和治疗研究背景意义。",
            "population": "DLBCL 或 LBCL 相关研究人群；MVP mock 数据未核验完整入组条件。",
            "intervention_and_outcome": "涉及 BTK 抑制剂研究时需核验治疗线次、联合用药和疗效终点。",
            "applicability": "适用于 DLBCL 分子证据解释，不构成患者级用药建议。",
            "limitations": "当前为 MVP mock 证据，需后续接入 CIViC 实时记录和原文核验。",
        },
        {
            "provider": "MyVariant",
            "provider_record_id": "MOCK-MYVARIANT-CD79B-Y196H-001",
            "source_title": "MyVariant.info mock annotation: CD79B Y196H",
            "source_url": "https://myvariant.info/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "population frequency / functional prediction",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "mock_accepted",
            "rsid": "rs771727818",
            "allele_freq": 5.0e-05,
            "functional_predictions": "REVEL 0.88（可能致病）、CADD 24.1（高危害）",
            "claim": "MyVariant 聚合注释显示该变异为罕见变异（群体等位基因频率约 0.005%），功能预测提示可能影响蛋白功能；该注释仅用于变异解读的辅助参考，不单独构成治疗或诊断结论。",
            "population": "gnomAD/ExAC 等群体数据库汇总，非 DLBCL 患者队列。",
            "intervention_and_outcome": "不适用；群体频率与功能预测不构成治疗证据。",
            "applicability": "用于变异注释与优先级参考，需结合 ClinVar/CIViC 的疾病特异性证据。",
            "limitations": "MVP mock 注释，需接入实时 MyVariant.info 数据并核对版本。",
        }
    ],
    "TP53|P.R248Q": [
        {
            "provider": "ClinVar",
            "provider_record_id": "MOCK-CLINVAR-TP53-R248Q-001",
            "source_title": "ClinVar mock variation: TP53 R248Q",
            "source_url": "https://www.ncbi.nlm.nih.gov/clinvar/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "germline pathogenicity / somatic oncogenicity",
            "evidence_level": "database_curated",
            "disease": "Multiple neoplasms; not DLBCL-specific in this mock record",
            "direction": "supports",
            "record_status": "mock",
            "review_status": "mock review status",
            "star_rating": "mock",
            "submission_conflict": False,
            "last_evaluated": "2026-08-12",
            "claim": "TP53 p.R248Q 可作为致病性或致癌性数据库线索，但不能仅凭该突变预测 DLBCL 患者个体预后。",
            "population": "数据库记录未限定为 DLBCL 直接人群。",
            "intervention_and_outcome": "不适用；该记录不是 DLBCL 治疗试验。",
            "applicability": "仅可作为变异解释线索；若用于 DLBCL 预后判断需查找 DLBCL 直接群体研究。",
            "limitations": "不能把跨肿瘤数据库记录直接外推为 DLBCL 患者级预后结论。",
        },
        {
            "provider": "MyVariant",
            "provider_record_id": "MOCK-MYVARIANT-TP53-R248Q-001",
            "source_title": "MyVariant.info mock annotation: TP53 R248Q",
            "source_url": "https://myvariant.info/",
            "source_version": "mock-mvp",
            "publication_or_release_date": "2026-08-12",
            "access_status": "metadata_only",
            "evidence_type": "population frequency / functional prediction",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "mock_accepted",
            "rsid": "rs11540652",
            "allele_freq": 1.0e-06,
            "functional_predictions": "REVEL 0.99（可能致病）、CADD 31.5（高危害）",
            "claim": "MyVariant 聚合注释显示该变异为极罕见变异（群体等位基因频率约 0.0001%），功能预测提示显著影响蛋白功能；该注释仅用于变异解读的辅助参考，不单独构成治疗或诊断结论。",
            "population": "gnomAD/ExAC 等群体数据库汇总，非 DLBCL 患者队列。",
            "intervention_and_outcome": "不适用；群体频率与功能预测不构成治疗证据。",
            "applicability": "用于变异注释与优先级参考，需结合 ClinVar/CIViC 的疾病特异性证据。",
            "limitations": "MVP mock 注释，需接入实时 MyVariant.info 数据并核对版本。",
        }
    ],
}


@dataclass
class NormalizedVariant:
    variant_id: str
    raw_input: str
    gene: str
    protein_hgvs: Optional[str] = None
    cdna_hgvs: Optional[str] = None
    genomic_hgvs: Optional[str] = None
    genome_build: Optional[str] = None
    transcript: Optional[str] = None
    variant_type: Optional[str] = None
    disease: str = "DLBCL"
    sample_type: Optional[str] = None
    mapping_status: MappingStatus = "insufficient"
    requires_confirmation: bool = False
    warnings: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    unresolved_position: Optional[str] = None
    molecular_annotation: dict[str, Any] = field(default_factory=dict)
    enrichment: dict[str, Any] = field(default_factory=dict)
    oncogenicity: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RawEvidenceRecord:
    provider: str
    provider_record_id: str
    raw_response: dict[str, Any]
    retrieved_at: str
    provider_version: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceConflict:
    has_conflict: bool = False
    conflict_type: Optional[str] = None
    description: Optional[str] = None
    resolution: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceCard:
    evidence_id: str
    claim: str
    source_type: str
    source_title: str
    source_id: str
    source_url: str
    publication_or_release_date: Optional[str]
    source_version: Optional[str]
    access_status: str
    evidence_level: str
    disease_match: str
    population: str
    intervention_and_outcome: str
    applicability: str
    limitations: str
    conflict: EvidenceConflict
    retrieved_at: str
    provider: str
    variant_id: str
    evidence_type: Optional[str] = None
    direction: Optional[str] = None
    disease: Optional[str] = None
    drug: Optional[str] = None
    record_status: Optional[str] = None
    review_status: Optional[str] = None
    star_rating: Optional[str] = None
    matched_variant: Optional[str] = None
    original_claim: Optional[str] = None
    safety_flags: list[str] = field(default_factory=list)
    # Framework-aligned labels (orthogonal to internal L1–L5).
    # AMP/ASCO/CAP 2017 Tier I–IV: somatic clinical significance.
    amp_tier: Optional[str] = None
    # ESMO ESCAT I–V: actionability scale for precision oncology.
    escat_level: Optional[str] = None
    # ACMG/AMP 2015: germline pathogenicity only (P/LP/VUS/LB/B).
    acmg_class: Optional[str] = None
    framework_note: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["conflict"] = self.conflict.to_dict()
        return data


@dataclass
class SafetyGateResult:
    evidence_id: Optional[str]
    decision: EvidenceDecision
    allowed_claim_strength: str
    required_warnings: list[str] = field(default_factory=list)
    blocked_outputs: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    variant_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MolecularEvidenceResult:
    """Query result. Internal fields keep the flat pieces that the composer,
    audit log and card builder operate on; to_dict() emits a structured,
    variant-centered payload consumed by the API and frontend."""

    meta: dict[str, Any]
    query: dict[str, Any]
    variants: list[NormalizedVariant]
    raw_records: list[RawEvidenceRecord]
    evidence_cards: list[EvidenceCard]
    safety_gate_results: list[SafetyGateResult]
    answer_markdown: str
    doctor_summary: dict[str, Any]
    missing: dict[str, list[str]]
    missing_by_variant: dict[str, dict[str, list[str]]]
    global_warnings: list[str]
    audit: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        variant_gates: dict[str, dict[str, Any]] = {}
        card_gates: dict[str, dict[str, Any]] = {}
        for gate in self.safety_gate_results:
            if gate.variant_id and not gate.evidence_id:
                variant_gates[gate.variant_id] = gate.to_dict()
            if gate.evidence_id:
                card_gates[gate.evidence_id] = gate.to_dict()
        evidence: list[dict[str, Any]] = []
        for card in self.evidence_cards:
            item = card.to_dict()
            item["gate"] = card_gates.get(card.evidence_id)
            evidence.append(item)
        variants: list[dict[str, Any]] = []
        for variant in self.variants:
            item = variant.to_dict()
            item["evidence_summary"] = self._evidence_summary_for(variant.variant_id)
            item["gate"] = variant_gates.get(variant.variant_id)
            item["missing"] = self.missing_by_variant.get(
                variant.variant_id, {"blocking": [], "advisory": []}
            )
            variants.append(item)
        return {
            "meta": dict(self.meta),
            "query": dict(self.query),
            "variants": variants,
            "evidence": evidence,
            "safety": {
                "variant_gates": [
                    g.to_dict() for g in self.safety_gate_results if g.variant_id and not g.evidence_id
                ],
                "card_gates": [g.to_dict() for g in self.safety_gate_results if g.evidence_id],
            },
            "answer": {"markdown": self.answer_markdown},
            "summary": dict(self.doctor_summary),
            "missing": {
                "blocking": list(self.missing.get("blocking") or []),
                "advisory": list(self.missing.get("advisory") or []),
            },
            "global_warnings": list(self.global_warnings),
            "audit": {
                "raw_records": [item.to_dict() for item in self.raw_records],
                "agent_trace": list(self.audit.get("agent_trace") or []),
                "provider_status": dict(self.audit.get("provider_status") or {}),
                "resolver_status": dict(self.audit.get("resolver_status") or {}),
            },
        }

    def _evidence_summary_for(self, variant_id: str) -> dict[str, Any]:
        cards = [card for card in self.evidence_cards if card.variant_id == variant_id]
        match_counts = {"direct": 0, "near": 0, "proxy": 0, "unknown": 0}
        providers: dict[str, int] = {}
        levels: dict[str, int] = {}
        for card in cards:
            disease_match = card.disease_match or ""
            if disease_match == "DLBCL直接证据":
                match_counts["direct"] += 1
            elif disease_match == "LBCL近似证据":
                match_counts["near"] += 1
            elif "外推" in disease_match:
                match_counts["proxy"] += 1
            else:
                match_counts["unknown"] += 1
            providers[card.provider] = providers.get(card.provider, 0) + 1
            levels[card.evidence_level] = levels.get(card.evidence_level, 0) + 1
        return {
            "total": len(cards),
            **match_counts,
            "providers": providers,
            "levels": levels,
        }


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_gene(raw_gene: str) -> str:
    gene = re.sub(r"[^A-Za-z0-9-]", "", raw_gene or "").upper()
    return GENE_ALIASES.get(gene, gene)


def normalize_protein_hgvs(raw: str) -> Optional[str]:
    if not raw:
        return None
    token = raw.strip().replace(" ", "")
    token = re.sub(r"^p\.", "", token, flags=re.IGNORECASE)
    three_letter = re.match(r"^([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2}|Ter)$", token)
    if three_letter:
        ref, pos, alt = three_letter.groups()
        ref_one = AMINO_ACID_3_TO_1.get(ref)
        alt_one = AMINO_ACID_3_TO_1.get(alt)
        if ref_one and alt_one:
            return f"p.{ref_one}{pos}{alt_one}"
    short = re.match(r"^([A-Z*])(\d+)([A-Z*])$", token, flags=re.IGNORECASE)
    if short:
        ref, pos, alt = short.groups()
        return f"p.{ref.upper()}{pos}{alt.upper()}"
    return None


def guess_variant_type(protein_hgvs: Optional[str], cdna_hgvs: Optional[str], raw: str) -> Optional[str]:
    text = " ".join([protein_hgvs or "", cdna_hgvs or "", raw or ""]).lower()
    if any(term in text for term in ["fusion", "融合"]):
        return "fusion"
    if any(term in text for term in ["rearrangement", "重排"]):
        return "rearrangement"
    if any(term in text for term in ["amplification", "amp", "扩增"]):
        return "amplification"
    if any(term in text for term in ["gain", "copy number gain", "cnv gain"]):
        return "copy_number_gain"
    if any(term in text for term in ["loss", "deletion", "del", "缺失"]):
        return "deletion"
    if any(term in text for term in ["splice", "剪接"]):
        return "splice_site"
    if any(term in text for term in ["stopgain", "nonsense", "无义", "ter", "*"]):
        return "nonsense"
    if protein_hgvs or (cdna_hgvs and ">" in cdna_hgvs):
        return "SNV"
    return None


def normalize_disease(raw_disease: str) -> str:
    text = (raw_disease or "DLBCL").strip()
    lowered = text.lower()
    if lowered in DLBCL_DIRECT_TERMS:
        return "DLBCL"
    if lowered in LBCL_NEAR_TERMS:
        return "LBCL"
    return text


class MolecularInputParser:
    protein_pattern = re.compile(
        r"(?P<gene>[A-Za-z0-9-]+)\s*(?P<protein>(?:p\.)?(?:[A-Z][a-z]{2}|[A-Z*])\d+(?:[A-Z][a-z]{2}|[A-Z*]|Ter))",
        re.IGNORECASE,
    )
    cdna_pattern = re.compile(r"(?P<gene>[A-Za-z0-9-]+)?\s*(?P<cdna>c\.\d+[A-Za-z]*[>_delinsdupA-Za-z0-9]*)", re.IGNORECASE)
    protein_only_hint_pattern = re.compile(r"(?P<gene>[A-Za-z0-9-]+)\s+(?P<pos>[A-Za-z*]{1,3}\d+[A-Za-z*]{1,3}|\d+[A-Za-z*]{1,3})", re.IGNORECASE)

    def parse(
        self,
        text: str,
        *,
        disease: str = "DLBCL",
        sample_type: Optional[str] = None,
        genome_build: Optional[str] = None,
        transcript: Optional[str] = None,
        variant_type: Optional[str] = None,
    ) -> list[NormalizedVariant]:
        variants: list[NormalizedVariant] = []
        seen: set[tuple[str, Optional[str], Optional[str]]] = set()
        chunks = self._variant_chunks(text)
        for chunk in chunks:
            parsed = self._parse_chunk(
                chunk,
                disease=disease,
                sample_type=sample_type,
                genome_build=genome_build,
                transcript=transcript,
                variant_type=variant_type,
            )
            if parsed is None:
                if re.match(r"^[A-Za-z][A-Za-z0-9-]{1,14}\b", chunk) and not re.search(r"VAF|深度|depth|问题|是否|请|患者|诊断", chunk, re.IGNORECASE):
                    parsed = self._insufficient_variant(chunk, disease=disease, sample_type=sample_type)
                else:
                    continue
            key = (parsed.gene, parsed.protein_hgvs, parsed.cdna_hgvs)
            if key not in seen:
                seen.add(key)
                variants.append(parsed)
        return self._consolidate_variants(variants)

    def _variant_chunks(self, text: str) -> list[str]:
        normalized = (text or "").replace("\r", "\n")
        starts = list(re.finditer(r"(?<![A-Za-z0-9_-])(?P<gene>[A-Z][A-Z0-9-]{1,14})\s+(?=(?:NM_|ENST|c\.|p\.|[A-Z*]\d+|fusion|融合|扩增|缺失|重排))", normalized, flags=re.IGNORECASE))
        chunks: list[str] = []
        for index, match in enumerate(starts):
            end = starts[index + 1].start() if index + 1 < len(starts) else len(normalized)
            chunk = normalized[match.start():end].strip(" \n\t,，;；。")
            question_at = re.search(r"(?:问题|请问|是否|能否|如何|有什么临床意义)[：:]?", chunk)
            if question_at and question_at.start() > 0:
                chunk = chunk[:question_at.start()].strip(" \n\t,，;；。")
            if chunk and (self.protein_pattern.search(chunk) or self.cdna_pattern.search(chunk) or re.search(r"融合|fusion|扩增|amplification|缺失|deletion|重排|rearrangement", chunk, re.IGNORECASE)):
                chunks.append(chunk)
        standalone_lines = [
            chunk.strip()
            for chunk in re.split(r"[\n]+", normalized)
            if chunk.strip()
            and re.match(r"^[A-Za-z][A-Za-z0-9-]{1,14}\b", chunk.strip())
            and not re.search(r"VAF|深度|depth|问题|是否|请|患者|诊断", chunk, re.IGNORECASE)
        ]
        if len(standalone_lines) > len(chunks):
            chunks = standalone_lines
        elif not chunks:
            chunks = [chunk.strip() for chunk in re.split(r"[\n,，;；]+", normalized) if chunk.strip() and not re.search(r"VAF|深度|depth|问题|是否|请|患者|诊断", chunk, re.IGNORECASE)]
        return chunks

    def _parse_chunk(
        self,
        chunk: str,
        *,
        disease: str,
        sample_type: Optional[str],
        genome_build: Optional[str],
        transcript: Optional[str],
        variant_type: Optional[str],
    ) -> Optional[NormalizedVariant]:
        leading_gene = re.match(r"^(?P<gene>[A-Za-z][A-Za-z0-9-]{1,14})\b", chunk)
        cdna_match = self.cdna_pattern.search(chunk)
        protein_token_match = re.search(r"\bp\.(?P<protein>(?:[A-Z][a-z]{2}|[A-Z*])\d+(?:[A-Z][a-z]{2}|[A-Z*]|Ter))\b", chunk, flags=re.IGNORECASE)
        gene = normalize_gene(leading_gene.group("gene")) if leading_gene else ""
        protein_token = protein_token_match.group("protein") if protein_token_match else None
        protein_hgvs = normalize_protein_hgvs(protein_token) if protein_token else None
        cdna_hgvs = cdna_match.group("cdna") if cdna_match else None
        transcript_match = re.search(r"\b(NM_\d+(?:\.\d+)?)\b", chunk, flags=re.IGNORECASE)
        chunk_transcript = transcript_match.group(1).upper() if transcript_match else transcript
        unresolved_position: Optional[str] = None
        if not gene and cdna_match and cdna_match.group("gene"):
            gene = normalize_gene(cdna_match.group("gene") or "")
        if not gene:
            bare_gene = re.match(r"^([A-Za-z0-9-]+)\b", chunk)
            gene = normalize_gene(bare_gene.group(1)) if bare_gene else ""
        if not gene:
            return None
        if not protein_hgvs:
            protein_only_hint = self.protein_only_hint_pattern.search(chunk)
            if protein_only_hint:
                unresolved_position = protein_only_hint.group("pos")
                hinted = normalize_protein_hgvs(protein_only_hint.group("pos"))
                if hinted:
                    protein_hgvs = hinted
        normalized = NormalizedVariant(
            variant_id=f"var_{uuid.uuid4().hex[:12]}",
            raw_input=chunk,
            gene=gene,
            protein_hgvs=protein_hgvs,
            cdna_hgvs=cdna_hgvs,
            genome_build=genome_build,
            transcript=chunk_transcript,
            variant_type=variant_type or guess_variant_type(protein_hgvs, cdna_hgvs, chunk),
            disease=normalize_disease(disease),
            sample_type=sample_type,
            unresolved_position=unresolved_position,
        )
        return MappingValidator().validate(normalized)

    def _insufficient_variant(self, chunk: str, *, disease: str, sample_type: Optional[str]) -> NormalizedVariant:
        gene_match = re.match(r"^([A-Za-z0-9-]+)\b", chunk)
        gene = normalize_gene(gene_match.group(1)) if gene_match else ""
        return NormalizedVariant(
            variant_id=f"var_{uuid.uuid4().hex[:12]}",
            raw_input=chunk,
            gene=gene,
            disease=normalize_disease(disease),
            sample_type=sample_type,
            mapping_status="insufficient",
            requires_confirmation=True,
            warnings=["无法从输入中识别明确蛋白或核酸 HGVS。"],
            missing_fields=["protein_hgvs 或 cdna_hgvs"],
        )

    @staticmethod
    def _completeness_score(variant: NormalizedVariant) -> int:
        """Rank how much site-level information a parse carries.

        cDNA + transcript + genomic coordinates beat a bare protein mention.
        Used only to pick the representative parse when the same gene + protein
        change appears in multiple input lines.
        """
        score = 0
        if variant.protein_hgvs:
            score += 1
        if variant.cdna_hgvs:
            score += 4
        if variant.transcript:
            score += 2
        if variant.genomic_hgvs:
            score += 2
        if variant.genome_build:
            score += 1
        if variant.mapping_status == "unique":
            score += 1
        return score

    def _consolidate_variants(self, variants: list[NormalizedVariant]) -> list[NormalizedVariant]:
        """Merge repeated parses of the same gene + protein variant.

        A report line like ``TP53 NM_000546.6:c.743G>A, p.Arg248Gln`` followed
        by a protein-only line ``TP53 p.R248Q`` yields two variants that look
        identical to the reader but differ in mapping depth (unique vs
        protein_level_only). Keep the most complete parse as the single
        representative and retain every raw input line for audit. Equally
        complete parses (e.g. two transcripts for the same protein change) are
        intentionally kept apart because their site-level annotations differ.
        """
        if len(variants) < 2:
            return variants
        groups: dict[tuple[str, str], list[NormalizedVariant]] = {}
        standalone: list[NormalizedVariant] = []
        for variant in variants:
            if variant.gene and variant.protein_hgvs:
                groups.setdefault((variant.gene.upper(), variant.protein_hgvs.upper()), []).append(variant)
            else:
                standalone.append(variant)
        merged: list[NormalizedVariant] = []
        for group in groups.values():
            group.sort(key=self._completeness_score, reverse=True)
            best = group[0]
            raw_parts = [best.raw_input]
            for variant in group[1:]:
                if self._completeness_score(variant) >= self._completeness_score(best):
                    merged.append(variant)
                    continue
                if variant.raw_input:
                    raw_parts.append(variant.raw_input)
            clean_raw = [part for part in dict.fromkeys(raw_parts) if part and part.strip()]
            if len(clean_raw) > 1:
                best.raw_input = "；".join(clean_raw)
            merged.append(best)
        return merged + standalone


class MappingValidator:
    def validate(self, variant: NormalizedVariant) -> NormalizedVariant:
        missing: list[str] = []
        warnings: list[str] = []
        annotation = self._annotate_variant(variant)
        variant.molecular_annotation = annotation
        if not variant.gene:
            missing.append("gene")
        if not variant.protein_hgvs and not variant.cdna_hgvs and not variant.genomic_hgvs:
            missing.append("protein_hgvs 或 cdna_hgvs")
        if not variant.disease:
            missing.append("disease")
        if not variant.sample_type:
            missing.append("sample_type")
        if missing:
            variant.mapping_status = "insufficient"
            variant.requires_confirmation = True
            variant.missing_fields = missing
            variant.warnings = [f"缺少关键字段：{', '.join(missing)}。"]
            return variant
        if variant.unresolved_position and not variant.protein_hgvs:
            warnings.append("输入仅包含蛋白位点线索，缺少完整蛋白 HGVS；系统已尝试通过解析器补充，若仍未命中则不能给出位点级确定性结论。")
            variant.mapping_status = "ambiguous"
            variant.requires_confirmation = True
        elif variant.cdna_hgvs and not variant.transcript:
            warnings.append("存在核酸 HGVS 但缺少转录本；系统已尝试通过解析器补充转录本与基因组坐标，若仍未命中则不能唯一解释核酸位点。")
            variant.mapping_status = "ambiguous"
            variant.requires_confirmation = True
        elif variant.genomic_hgvs and not variant.genome_build:
            warnings.append("存在基因组坐标但缺少 GRCh37/GRCh38；系统已尝试通过解析器补充，若仍未命中则不能唯一映射。")
            variant.mapping_status = "ambiguous"
            variant.requires_confirmation = True
        elif variant.protein_hgvs and not variant.cdna_hgvs:
            warnings.append("当前完成蛋白层面识别；系统可尝试通过解析器补充转录本、核酸 HGVS 与基因组坐标，解析失败时不会猜测。")
            variant.mapping_status = "protein_level_only"
            variant.requires_confirmation = False
        else:
            variant.mapping_status = "unique"
            variant.requires_confirmation = False
        if not variant.genome_build:
            warnings.append("缺少 GRCh37/GRCh38；系统可尝试通过解析器补充，涉及基因组坐标或精确位点解释时需补充。")
        if not variant.transcript:
            warnings.append("缺少转录本；系统可尝试通过解析器补充，不会自动猜测。")
        if annotation.get("protein_effect") == "loss_of_function":
            warnings.append("该变异可能导致蛋白功能丢失（LOF）。")
        if annotation.get("protein_effect") == "gain_of_function":
            warnings.append("该变异可能导致蛋白功能获得（GOF）。")
        variant.missing_fields = missing
        variant.warnings = warnings
        return variant

    def _annotate_variant(self, variant: NormalizedVariant) -> dict[str, Any]:
        gene = (variant.gene or "").upper()
        variant_type = (variant.variant_type or guess_variant_type(variant.protein_hgvs, variant.cdna_hgvs, variant.raw_input) or "unknown").lower()
        protein_effect = "unknown"
        if variant_type in {"nonsense", "frameshift", "splice_site", "deletion"}:
            protein_effect = "loss_of_function"
        elif variant_type in {"amplification", "copy_number_gain", "fusion", "rearrangement"}:
            protein_effect = "gain_of_function"
        elif variant_type == "snv" and variant.protein_hgvs:
            protein_effect = "possible_missense_effect"
        gene_role_map = {
            "TP53": "抑癌基因",
            "MYD88": "先天免疫信号通路适配蛋白",
            "CD79B": "BCR 复合体关键组分",
            "BCL2": "抗凋亡调控基因",
            "BCL6": "生发中心程序转录调控因子",
            "EZH2": "表观遗传调控因子（组蛋白甲基转移酶）",
            "CREBBP": "表观遗传调控因子（组蛋白乙酰转移酶）",
            "KMT2D": "表观遗传调控因子（组蛋白甲基转移酶）",
            "MYC": "转录调控与增殖驱动基因",
            "BRAF": "丝/苏氨酸激酶（MAPK 通路）",
            "EGFR": "受体酪氨酸激酶（ERBB 家族）",
            "ALK": "受体酪氨酸激酶（ALK 家族）",
            "FLT3": "受体酪氨酸激酶（FLT3 通路）",
            "BRCA1": "抑癌基因（同源重组修复）",
            "BRCA2": "抑癌基因（同源重组修复）",
            "ATM": "抑癌基因（DNA 损伤检查点激酶）",
            "PTEN": "抑癌基因（PI3K-AKT 负调控）",
            "RB1": "抑癌基因（细胞周期检查点）",
            "IDH1": "代谢酶基因（异柠檬酸脱氢酶）",
            "IDH2": "代谢酶基因（异柠檬酸脱氢酶）",
        }
        upstream_pathway_map = {
            "MYD88": ["TLR 受体信号", "IL-1R 受体信号"],
            "CD79B": ["BCR 受体复合体信号", "抗原刺激输入"],
            "TP53": ["DNA 损伤感应", "基因组应激信号"],
            "BCL2": ["线粒体凋亡信号", "内在凋亡通路"],
            "BCL6": ["生发中心程序信号", "B 细胞分化信号"],
            "EZH2": ["染色质重塑复合体信号", "PRC2 复合体"],
            "CREBBP": ["染色质重塑复合体信号", "转录共激活因子"],
            "KMT2D": ["染色质重塑复合体信号", "组蛋白甲基化信号"],
            "MYC": ["生长因子信号", "WNT 信号"],
            "BRAF": ["RAS 信号", "受体酪氨酸激酶上游信号"],
            "EGFR": ["配体结合受体激活", "ERBB 家族信号"],
            "ALK": ["配体结合受体激活", "ALK 家族信号"],
            "FLT3": ["FLT3 配体受体激活", "造血生长因子信号"],
            "BRCA1": ["DNA 双链断裂损伤", "同源重组修复信号"],
            "BRCA2": ["DNA 双链断裂损伤", "同源重组修复信号"],
            "ATM": ["DNA 双链断裂损伤", "检查点激活信号"],
            "PTEN": ["PI3K 信号", "生长因子受体信号"],
            "RB1": ["CDK4/6 信号", "细胞周期进展信号"],
            "IDH1": ["三羧酸循环代谢信号", "α-酮戊二酸代谢"],
            "IDH2": ["三羧酸循环代谢信号", "α-酮戊二酸代谢"],
        }
        downstream_pathway_map = {
            "MYD88": ["IRAK4 / IRAK1", "TRAF6", "NF-κB", "JAK-STAT"],
            "CD79B": ["SYK", "BTK", "NF-κB", "PI3K-AKT"],
            "TP53": ["细胞周期 arrest", "凋亡", "DNA 修复"],
            "BCL2": ["线粒体凋亡抑制", "CASPASE 级联抑制"],
            "BCL6": ["转录抑制", "生发中心维持"],
            "EZH2": ["H3K27me3 沉默", "转录抑制"],
            "CREBBP": ["组蛋白乙酰化", "转录激活调控"],
            "KMT2D": ["H3K4 甲基化", "转录激活调控"],
            "MYC": ["细胞增殖", "核糖体生物合成", "代谢重编程"],
            "BRAF": ["MEK / ERK", "细胞增殖", "存活信号"],
            "EGFR": ["RAS-RAF-MEK-ERK", "PI3K-AKT", "JAK-STAT"],
            "ALK": ["RAS-RAF-MEK-ERK", "PI3K-AKT", "JAK-STAT"],
            "FLT3": ["RAS-RAF-MEK-ERK", "PI3K-AKT", "STAT5"],
            "BRCA1": ["同源重组修复", "基因组稳定性维持"],
            "BRCA2": ["同源重组修复", "RAD51 招募"],
            "ATM": ["CHK2", "p53 稳定", "细胞周期检查点"],
            "PTEN": ["PI3K-AKT 信号负调控", "凋亡信号"],
            "RB1": ["E2F 转录因子", "G1/S 检查点"],
            "IDH1": ["2-羟基戊二酸累积", "表观遗传重编程"],
            "IDH2": ["2-羟基戊二酸累积", "表观遗传重编程"],
        }
        go_terms_map = {
            "MYD88": ["先天免疫信号转导", "受体介导 NF-κB 激活"],
            "CD79B": ["B 细胞受体信号转导", "适应性免疫应答"],
            "TP53": ["DNA 损伤修复", "凋亡调控", "细胞周期检查点"],
            "BCL2": ["凋亡负调控", "线粒体凋亡通路"],
            "BCL6": ["转录调控", "生发中心 B 细胞分化"],
            "EZH2": ["组蛋白甲基转移酶活性", "染色质修饰"],
            "CREBBP": ["转录共激活因子活性", "组蛋白乙酰转移酶活性"],
            "KMT2D": ["组蛋白甲基转移酶活性", "染色质组装"],
            "MYC": ["转录调控", "细胞增殖"],
            "BRAF": ["丝/苏氨酸激酶活性", "MAPK 级联"],
            "EGFR": ["受体酪氨酸激酶活性", "细胞增殖"],
            "ALK": ["受体酪氨酸激酶活性", "信号转导"],
            "FLT3": ["受体酪氨酸激酶活性", "信号转导"],
            "BRCA1": ["DNA 修复", "双链断裂修复"],
            "BRCA2": ["DNA 修复", "同源重组"],
            "ATM": ["DNA 损伤应答", "蛋白激酶活性"],
            "PTEN": ["脂质磷酸酶活性", "PI3K 信号负调控"],
            "RB1": ["细胞周期检查点", "细胞周期负调控"],
            "IDH1": ["异柠檬酸脱氢酶活性", "代谢过程"],
            "IDH2": ["异柠檬酸脱氢酶活性", "代谢过程"],
        }
        targetability_map = {
            "MYD88": ["BTK 通路抑制剂（研究线索）", "IRAK4 抑制剂（研究线索）"],
            "CD79B": ["BTK 通路抑制剂（研究线索）", "SYK 抑制剂（研究线索）"],
            "EZH2": ["EZH2 抑制剂（研究线索）"],
            "BRAF": ["BRAF 抑制剂", "MEK 抑制剂"],
            "EGFR": ["EGFR 酪氨酸激酶抑制剂"],
            "ALK": ["ALK 酪氨酸激酶抑制剂"],
            "FLT3": ["FLT3 抑制剂"],
            "BRCA1": ["PARP 抑制剂（治疗线索）"],
            "BRCA2": ["PARP 抑制剂（治疗线索）"],
            "IDH1": ["IDH1 抑制剂"],
            "IDH2": ["IDH2 抑制剂"],
            "PTEN": ["PI3K 通路抑制剂（研究线索）"],
        }
        return {
            "variant_type": variant_type,
            "protein_effect": protein_effect,
            "gene_role": gene_role_map.get(gene, "其他/需结合背景判断"),
            "upstream_pathways": upstream_pathway_map.get(gene, []),
            "downstream_pathways": downstream_pathway_map.get(gene, []),
            "go_terms": go_terms_map.get(gene, []),
            "oncology_effect": self._oncology_effect_for_gene(gene),
            "targetability": targetability_map.get(gene, []),
            "exon_relevance": self._infer_exon_relevance(variant),
            "protein_impact_note": self._protein_impact_note(variant, protein_effect),
            "database_class_hint": self._database_class_hint(gene, variant_type),
        }

    def _oncology_effect_for_gene(self, gene: str) -> str:
        return {
            "MYD88": "促进生存与 NF-κB 激活",
            "CD79B": "增强 BCR 下游信号",
            "TP53": "基因组稳定性受损",
            "BCL2": "抑制凋亡",
            "BCL6": "生发中心程序重编程",
            "EZH2": "表观遗传状态改变",
            "CREBBP": "转录与表观遗传失调",
            "KMT2D": "表观遗传失调",
            "MYC": "增殖与代谢重编程",
            "BRAF": "增殖信号激活",
            "EGFR": "生长信号激活",
            "ALK": "生长信号激活",
            "FLT3": "生长信号激活",
            "BRCA1": "DNA 修复缺陷",
            "BRCA2": "DNA 修复缺陷",
            "ATM": "DNA 损伤检查点缺陷",
            "PTEN": "生存信号增强",
            "RB1": "细胞周期检查点失活",
            "IDH1": "代谢与表观遗传重编程",
            "IDH2": "代谢与表观遗传重编程",
        }.get(gene, "背景依赖")

    def _infer_exon_relevance(self, variant: NormalizedVariant) -> str:
        raw = " ".join([variant.raw_input or "", variant.protein_hgvs or "", variant.cdna_hgvs or ""]).lower()
        if any(term in raw for term in ["splice", "剪接"]):
            return "剪接相关位点"
        if any(term in raw for term in ["exon", "外显子"]):
            return "明确外显子相关"
        if variant.cdna_hgvs and re.search(r"c\.\d+", variant.cdna_hgvs):
            return "编码区变异，可能位于外显子"
        if variant.variant_type in {"fusion", "rearrangement", "amplification", "copy_number_gain", "deletion"}:
            return "结构变异或拷贝数事件"
        return "仅有蛋白层信息，外显子需结合转录本确认"

    def _protein_impact_note(self, variant: NormalizedVariant, protein_effect: str) -> str:
        if protein_effect == "loss_of_function":
            return "提示可能导致蛋白功能缺失、截短或表达下降。"
        if protein_effect == "gain_of_function":
            return "提示可能导致蛋白功能增强、异常激活或通路重连。"
        if protein_effect == "possible_missense_effect":
            return "该错义改变可能影响蛋白活性、稳定性或分子相互作用，需结合结构域、保守性和文献进一步判断。"
        return "当前证据不足以对蛋白层功能影响作出定性结论。"

    def _database_class_hint(self, gene: str, variant_type: str) -> str:
        if gene in {"BRCA1", "BRCA2", "ATM", "PTEN", "RB1"} and variant_type in {"nonsense", "frameshift", "splice_site", "deletion"}:
            return "可能致病（功能缺失型）"
        if gene in {"MYD88", "CD79B", "BRAF", "EGFR", "ALK", "FLT3", "IDH1", "IDH2"}:
            return "可能致癌或可操作"
        return "背景依赖"


class EvidenceProvider(Protocol):
    provider_name: str

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        ...


class MockEvidenceProvider:
    provider_name = "mock"

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        keys = self._candidate_keys(variant)
        retrieved_at = utc_now_iso()
        records: list[RawEvidenceRecord] = []
        seen_ids: set[str] = set()
        for key in keys:
            for record in MOCK_KNOWLEDGE.get(key, []):
                provider_record_id = str(record.get("provider_record_id") or f"MOCK-{uuid.uuid4().hex[:8]}")
                if provider_record_id in seen_ids:
                    continue
                seen_ids.add(provider_record_id)
                records.append(
                    RawEvidenceRecord(
                        provider=str(record.get("provider") or self.provider_name),
                        provider_record_id=provider_record_id,
                        provider_version=str(record.get("source_version") or "mock-mvp"),
                        raw_response=record,
                        retrieved_at=retrieved_at,
                    )
                )
        return records

    def _candidate_keys(self, variant: NormalizedVariant) -> list[str]:
        candidates = [f"{variant.gene}|{(variant.protein_hgvs or '').upper()}"]
        if variant.unresolved_position:
            normalized_pos = variant.unresolved_position.upper()
            if normalized_pos and variant.gene == "TP53" and normalized_pos.startswith("R248"):
                candidates.append("TP53|P.R248Q")
        if variant.protein_hgvs is None and variant.gene in {"TP53", "MYD88", "CD79B"}:
            candidates.extend([f"{variant.gene}|P.{hint}" for hint in ["R248Q", "L265P", "Y196H"] if hint])
        return list(dict.fromkeys(candidates))


MOCK_POPULATION_ANNOTATION: dict[str, dict[str, Any]] = {
    "MYD88|P.L265P": {"rsid": "rs387907274", "af": 1.2e-05, "consequence": "missense_variant", "sift": "deleterious", "polyphen": "probably_damaging"},
    "CD79B|P.Y196H": {"rsid": "rs771727818", "af": 5.0e-05, "consequence": "missense_variant", "sift": "deleterious", "polyphen": "possibly_damaging"},
    "TP53|P.R248Q": {"rsid": "rs11540652", "af": 1.0e-06, "consequence": "missense_variant", "sift": "deleterious", "polyphen": "probably_damaging"},
}


class MockGnomADProvider:
    """Mock population-frequency annotation so mock/offline runs also cover gnomAD."""

    provider_name = "gnomAD"

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        key = f"{variant.gene}|{(variant.protein_hgvs or '').upper()}"
        annot = MOCK_POPULATION_ANNOTATION.get(key)
        resolution = MOCK_RESOLUTION.get(key)
        if not annot or not resolution:
            return []
        retrieved_at = utc_now_iso()
        label = f"{variant.gene} {variant.protein_hgvs or ''}".strip()
        af = float(annot["af"])
        claim = (
            f"gnomAD 群体频率（mock）：{label} 总体等位基因频率约 {af:.2e}（罕见）；"
            f"dbSNP {annot['rsid']}。群体频率用于辅助判断变异罕见程度，不单独构成诊断或治疗结论。"
        )
        return [
            RawEvidenceRecord(
                provider=self.provider_name,
                provider_record_id=f"MOCK-GNOMAD-{variant.gene}-{variant.protein_hgvs or 'NA'}",
                provider_version="mock-mvp",
                raw_response={
                    "provider": self.provider_name,
                    "provider_record_id": f"MOCK-GNOMAD-{variant.gene}-{variant.protein_hgvs or 'NA'}",
                    "source_title": f"gnomAD mock annotation: {label}",
                    "source_title_zh": f"gnomAD 群体频率（示例）：{label}",
                    "source_url": "https://gnomad.broadinstitute.org/",
                    "source_version": "mock-mvp",
                    "access_status": "metadata_only",
                    "evidence_type": "population frequency",
                    "evidence_level": "L5",
                    "disease": "unknown",
                    "direction": "annotation",
                    "record_status": "mock_accepted",
                    "matched_variant": label,
                    "claim": claim,
                    "population": "gnomAD 参考人群汇总（mock），非 DLBCL 患者队列。",
                    "intervention_and_outcome": "不适用；群体频率不构成治疗证据。",
                    "applicability": "用于变异罕见程度判断与 ACMG BA1/BS1 类频率证据参考。",
                    "limitations": "当前为 MVP mock 注释，正式解读前请用 live 模式核对实时频率。",
                    "submission_conflict": False,
                    "gnomad_af": af,
                    "rsid": annot["rsid"],
                },
                retrieved_at=retrieved_at,
            )
        ]


class MockVEPProvider:
    """Mock functional-consequence annotation so mock/offline runs also cover VEP."""

    provider_name = "EnsemblVEP"

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        key = f"{variant.gene}|{(variant.protein_hgvs or '').upper()}"
        annot = MOCK_POPULATION_ANNOTATION.get(key)
        resolution = MOCK_RESOLUTION.get(key)
        if not annot or not resolution:
            return []
        retrieved_at = utc_now_iso()
        label = f"{variant.gene} {variant.protein_hgvs or ''}".strip()
        claim = (
            f"Ensembl VEP 功能注释（mock）：{label} 转录本后果为 {annot['consequence']}；"
            f"计算预测 SIFT {annot['sift']}、PolyPhen-2 {annot['polyphen']}。"
            "VEP 后果与预测为计算注释，用于变异解读的辅助参考，不单独构成诊断或治疗结论。"
        )
        return [
            RawEvidenceRecord(
                provider=self.provider_name,
                provider_record_id=f"MOCK-VEP-{variant.gene}-{variant.protein_hgvs or 'NA'}",
                provider_version="mock-mvp",
                raw_response={
                    "provider": self.provider_name,
                    "provider_record_id": f"MOCK-VEP-{variant.gene}-{variant.protein_hgvs or 'NA'}",
                    "source_title": f"Ensembl VEP mock annotation: {label}",
                    "source_title_zh": f"Ensembl VEP 功能注释（示例）：{label}",
                    "source_url": "https://rest.ensembl.org/",
                    "source_version": "mock-mvp",
                    "access_status": "metadata_only",
                    "evidence_type": "functional consequence / in-silico prediction",
                    "evidence_level": "L5",
                    "disease": "unknown",
                    "direction": "annotation",
                    "record_status": "mock_accepted",
                    "matched_variant": label,
                    "claim": claim,
                    "population": "不适用；VEP 为转录本/蛋白层计算注释。",
                    "intervention_and_outcome": "不适用；功能预测不构成治疗证据。",
                    "applicability": "用于确定变异对蛋白编码的影响与优先级，需结合 ClinVar/CIViC 疾病特异证据。",
                    "limitations": "当前为 MVP mock 注释，正式解读前请用 live 模式核对转录本与后果。",
                    "submission_conflict": False,
                    "consequence_terms": [str(annot["consequence"])],
                    "sift_prediction": str(annot["sift"]),
                    "polyphen_prediction": str(annot["polyphen"]),
                },
                retrieved_at=retrieved_at,
            )
        ]


class ClinVarProvider:
    provider_name = "ClinVar"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(self, *, timeout_seconds: float = 8.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        candidates = self._candidate_terms(variant)
        if not candidates:
            return []
        retrieved_at = utc_now_iso()
        records: list[RawEvidenceRecord] = []
        seen_ids: set[str] = set()
        for term in candidates:
            try:
                with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                    search_resp = client.get(
                        f"{self.base_url}/esearch.fcgi",
                        params={"db": "clinvar", "term": term, "retmode": "json", "retmax": 5},
                    )
                    search_resp.raise_for_status()
                    ids = search_resp.json().get("esearchresult", {}).get("idlist", [])
                    if not ids:
                        continue
                    summary_resp = client.get(
                        f"{self.base_url}/esummary.fcgi",
                        params={"db": "clinvar", "id": ",".join(ids), "retmode": "json"},
                    )
                    summary_resp.raise_for_status()
                    result = summary_resp.json().get("result", {})
            except Exception as exc:
                return [self._error_record(str(exc), retrieved_at)]
            for uid in result.get("uids", []):
                if uid in seen_ids:
                    continue
                item = result.get(uid, {})
                if not self._passes_variant_gate(item, variant):
                    continue
                seen_ids.add(uid)
                records.append(
                    RawEvidenceRecord(
                        provider=self.provider_name,
                        provider_record_id=str(item.get("accession") or f"VCV{int(uid):09d}"),
                        provider_version="ClinVar E-utilities live",
                        raw_response=self._normalize_summary(uid, item, variant),
                        retrieved_at=retrieved_at,
                    )
                )
        return records

    def _candidate_terms(self, variant: NormalizedVariant) -> list[str]:
        variant_tokens = [variant.protein_hgvs, variant.cdna_hgvs, variant.unresolved_position]
        terms = [f'{variant.gene}[gene] AND "{token}"' for token in variant_tokens if token]
        if variant.gene and not terms:
            terms.append(f"{variant.gene}[gene]")
        return list(dict.fromkeys(terms))

    def _passes_variant_gate(self, item: dict[str, Any], variant: NormalizedVariant) -> bool:
        if not item:
            return False
        haystack = json.dumps(item, ensure_ascii=False, default=str)
        if variant.gene and variant.gene.lower() not in haystack.lower():
            return False
        tokens = [variant.protein_hgvs, variant.cdna_hgvs, variant.unresolved_position]
        return not any(tokens) or any(self._variant_token_matches(token or "", haystack) for token in tokens if token)

    def _variant_token_matches(self, token: str, haystack: str) -> bool:
        compact_haystack = re.sub(r"[^A-Za-z0-9*]", "", haystack).upper()
        compact_token = re.sub(r"^p\.", "", token, flags=re.IGNORECASE)
        compact_token = re.sub(r"[^A-Za-z0-9*]", "", compact_token).upper()
        if compact_token and compact_token in compact_haystack:
            return True
        protein = re.fullmatch(r"([A-Z*])(\d+)([A-Z*])", compact_token)
        if not protein:
            return False
        one_to_three = {value.upper(): key.upper() for key, value in AMINO_ACID_3_TO_1.items()}
        ref, pos, alt = protein.groups()
        three_letter = f"{one_to_three.get(ref, ref)}{pos}{one_to_three.get(alt, alt)}"
        return three_letter in compact_haystack

    def _classification(self, item: dict[str, Any], key: str) -> dict[str, Any]:
        value = item.get(key)
        return value if isinstance(value, dict) else {}

    def _trait_names(self, *classifications: dict[str, Any]) -> list[str]:
        names: list[str] = []
        for classification in classifications:
            for trait in classification.get("trait_set") or []:
                if isinstance(trait, dict) and trait.get("trait_name"):
                    names.append(str(trait["trait_name"]))
        return list(dict.fromkeys(names))

    def _normalize_summary(self, uid: str, item: dict[str, Any], variant: NormalizedVariant) -> dict[str, Any]:
        title = str(item.get("title") or item.get("variation_name") or f"ClinVar Variation {uid}")
        germline = self._classification(item, "germline_classification")
        clinical_impact = self._classification(item, "clinical_impact_classification")
        oncogenicity = self._classification(item, "oncogenicity_classification")
        classifications = [
            ("germline", germline.get("description")),
            ("clinical impact", clinical_impact.get("description")),
            ("oncogenicity", oncogenicity.get("description")),
        ]
        classification_text = "；".join(f"{localize_term(name)}：{localize_term(value)}" for name, value in classifications if value) or "未知"
        review_statuses = [str(value.get("review_status")) for value in [germline, clinical_impact, oncogenicity] if value.get("review_status")]
        review_status = "; ".join(dict.fromkeys(review_statuses)) or "unknown"
        disease = "; ".join(self._trait_names(germline, clinical_impact, oncogenicity)) or "unknown"
        evidence_type = "somatic oncogenicity / somatic clinical impact" if oncogenicity or clinical_impact else "germline pathogenicity"
        accession = str(item.get("accession") or f"VCV{int(uid):09d}")
        return {
            "provider": self.provider_name,
            "provider_record_id": accession,
            "source_title": title,
            "source_title_zh": f"ClinVar变异记录：{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or ''}",
            "source_url": f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{accession}/",
            "source_version": "ClinVar E-utilities live",
            "publication_or_release_date": item.get("last_update") or oncogenicity.get("last_evaluated") or clinical_impact.get("last_evaluated") or germline.get("last_evaluated"),
            "access_status": "metadata_only",
            "evidence_type": evidence_type,
            "evidence_level": self._clinvar_to_internal_level(item),
            "germline_classification": germline.get("description"),
            "oncogenicity_classification": oncogenicity.get("description"),
            "clinical_impact_classification": clinical_impact.get("description"),
            "disease": disease,
            "direction": "database_record",
            "record_status": "live_metadata",
            "review_status": review_status,
            "star_rating": item.get("star_rating"),
            "matched_variant": f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position or ''}".strip(),
            "submission_conflict": "conflict" in str(review_status).lower(),
            "last_evaluated": oncogenicity.get("last_evaluated") or clinical_impact.get("last_evaluated") or germline.get("last_evaluated"),
            "claim": f"ClinVar 记录提供 {variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or ''} 的分类信息：{classification_text}；需区分胚系致病性、体细胞致癌性和体细胞临床影响，不能自动等同于 DLBCL 可靶向治疗证据。",
            "population": "ClinVar 元数据通常不提供完整 DLBCL 患者级入组人群。",
            "intervention_and_outcome": "不适用；ClinVar 记录本身不是治疗试验。",
            "applicability": "可作为变异数据库解释线索；若要形成 DLBCL 结论，需结合 DLBCL 直接证据和原始来源核验。",
            "limitations": "MVP 阶段仅解析 ClinVar ESummary 元数据，尚未核验完整 VCV/RCV/SCV 细节。",
        }

    def _clinvar_to_internal_level(self, item: dict[str, Any]) -> str:
        descriptions = [
            self._classification(item, key).get("description")
            for key in ["germline_classification", "clinical_impact_classification", "oncogenicity_classification"]
        ]
        classification = " ".join(str(value) for value in descriptions if value).lower()
        reviews = [
            self._classification(item, key).get("review_status")
            for key in ["germline_classification", "clinical_impact_classification", "oncogenicity_classification"]
        ]
        stars = " ".join(str(value) for value in reviews if value)
        if any(term in classification for term in ["pathogenic", "likely pathogenic"]):
            return "L4" if "somatic" in classification or "oncogenic" in classification else "L5"
        if any(term in classification for term in ["oncogenic", "likely oncogenic"]):
            return "L4"
        if any(term in classification for term in ["conflicting", "vus", "uncertain"]):
            return "L5"
        if "3" in stars or "4" in stars:
            return "L4"
        return "L5"

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="CLINVAR_QUERY_ERROR",
            provider_version="ClinVar E-utilities live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "CLINVAR_QUERY_ERROR",
                "source_title": "ClinVar query error",
                "source_url": "https://www.ncbi.nlm.nih.gov/clinvar/",
                "source_version": "ClinVar E-utilities live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "ClinVar 查询失败，不能据此形成确定性分子证据结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class CivicProvider:
    provider_name = "CIViC"
    graphql_url = "https://civicdb.org/api/graphql"
    variant_query = """
        query FindVariant($gene: String!, $variant: String!) {
          browseVariants(featureName: $gene, variantName: $variant, first: 10) {
            nodes { id name featureName }
          }
        }
    """
    evidence_query = """
        query VariantEvidence($variantId: Int!) {
          evidenceItems(variantId: $variantId, first: 50) {
            nodes {
              id name description status evidenceLevel evidenceType
              evidenceDirection significance variantOrigin
              disease { name displayName }
              therapies { id name }
              source { title citation publicationDate publicationYear sourceUrl }
            }
          }
        }
    """

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        variant_name = (variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position or "").replace("p.", "")
        if not variant.gene or not variant_name:
            return []
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                variant_data = self._graphql(
                    client,
                    self.variant_query,
                    {"gene": variant.gene, "variant": variant_name},
                )
                candidates = variant_data.get("browseVariants", {}).get("nodes", [])
                variant_ids = [
                    int(item["id"])
                    for item in candidates
                    if isinstance(item, dict)
                    and str(item.get("featureName") or "").upper() == variant.gene.upper()
                    and self._same_variant_name(str(item.get("name") or ""), variant_name)
                ]
                items: list[dict[str, Any]] = []
                for variant_id in variant_ids:
                    evidence_data = self._graphql(client, self.evidence_query, {"variantId": variant_id})
                    nodes = evidence_data.get("evidenceItems", {}).get("nodes", [])
                    items.extend(item for item in nodes if isinstance(item, dict))
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]

        records: list[RawEvidenceRecord] = []
        seen_ids: set[str] = set()
        for item in items:
            evidence_id = str(item.get("id") or "")
            if not evidence_id or evidence_id in seen_ids or not self._passes_record_gate(item, variant):
                continue
            seen_ids.add(evidence_id)
            records.append(
                RawEvidenceRecord(
                    provider=self.provider_name,
                    provider_record_id=f"EID{evidence_id}",
                    provider_version="CIViC GraphQL API live",
                    raw_response=self._normalize_item(evidence_id, item, variant),
                    retrieved_at=retrieved_at,
                )
            )
        return records

    def _graphql(self, client: httpx.Client, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        response = client.post(self.graphql_url, json={"query": query, "variables": variables})
        response.raise_for_status()
        payload = response.json()
        errors = payload.get("errors") or []
        if errors:
            message = "; ".join(str(item.get("message") or item) for item in errors)
            raise RuntimeError(f"CIViC GraphQL error: {message}")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise RuntimeError("CIViC GraphQL response did not contain data")
        return data

    def _same_variant_name(self, civic_name: str, requested_name: str) -> bool:
        normalize = lambda value: re.sub(r"[^A-Za-z0-9*]", "", value or "").upper()
        return normalize(civic_name) == normalize(requested_name)

    def _passes_record_gate(self, item: dict[str, Any], variant: NormalizedVariant) -> bool:
        record_status = str(item.get("status") or item.get("record_status") or "").lower()
        if record_status not in {"accepted", "submitted", "supported", "verified", "curated", "mock_accepted"}:
            return False
        if not item.get("disease"):
            return False
        disease = item.get("disease")
        disease_name = (disease.get("displayName") or disease.get("name")) if isinstance(disease, dict) else disease
        disease_text = str(disease_name or "")
        if variant.disease == "DLBCL" and disease_text:
            lowered = disease_text.lower()
            if "diffuse large b-cell" not in lowered and "dlbcl" not in lowered and "large b-cell" not in lowered and "b-cell lymphoma" not in lowered:
                return False
        return True

    def _normalize_item(self, evidence_id: str, item: dict[str, Any], variant: NormalizedVariant) -> dict[str, Any]:
        disease_raw = item.get("disease")
        disease = (disease_raw.get("displayName") or disease_raw.get("name")) if isinstance(disease_raw, dict) else disease_raw
        therapies = item.get("therapies") or item.get("drugs") or []
        drug = self._therapy_names(therapies)
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        evidence_level = self._civic_to_internal_level(item)
        record_status = str(item.get("status") or item.get("record_status") or "unknown")
        original_claim = str(item.get("description") or item.get("evidence_statement") or "").strip()
        claim_zh = self._compose_chinese_claim(
            variant=variant,
            disease=str(disease or "unknown"),
            evidence_type=str(item.get("evidenceType") or item.get("evidence_type") or item.get("type") or "unknown"),
            direction=str(item.get("evidenceDirection") or item.get("evidence_direction") or item.get("direction") or "unknown"),
            level=str(item.get("evidenceLevel") or item.get("evidence_level") or item.get("level") or "unknown"),
            drug=drug,
        )
        return {
            "provider": self.provider_name,
            "provider_record_id": f"EID{evidence_id}",
            "source_title": source.get("title") or f"CIViC证据记录 {evidence_id}",
            "source_title_zh": f"CIViC证据：{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or ''}（{localize_disease(disease or '疾病未知')}）",
            "source_url": f"https://civicdb.org/evidence/{evidence_id}",
            "source_version": "CIViC GraphQL API live",
            "publication_or_release_date": source.get("publicationDate") or source.get("publicationYear") or source.get("publication_date") or source.get("publication_year"),
            "access_status": "metadata_only",
            "evidence_type": item.get("evidenceType") or item.get("evidence_type") or item.get("type") or "unknown",
            "evidence_level": evidence_level,
            "disease": disease or "unknown",
            "drug": drug,
            "direction": item.get("evidenceDirection") or item.get("evidence_direction") or item.get("direction"),
            "record_status": record_status,
            "review_status": "已由 CIViC 编辑审核接受" if record_status.lower() == "accepted" else "已提交 CIViC，尚待编辑审核",
            "matched_variant": f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position or ''}".strip(),
            "claim": claim_zh if record_status.lower() == "accepted" else claim_zh.replace("CIViC 已审核记录", "CIViC 待审核记录（仅作线索）", 1),
            "original_claim": original_claim or None,
            "population": "需核验 CIViC 来源文献中的具体入组人群。",
            "intervention_and_outcome": "需核验原始文献中的干预、比较和结局。",
            "applicability": "只有疾病匹配 DLBCL/LBCL 且证据状态可靠时，才可作为 DLBCL 证据依据。",
            "limitations": "CIViC 元数据不能替代原文全文核验，非 DLBCL 证据不得直接外推。",
            "submission_conflict": False,
        }

    def _compose_chinese_claim(
        self,
        *,
        variant: NormalizedVariant,
        disease: str,
        evidence_type: str,
        direction: str,
        level: str,
        drug: Optional[str],
    ) -> str:
        variant_label = f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position or ''}".strip()
        type_zh = localize_term(evidence_type)
        direction_zh = localize_term(direction)
        disease_zh = localize_disease(disease)
        parts = [
            f"CIViC 已审核记录收录了 {variant_label} 在{disease_zh}中的{type_zh}证据",
            f"证据方向为{direction_zh}",
            f"CIViC 原始证据级别为 {level}",
        ]
        if drug:
            parts.append(f"相关治疗为 {drug}")
        return "；".join(parts) + "。该记录仅用于分子证据解释，仍需结合原始文献和患者临床背景。"

    def _civic_to_internal_level(self, item: dict[str, Any]) -> str:
        level = str(item.get("evidenceLevel") or item.get("evidence_level") or item.get("level") or "").upper()
        evidence_type = str(item.get("evidenceType") or item.get("evidence_type") or item.get("type") or "").lower()
        direction = str(item.get("evidenceDirection") or item.get("evidence_direction") or item.get("direction") or "").lower()
        if level in {"A", "B"} and direction in {"supports", "relevant", "druggable"}:
            return "L2"
        if level in {"C", "D"}:
            return "L3"
        if any(term in evidence_type for term in ["predictive", "diagnostic", "prognostic", "oncogenic"]):
            return "L3" if level not in {"A", "B"} else "L2"
        return "L4"

    def _therapy_names(self, therapies: Any) -> Optional[str]:
        if not therapies:
            return None
        if isinstance(therapies, str):
            return therapies
        if isinstance(therapies, list):
            names = []
            for therapy in therapies:
                if isinstance(therapy, dict):
                    name = therapy.get("name") or therapy.get("display_name")
                    if name:
                        names.append(str(name))
                elif therapy:
                    names.append(str(therapy))
            return ", ".join(names) if names else None
        return str(therapies)

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="CIVIC_QUERY_ERROR",
            provider_version="CIViC GraphQL API live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "CIVIC_QUERY_ERROR",
                "source_title": "CIViC query error",
                "source_url": "https://civicdb.org/",
                "source_version": "CIViC API live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "CIViC 查询失败，不能据此形成确定性分子证据结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


def _extract_myvariant_hits(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        if isinstance(data.get("hits"), list):
            return [item for item in data["hits"] if isinstance(item, dict)]
        if data.get("query") is not None or data.get("_id") is not None:
            return [data]
    return []


def _nested_get(item: dict[str, Any], *path: str) -> Any:
    current: Any = item
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


class MyVariantProvider:
    """Aggregated variant annotation (rsID, population frequency, functional
    predictions, ClinVar summary) via the MyVariant.info ``/query`` endpoint
    with gene + snpeff consequence fields."""

    provider_name = "MyVariant"
    base_url = "https://myvariant.info/v1"

    def __init__(self, *, timeout_seconds: float = 10.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        query = myvariant_fielded_query(variant)
        if not query:
            return []
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(
                    f"{self.base_url}/query",
                    params={"q": query, "species": "human", "size": 5},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        if isinstance(data, dict) and not data.get("hits"):
            return []
        records: list[RawEvidenceRecord] = []
        seen: set[str] = set()
        for hit in _extract_myvariant_hits(data)[:5]:
            raw = self._normalize_hit(hit, variant)
            if not raw:
                continue
            record_id = str(raw.get("provider_record_id") or "")
            if record_id in seen:
                continue
            seen.add(record_id)
            records.append(
                RawEvidenceRecord(
                    provider=self.provider_name,
                    provider_record_id=record_id,
                    provider_version="MyVariant.info API live",
                    raw_response=raw,
                    retrieved_at=retrieved_at,
                )
            )
        return records

    def _build_query(self, variant: NormalizedVariant) -> Optional[str]:
        # Kept for backward compatibility; new code uses myvariant_fielded_query().
        return myvariant_fielded_query(variant)

    def _normalize_hit(self, hit: dict[str, Any], variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        if not hit:
            return None
        label = " ".join(item for item in [
            variant.gene,
            variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position,
        ] if item)
        record_id = str(hit.get("_id") or hit.get("query") or f"MYVARIANT-{uuid.uuid4().hex[:10]}")
        rsid = str(_nested_get(hit, "dbsnp", "rsid") or _nested_get(hit, "clinvar", "rsid") or hit.get("rsid") or "").strip()
        allele_freq = self._allele_frequency(hit)
        predictions = self._functional_predictions(hit)
        clinvar_summary = self._clinvar_summary(hit)
        genomic_hgvs = self._genomic_hgvs(hit)
        claim_parts = [f"MyVariant 聚合注释提供了 {label} 的变异附加信息"]
        if rsid:
            claim_parts.append(f"dbSNP 编号 {rsid}")
        if allele_freq is not None:
            claim_parts.append(f"群体等位基因频率约 {allele_freq:.2e}（罕见）")
        if predictions:
            claim_parts.append(f"功能预测：{'；'.join(predictions)}")
        if clinvar_summary:
            claim_parts.append(f"ClinVar 概要：{clinvar_summary}")
        claim = "；".join(claim_parts) + "。该注释用于变异解读的辅助参考，不单独构成治疗或诊断结论。"
        return {
            "provider": self.provider_name,
            "provider_record_id": record_id,
            "source_title": f"MyVariant.info annotation: {label}",
            "source_title_zh": f"MyVariant 变异注释：{label}",
            "source_url": f"https://myvariant.info/v1/variant/{urllib.parse.quote(record_id, safe='')}",
            "source_version": "MyVariant.info API live",
            "publication_or_release_date": None,
            "access_status": "metadata_only",
            "evidence_type": "population frequency / functional prediction",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "live_metadata",
            "review_status": "聚合注释（gnomAD/dbNSFP/CADD/ClinVar 等）",
            "matched_variant": label,
            "claim": claim,
            "population": "gnomAD/ExAC 等群体数据库汇总，非 DLBCL 患者队列。",
            "intervention_and_outcome": "不适用；群体频率与功能预测不构成治疗证据。",
            "applicability": "用于变异注释与优先级参考，需结合 ClinVar/CIViC 的疾病特异性证据。",
            "limitations": "MyVariant 聚合结果需按版本核对；功能预测为计算推断，不能替代实验验证和临床判断。",
            "submission_conflict": False,
            "rsid": rsid or None,
            "allele_freq": allele_freq,
            "genomic_hgvs": genomic_hgvs,
        }

    def _allele_frequency(self, hit: dict[str, Any]) -> Optional[float]:
        for source in ("gnomad_exome", "gnomad_genome", "exac"):
            af = _nested_get(hit, source, "af")
            if isinstance(af, (int, float)) and af >= 0:
                return float(af)
        return None

    def _functional_predictions(self, hit: dict[str, Any]) -> list[str]:
        predictions: list[str] = []
        dbnsfp = hit.get("dbnsfp") if isinstance(hit.get("dbnsfp"), dict) else {}
        revel = _nested_get(dbnsfp, "revel_score")
        if isinstance(revel, (int, float)):
            predictions.append(f"REVEL {revel:.2f}")
        cadd = hit.get("cadd")
        if isinstance(cadd, list) and cadd:
            phred = cadd[0].get("phred") if isinstance(cadd[0], dict) else None
            if isinstance(phred, (int, float)):
                predictions.append(f"CADD {phred:.1f}")
        elif isinstance(cadd, dict) and isinstance(cadd.get("phred"), (int, float)):
            predictions.append(f"CADD {cadd['phred']:.1f}")
        polyphen = _nested_get(dbnsfp, "polyphen2", "hdiv", "pred")
        if polyphen:
            predictions.append(f"Polyphen {polyphen}")
        sift = _nested_get(dbnsfp, "sift", "pred")
        if sift:
            predictions.append(f"SIFT {sift}")
        return predictions[:4]

    def _clinvar_summary(self, hit: dict[str, Any]) -> Optional[str]:
        clinvar = hit.get("clinvar")
        if not isinstance(clinvar, dict):
            return None
        significance = clinvar.get("clinical_significance")
        if isinstance(significance, list) and significance:
            values = [str(item) for item in significance]
            return "、".join(values[:4])
        return None

    def _genomic_hgvs(self, hit: dict[str, Any]) -> Optional[str]:
        raw = hit.get("hgvs")
        entries: list[str] = []
        if isinstance(raw, str):
            entries = [raw]
        elif isinstance(raw, dict):
            entries = [str(value) for value in raw.values()]
        elif isinstance(raw, list):
            entries = [str(value) for value in raw]
        for entry in entries:
            if re.match(r"^chr[^:]+:g\.", entry, re.IGNORECASE):
                return entry
        vcf = hit.get("vcf")
        if isinstance(vcf, dict) and all(vcf.get(key) for key in ("chrom", "pos", "ref", "alt")):
            return f"chr{vcf['chrom']}:g.{vcf['pos']}{vcf['ref']}>{vcf['alt']}"
        return None

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="MYVARIANT_QUERY_ERROR",
            provider_version="MyVariant.info API live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "MYVARIANT_QUERY_ERROR",
                "source_title": "MyVariant query error",
                "source_url": "https://myvariant.info/",
                "source_version": "MyVariant.info API live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "MyVariant 查询失败，不能据此形成确定性分子证据结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class GnomADProvider:
    """Population frequency from gnomAD via GraphQL. Requires a resolved SNV
    genomic coordinate (chr:g.POSREF>ALT); indels and protein-only inputs are
    skipped because gnomAD is keyed by genomic locus."""

    provider_name = "gnomAD"
    base_url = "https://gnomad.broadinstitute.org/api"
    _SNV_RE = re.compile(r"^chr(?P<chrom>[0-9XYM]+):g\.(?P<pos>\d+)(?P<ref>[ACGT])>(?P<alt>[ACGT])$", re.IGNORECASE)

    def __init__(self, *, timeout_seconds: float = 12.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        variant_id = self._to_variant_id(variant.genomic_hgvs)
        if not variant_id:
            return []
        retrieved_at = utc_now_iso()
        query = """
            query VariantFreq($variantId: String!) {
              variant: gnomad3_1_genomes(variantId: $variantId) {
                ac an af homozygote_count filters
              }
            }
        """
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.post(self.base_url, json={"query": query, "variables": {"variantId": variant_id}})
                response.raise_for_status()
                payload = response.json()
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        data = (payload or {}).get("data") or {}
        record_data = data.get("variant") or {}
        if not record_data:
            return []
        af = record_data.get("af")
        ac = record_data.get("ac")
        an = record_data.get("an")
        filters = record_data.get("filters") or []
        claim_parts = [f"gnomAD 群体频率：{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or ''}"]
        if isinstance(af, (int, float)):
            tag = "极罕见" if af < 1e-5 else ("罕见" if af < 1e-3 else ("偏常见" if af < 1e-2 else "常见"))
            claim_parts.append(f"总体等位基因频率约 {af:.2e}（{tag}）")
        if ac is not None and an is not None:
            claim_parts.append(f"等位基因计数 {ac}/{an}")
        if filters:
            claim_parts.append(f"过滤标记：{', '.join(str(f) for f in filters)}")
        claim = "；".join(claim_parts) + "。群体频率用于辅助判断变异罕见程度，不单独构成诊断或治疗结论；常见多态通常不支持高外显致病变异假设。"
        return [
            RawEvidenceRecord(
                provider=self.provider_name,
                provider_record_id=f"gnomAD-{variant_id}",
                provider_version="gnomAD GraphQL live",
                raw_response={
                    "provider": self.provider_name,
                    "provider_record_id": f"gnomAD-{variant_id}",
                    "source_title": f"gnomAD variant: {variant_id}",
                    "source_title_zh": f"gnomAD 群体频率：{variant.gene} {variant.protein_hgvs or variant.genomic_hgvs or ''}",
                    "source_url": f"https://gnomad.broadinstitute.org/variant/{variant_id}?dataset=gnomad_r3",
                    "source_version": "gnomAD GraphQL live",
                    "access_status": "metadata_only",
                    "evidence_type": "population frequency",
                    "evidence_level": "L5",
                    "disease": "unknown",
                    "direction": "annotation",
                    "record_status": "live_metadata",
                    "matched_variant": f"{variant.gene} {variant.protein_hgvs or variant.genomic_hgvs or ''}".strip(),
                    "claim": claim,
                    "population": "gnomAD 大规模参考人群（非 DLBCL 患者队列）。",
                    "intervention_and_outcome": "不适用；群体频率不构成治疗证据。",
                    "applicability": "用于变异罕见程度判断与 ACMG BA1/BS1 类频率证据参考。",
                    "limitations": "gnomAD 频率来自参考人群，不能直接等同于疾病人群频率；indel 与嵌合需另行核验。",
                    "submission_conflict": False,
                    "gnomad_af": af if isinstance(af, (int, float)) else None,
                    "gnomad_ac": ac,
                    "gnomad_an": an,
                },
                retrieved_at=retrieved_at,
            )
        ]

    def _to_variant_id(self, genomic_hgvs: Optional[str]) -> Optional[str]:
        if not genomic_hgvs:
            return None
        match = self._SNV_RE.match(genomic_hgvs.strip())
        if not match:
            return None
        chrom = match.group("chrom").upper()
        return f"{chrom}-{match.group('pos')}-{match.group('ref').upper()}-{match.group('alt').upper()}"

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="GNOMAD_QUERY_ERROR",
            provider_version="gnomAD GraphQL live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "GNOMAD_QUERY_ERROR",
                "source_title": "gnomAD query error",
                "source_url": "https://gnomad.broadinstitute.org/",
                "source_version": "gnomAD GraphQL live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "gnomAD 查询失败，不能据此形成群体频率结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class EnsemblVEPProvider:
    """Functional consequence and in-silico predictions from Ensembl VEP REST
    (POST /vep/human/hgvs). Needs a transcript-anchored cDNA HGVS or a genomic HGVS."""

    provider_name = "EnsemblVEP"
    base_url = "https://rest.ensembl.org/vep/human/hgvs"

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        hgvs = self._build_hgvs(variant)
        if not hgvs:
            return []
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.post(
                    self.base_url,
                    headers={"Content-Type": "application/json", "Accept": "application/json"},
                    json={"hgvs_notations": [hgvs]},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        hits = data if isinstance(data, list) else []
        records: list[RawEvidenceRecord] = []
        for hit in hits[:3]:
            raw = self._normalize_hit(hit, variant, hgvs)
            if not raw:
                continue
            records.append(
                RawEvidenceRecord(
                    provider=self.provider_name,
                    provider_record_id=str(raw.get("provider_record_id") or f"VEP-{uuid.uuid4().hex[:8]}"),
                    provider_version="Ensembl VEP REST live",
                    raw_response=raw,
                    retrieved_at=retrieved_at,
                )
            )
        return records

    def _build_hgvs(self, variant: NormalizedVariant) -> Optional[str]:
        if variant.transcript and variant.cdna_hgvs:
            return f"{variant.transcript}:{variant.cdna_hgvs}"
        if variant.cdna_hgvs and ":" in variant.cdna_hgvs:
            return variant.cdna_hgvs
        if variant.genomic_hgvs:
            return re.sub(r"^chr", "", variant.genomic_hgvs, flags=re.IGNORECASE)
        return None

    def _normalize_hit(self, hit: dict[str, Any], variant: NormalizedVariant, hgvs: str) -> Optional[dict[str, Any]]:
        if not isinstance(hit, dict):
            return None
        consequences = hit.get("transcript_consequences") or []
        picked = None
        for cons in consequences:
            if not isinstance(cons, dict):
                continue
            if variant.transcript and str(cons.get("transcript_id", "")).upper() == variant.transcript.split(".")[0].upper():
                picked = cons
                break
            if picked is None:
                picked = cons
        consequence_terms = (picked or {}).get("consequence_terms") or hit.get("most_severe_consequence") or []
        if isinstance(consequence_terms, str):
            consequence_terms = [consequence_terms]
        sift = (picked or {}).get("sift_prediction")
        polyphen = (picked or {}).get("polyphen_prediction")
        exon = (picked or {}).get("exon")
        protein_pos = (picked or {}).get("protein_start")
        amino_acids = (picked or {}).get("amino_acids")
        impact = (picked or {}).get("impact")
        label = f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or hgvs}"
        claim_parts = [f"Ensembl VEP 功能注释：{label}"]
        if consequence_terms:
            claim_parts.append(f"转录本后果：{'、'.join(str(c) for c in consequence_terms[:4])}")
        if impact:
            claim_parts.append(f"影响分级：{impact}")
        if exon:
            claim_parts.append(f"位于外显子 {exon}")
        if protein_pos and amino_acids:
            claim_parts.append(f"蛋白位置 {protein_pos}（{amino_acids}）")
        preds = []
        if sift:
            preds.append(f"SIFT {sift}")
        if polyphen:
            preds.append(f"PolyPhen-2 {polyphen}")
        if preds:
            claim_parts.append("计算预测：" + "；".join(preds))
        claim = "；".join(claim_parts) + "。VEP 后果与预测为计算注释，用于变异解读的辅助参考，不单独构成诊断或治疗结论。"
        return {
            "provider": self.provider_name,
            "provider_record_id": str(hit.get("id") or f"VEP-{hgvs}"),
            "source_title": f"Ensembl VEP annotation: {hgvs}",
            "source_title_zh": f"Ensembl VEP 功能注释：{label}",
            "source_url": "https://rest.ensembl.org/documentation/info/vep_hgvs_post",
            "source_version": "Ensembl VEP REST live",
            "access_status": "metadata_only",
            "evidence_type": "functional consequence / in-silico prediction",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "live_metadata",
            "matched_variant": label,
            "claim": claim,
            "population": "不适用；VEP 为转录本/蛋白层计算注释。",
            "intervention_and_outcome": "不适用；功能预测不构成治疗证据。",
            "applicability": "用于确定变异对蛋白编码的影响与优先级，需结合 ClinVar/CIViC 疾病特异证据。",
            "limitations": "VEP 预测为算法推断，依赖转录本选择，不能替代实验验证与临床判断。",
            "submission_conflict": False,
            "consequence_terms": [str(c) for c in consequence_terms[:6]],
            "sift_prediction": sift,
            "polyphen_prediction": polyphen,
        }

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="VEP_QUERY_ERROR",
            provider_version="Ensembl VEP REST live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "VEP_QUERY_ERROR",
                "source_title": "Ensembl VEP query error",
                "source_url": "https://rest.ensembl.org/",
                "source_version": "Ensembl VEP REST live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "Ensembl VEP 查询失败，不能据此形成功能注释结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class UniProtProvider:
    """Protein function and domain annotation from UniProt REST (free, no key).

    Answers "这个改变会不会破坏蛋白功能" at the protein level: reviewed
    human entry preferred, function comment + domain/feature table surfaced as
    an L5 annotation card. Also reports whether the variant position falls in
    an annotated functional domain (feeds the oncogenicity scorer).
    """

    provider_name = "UniProt"
    base_url = "https://rest.uniprot.org/uniprotkb/search"

    def __init__(self, *, timeout_seconds: float = 12.0) -> None:
        self.timeout_seconds = timeout_seconds

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        gene = (variant.gene or "").strip()
        if not gene:
            return []
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(
                    self.base_url,
                    params={
                        "query": f"gene:{gene} AND organism_id:9606 AND reviewed:true",
                        "fields": "accession,protein_name,gene_names,cc_function,cc_domain,ft_domain,sequence",
                        "format": "json",
                        "size": 1,
                    },
                    headers={"Accept": "application/json"},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        results = (data or {}).get("results") or []
        if not results or not isinstance(results[0], dict):
            return []
        entry = results[0]
        return [
            RawEvidenceRecord(
                provider=self.provider_name,
                provider_record_id=str(entry.get("primaryAccession") or f"UNIPROT-{gene}"),
                provider_version="UniProt REST live",
                raw_response=self._normalize_entry(entry, variant),
                retrieved_at=retrieved_at,
            )
        ]

    def _comments_text(self, entry: dict[str, Any], comment_type: str) -> list[str]:
        texts: list[str] = []
        for comment in entry.get("comments") or []:
            if not isinstance(comment, dict) or comment.get("commentType") != comment_type:
                continue
            for text in comment.get("texts") or []:
                value = text.get("value") if isinstance(text, dict) else text
                if value:
                    texts.append(str(value))
        return texts

    def _in_domain(self, entry: dict[str, Any], variant: NormalizedVariant) -> Optional[bool]:
        position: Optional[int] = None
        if variant.protein_hgvs:
            match = re.match(r"^p\.[A-Z*](\d+)[A-Z*]$", variant.protein_hgvs.strip(), flags=re.IGNORECASE)
            if match:
                position = int(match.group(1))
        if position is None:
            return None
        for feature in entry.get("features") or []:
            if not isinstance(feature, dict):
                continue
            loc = feature.get("location") or {}
            start = (loc.get("start") or {}).get("value")
            end = (loc.get("end") or {}).get("value")
            try:
                if start is not None and end is not None and int(start) <= position <= int(end):
                    return True
            except (TypeError, ValueError):
                continue
        return False

    def _normalize_entry(self, entry: dict[str, Any], variant: NormalizedVariant) -> dict[str, Any]:
        accession = str(entry.get("primaryAccession") or "")
        functions = self._comments_text(entry, "FUNCTION")
        function_zh = "；".join(functions[:2]) if functions else "UniProt 未提供功能注释。"
        domains = self._comments_text(entry, "DOMAIN")
        label = f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or ''}".strip()
        in_domain = self._in_domain(entry, variant)
        claim_parts = [f"UniProt 蛋白注释：{label} 对应条目 {accession}"]
        if functions:
            claim_parts.append(f"功能：{functions[0][:160]}")
        if in_domain is True:
            claim_parts.append("变异位点落在注释功能结构域内，提示可能影响蛋白功能")
        elif in_domain is False:
            claim_parts.append("变异位点未落在已注释功能结构域内")
        claim = "；".join(claim_parts) + "。蛋白注释用于辅助判断变异的功能意义，不单独构成诊断或治疗结论。"
        return {
            "provider": self.provider_name,
            "provider_record_id": accession or f"UNIPROT-{variant.gene}",
            "source_title": f"UniProt entry: {accession}",
            "source_title_zh": f"UniProt 蛋白注释：{variant.gene}（{accession}）",
            "source_url": f"https://rest.uniprot.org/uniprotkb/{accession}.txt" if accession else "https://www.uniprot.org/",
            "source_version": "UniProt REST live",
            "access_status": "metadata_only",
            "evidence_type": "protein function / domain",
            "evidence_level": "L5",
            "disease": "unknown",
            "direction": "annotation",
            "record_status": "live_metadata",
            "matched_variant": label,
            "claim": claim,
            "population": "不适用；UniProt 为蛋白层知识库注释。",
            "intervention_and_outcome": "不适用；蛋白注释不构成治疗证据。",
            "applicability": "用于判断变异是否破坏蛋白功能域，需结合疾病特异性证据。",
            "limitations": "UniProt 注释为知识库整理，不能替代实验验证与临床判断。",
            "submission_conflict": False,
            "uniprot_accession": accession or None,
            "uniprot_function": function_zh,
            "uniprot_domains": domains[:3],
            "in_functional_domain": in_domain,
        }

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="UNIPROT_QUERY_ERROR",
            provider_version="UniProt REST live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "UNIPROT_QUERY_ERROR",
                "source_title": "UniProt query error",
                "source_url": "https://www.uniprot.org/",
                "source_version": "UniProt REST live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "UniProt 查询失败，不能据此形成功能注释结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class OncoKBProvider:
    """Clinical actionability from OncoKB (oncogenicity, hotspot, treatments).

    Requires an OncoKB API token (free registration); set ONCOKB_TOKEN.
    Without a token the provider reports itself as skipped (trace-visible)
    instead of failing, so offline/CI runs stay green. Covers the
    "是否已知致癌、有没有对应靶向药" and cancer-hotspot needs; COSMIC is
    intentionally not integrated (license-gated).
    """

    provider_name = "OncoKB"
    base_url = "https://www.oncokb.org/api/v1"

    def __init__(self, *, timeout_seconds: float = 12.0, token: Optional[str] = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.token = token if token is not None else os.getenv("ONCOKB_TOKEN")

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        if not self.token:
            return []
        alteration = self._alteration(variant)
        if not alteration:
            return []
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(
                    f"{self.base_url}/annotate/mutations/byProteinChange",
                    params={
                        "hugoSymbol": variant.gene,
                        "alteration": alteration,
                        "tumorType": variant.disease,
                    },
                    headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"},
                )
                if response.status_code == 404:
                    return []
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        if not isinstance(data, dict) or not data:
            return []
        return [
            RawEvidenceRecord(
                provider=self.provider_name,
                provider_record_id=f"ONCOKB-{variant.gene}-{alteration}",
                provider_version="OncoKB API live",
                raw_response=self._normalize_annotation(data, variant, alteration),
                retrieved_at=retrieved_at,
            )
        ]

    def _alteration(self, variant: NormalizedVariant) -> Optional[str]:
        if variant.protein_hgvs:
            return re.sub(r"^p\.", "", variant.protein_hgvs.strip())
        return None

    def _normalize_annotation(self, data: dict[str, Any], variant: NormalizedVariant, alteration: str) -> dict[str, Any]:
        oncogenicity = str(data.get("oncogenic") or data.get("oncogenicity") or "unknown")
        hotspot = data.get("hotspot")
        treatments: list[str] = []
        for tx in data.get("treatments") or []:
            if isinstance(tx, dict):
                drugs = ", ".join(str(d.get("drugName") or d.get("name") or "") for d in (tx.get("drugs") or []) if isinstance(d, dict))
                level = tx.get("level") or ""
                if drugs:
                    treatments.append(f"{drugs}（{level}）".strip("（）"))
        label = f"{variant.gene} {variant.protein_hgvs or ''}".strip()
        claim = (
            f"OncoKB 临床注释：{label} 致癌性为 {oncogenicity}；"
            f"{'是癌症热点突变；' if hotspot is True else ''}"
            f"{'相关治疗：' + '；'.join(treatments[:3]) + '。' if treatments else '暂无 OncoKB 收录的对应靶向治疗。'}"
            "OncoKB 注释用于临床可操作性判断，仍需结合指南与适应证。"
        )
        return {
            "provider": self.provider_name,
            "provider_record_id": f"ONCOKB-{variant.gene}-{alteration}",
            "source_title": f"OncoKB annotation: {label}",
            "source_title_zh": f"OncoKB 临床注释：{label}",
            "source_url": "https://www.oncokb.org/",
            "source_version": "OncoKB API live",
            "access_status": "metadata_only",
            "evidence_type": "clinical actionability / oncogenicity",
            "evidence_level": "L3" if oncogenicity.lower() in {"oncogenic", "likely oncogenic"} else "L4",
            "disease": variant.disease,
            "drug": "; ".join(treatments[:3]) or None,
            "direction": "database_record",
            "record_status": "live_metadata",
            "matched_variant": label,
            "claim": claim,
            "population": "OncoKB 知识库汇总，非单个患者队列。",
            "intervention_and_outcome": "需核验 OncoKB 引用的原始治疗证据与适应证。",
            "applicability": "用于判断是否存在对应靶向治疗线索；超出适应证用药需 MDT 与知情同意。",
            "limitations": "OncoKB 注释不能替代指南与适应证核对；无 token 时该库自动跳过。",
            "submission_conflict": False,
            "oncokb_oncogenicity": oncogenicity,
            "oncokb_hotspot": bool(hotspot) if hotspot is not None else None,
            "oncokb_treatments": treatments[:5],
        }

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="ONCOKB_QUERY_ERROR",
            provider_version="OncoKB API live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "ONCOKB_QUERY_ERROR",
                "source_title": "OncoKB query error",
                "source_url": "https://www.oncokb.org/",
                "source_version": "OncoKB API live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "OncoKB 查询失败，不能据此形成可操作性结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class PubMedProvider:
    """Literature lookup via PubMed E-utilities (free, no key).

    Gated: the service only calls this provider for variants whose
    oncogenicity score >= 6 ("好钢用在刀刃上"). Returns abstract-level
    leads (L4, downgraded by SafetyGate); never treatment conclusions.
    """

    provider_name = "PubMed"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(self, *, timeout_seconds: float = 10.0, max_records: int = 3) -> None:
        self.timeout_seconds = timeout_seconds
        self.max_records = max_records

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return []
        site = variant.protein_hgvs or variant.cdna_hgvs or ""
        if not variant.gene or not site:
            return []
        term = f"{variant.gene} {site} {variant.disease}".strip()
        retrieved_at = utc_now_iso()
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                search_resp = client.get(
                    f"{self.base_url}/esearch.fcgi",
                    params={"db": "pubmed", "term": term, "retmode": "json", "retmax": self.max_records, "sort": "relevance"},
                )
                search_resp.raise_for_status()
                ids = search_resp.json().get("esearchresult", {}).get("idlist", [])
                if not ids:
                    return []
                summary_resp = client.get(
                    f"{self.base_url}/esummary.fcgi",
                    params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
                )
                summary_resp.raise_for_status()
                result = summary_resp.json().get("result", {})
        except Exception as exc:
            return [self._error_record(str(exc), retrieved_at)]
        records: list[RawEvidenceRecord] = []
        for uid in result.get("uids", [])[: self.max_records]:
            item = result.get(uid, {})
            if not isinstance(item, dict):
                continue
            records.append(
                RawEvidenceRecord(
                    provider=self.provider_name,
                    provider_record_id=f"PMID{uid}",
                    provider_version="PubMed E-utilities live",
                    raw_response=self._normalize_summary(uid, item, variant),
                    retrieved_at=retrieved_at,
                )
            )
        return records

    def _normalize_summary(self, uid: str, item: dict[str, Any], variant: NormalizedVariant) -> dict[str, Any]:
        title = str(item.get("title") or f"PubMed record {uid}")
        authors = ", ".join(
            a.get("name", "") for a in (item.get("authors") or []) if isinstance(a, dict) and a.get("name")
        )[:200]
        journal = str(item.get("fulljournalname") or item.get("source") or "")
        pubdate = str(item.get("pubdate") or "")
        label = f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or ''}".strip()
        return {
            "provider": self.provider_name,
            "provider_record_id": f"PMID{uid}",
            "source_title": title,
            "source_title_zh": f"文献线索：{label} 相关研究（PMID{uid}）",
            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
            "source_version": "PubMed E-utilities live",
            "publication_or_release_date": pubdate or None,
            "access_status": "abstract_only",
            "evidence_type": "literature",
            "evidence_level": "L4",
            "disease": variant.disease,
            "direction": "literature_lead",
            "record_status": "live_metadata",
            "review_status": "仅摘要，未核验全文",
            "matched_variant": label,
            "claim": f"PubMed 检索到 {label} 在{variant.disease}语境下的相关文献：{title[:160]}"
            f"{'（' + authors + '）' if authors else ''}{'，发表于' + journal if journal else ''}。"
            "该记录仅为文献线索，需核验全文的人群、方法与结论后才能引用。",
            "population": "需核验原文入组人群。",
            "intervention_and_outcome": "需核验原文干预与结局。",
            "applicability": "仅在高积分变异（≥6 分）触发时检索，用于聚焦真正可疑的突变。",
            "limitations": "仅获取摘要元数据，未做全文核验与质量评价；中低质量证据已按规则降级。",
            "submission_conflict": False,
        }

    def _error_record(self, error: str, retrieved_at: str) -> RawEvidenceRecord:
        return RawEvidenceRecord(
            provider=self.provider_name,
            provider_record_id="PUBMED_QUERY_ERROR",
            provider_version="PubMed E-utilities live",
            raw_response={
                "provider": self.provider_name,
                "provider_record_id": "PUBMED_QUERY_ERROR",
                "source_title": "PubMed query error",
                "source_url": "https://pubmed.ncbi.nlm.nih.gov/",
                "source_version": "PubMed E-utilities live",
                "access_status": "not_accessible",
                "evidence_level": "L5",
                "evidence_type": "query_error",
                "disease": "unknown",
                "record_status": "error",
                "claim": "PubMed 查询失败，不能据此形成文献结论。",
                "population": "无法获取。",
                "intervention_and_outcome": "无法获取。",
                "applicability": "不能作为证据使用。",
                "limitations": error,
                "submission_conflict": False,
            },
            retrieved_at=retrieved_at,
        )


class ClinGenAlleleRegistryResolver:
    """Pre-resolver that normalizes any HGVS写法 to a stable ClinGen CA ID and
    canonical genomic coordinate, so p.L265P / c.794T>C / chr3:g... all align to
    the same allele before database lookups."""

    resolver_name = "ClinGen Allele Registry"
    base_url = "https://reg.genome.network/allele"

    def __init__(self, *, timeout_seconds: float = 10.0) -> None:
        self.timeout_seconds = timeout_seconds

    def resolve(self, variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        hgvs = self._pick_hgvs(variant)
        if not hgvs:
            return None
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(
                    self.base_url,
                    params={"hgvs": hgvs},
                    headers={"Accept": "application/json"},
                )
                if response.status_code == 404:
                    return None
                response.raise_for_status()
                data = response.json()
        except Exception:
            # Registry unreachable / auth-gated: do not block downstream lookup.
            return None
        if not isinstance(data, dict):
            return None
        ca_id = str(data.get("id") or data.get("alleleRegistryId") or "").strip()
        if not ca_id:
            return None
        result: dict[str, Any] = {
            "source": self.resolver_name,
            "query": hgvs,
            "ca_id": ca_id,
            "version": data.get("version"),
            "warnings": [f"ClinGen Allele Registry 已将该写法归一为标准等位基因编号 {ca_id}，用于跨库对齐同一变异。"],
        }
        genomic = data.get("genomic") or data.get("locus")
        if isinstance(genomic, str) and re.match(r"^(chr)?[0-9XYM]+:g\.", genomic, re.IGNORECASE):
            result.setdefault("genomic_hgvs", genomic if genomic.lower().startswith("chr") else f"chr{genomic}")
            result.setdefault("genome_build", "GRCh38")
        return result

    def _pick_hgvs(self, variant: NormalizedVariant) -> Optional[str]:
        if variant.transcript and variant.cdna_hgvs:
            return f"{variant.transcript}:{variant.cdna_hgvs}"
        if variant.genomic_hgvs:
            return variant.genomic_hgvs
        if variant.cdna_hgvs and ":" in variant.cdna_hgvs:
            return variant.cdna_hgvs
        return None


class CompositeEvidenceProvider:
    provider_name = "composite"

    def __init__(self, providers: list[EvidenceProvider]) -> None:
        self.providers = providers

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        records: list[RawEvidenceRecord] = []
        for provider in self.providers:
            records.extend(provider.search(variant))
        return records


class _ProviderView:
    def __init__(self, provider: EvidenceProvider, provider_name: str) -> None:
        self.provider = provider
        self.provider_name = provider_name

    def search(self, variant: NormalizedVariant) -> list[RawEvidenceRecord]:
        return [record for record in self.provider.search(variant) if record.provider == self.provider_name]


class VariantResolver(Protocol):
    """Resolves missing variant coordinates (transcript / cDNA HGVS / genomic HGVS / GRCh build)."""

    resolver_name: str

    def resolve(self, variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        """Return resolved fields or None when the variant cannot be mapped."""


MOCK_RESOLUTION: dict[str, dict[str, str]] = {
    "MYD88|P.L265P": {
        "protein_hgvs": "p.L265P",
        "cdna_hgvs": "c.794T>C",
        "transcript": "NM_002468.5",
        "genomic_hgvs": "chr3:g.38181403T>C",
        "genome_build": "GRCh38",
    },
    "CD79B|P.Y196H": {
        "protein_hgvs": "p.Y196H",
        "cdna_hgvs": "c.586T>C",
        "transcript": "NM_001039933.4",
        "genomic_hgvs": "chr17:g.63916223T>C",
        "genome_build": "GRCh38",
    },
    "TP53|P.R248Q": {
        "protein_hgvs": "p.R248Q",
        "cdna_hgvs": "c.743G>A",
        "transcript": "NM_000546.6",
        "genomic_hgvs": "chr17:g.7674222G>A",
        "genome_build": "GRCh38",
    },
}


class MockVariantResolver:
    """Deterministic resolver backed by MOCK_RESOLUTION; used by mock / fallback paths."""

    resolver_name = "mock"

    def resolve(self, variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        candidates: list[str] = [f"{variant.gene}|{(variant.protein_hgvs or '').upper()}"]
        if variant.unresolved_position and variant.gene == "TP53" and variant.unresolved_position.upper().startswith("R248"):
            candidates.append("TP53|P.R248Q")
        if variant.protein_hgvs:
            for key, fields in MOCK_RESOLUTION.items():
                if (
                    key.split("|", 1)[0] == variant.gene.upper()
                    and (fields.get("protein_hgvs") or "").upper() == variant.protein_hgvs.upper()
                ):
                    candidates.append(key)
        if not variant.protein_hgvs and variant.cdna_hgvs:
            compact_cdna = variant.cdna_hgvs.upper().replace(" ", "")
            for key, fields in MOCK_RESOLUTION.items():
                if (
                    key.split("|", 1)[0] == variant.gene.upper()
                    and (fields.get("cdna_hgvs") or "").upper().replace(" ", "") == compact_cdna
                ):
                    candidates.append(key)
        for key in candidates:
            fields = MOCK_RESOLUTION.get(key)
            if fields is None:
                continue
            result = dict(fields)
            result["source"] = self.resolver_name
            result["query"] = variant.raw_input
            result["warnings"] = ["本地解析器补充了转录本/核酸 HGVS/基因组坐标，坐标仅供流程演示，正式解读前请核对参考基因组版本与检测报告。"]
            return result
        return None


class MyVariantResolver:
    """Live resolver via the MyVariant.info ``/query`` endpoint (GRCh37 coordinates)."""

    resolver_name = "MyVariant.info"
    base_url = "https://myvariant.info/v1"

    def __init__(self, *, timeout_seconds: float = 10.0) -> None:
        self.timeout_seconds = timeout_seconds

    def resolve(self, variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        query = myvariant_fielded_query(variant)
        if not query:
            return None
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(
                    f"{self.base_url}/query",
                    params={"q": query, "species": "human", "size": 3},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            return {
                "source": self.resolver_name,
                "query": query,
                "warnings": [f"在线坐标解析失败：{type(exc).__name__}: {exc}"],
                "error": str(exc),
            }
        if isinstance(data, dict) and not data.get("hits"):
            return None
        for hit in _extract_myvariant_hits(data):
            resolved = self._resolution_from_hit(hit, variant)
            if resolved:
                resolved["source"] = self.resolver_name
                resolved["query"] = query
                resolved.setdefault("genome_build", "GRCh37")
                resolved["warnings"] = ["在线解析器补充了转录本/核酸 HGVS/基因组坐标；MyVariant.info 默认提供 GRCh37 坐标，如需 GRCh38 请核对后再使用。"]
                return resolved
        return None

    def _build_query(self, variant: NormalizedVariant) -> Optional[str]:
        if variant.protein_hgvs:
            return f"{variant.gene}:{variant.protein_hgvs}"
        if variant.cdna_hgvs:
            return f"{variant.gene}:{variant.cdna_hgvs}"
        return None

    def _resolution_from_hit(self, hit: dict[str, Any], variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        result: dict[str, Any] = {}
        # /query hits carry the GRCh37 genomic coordinate as _id (e.g. chr3:g.38182641T>C).
        hit_id = str(hit.get("_id") or "")
        if re.match(r"^chr[^:]+:g\.", hit_id, re.IGNORECASE):
            result.setdefault("genomic_hgvs", hit_id)
        raw = hit.get("hgvs")
        if isinstance(raw, str):
            entries = [raw]
        elif isinstance(raw, dict):
            entries = [str(value) for value in raw.values()]
        elif isinstance(raw, list):
            entries = [str(value) for value in raw]
        else:
            entries = []
        for entry in entries:
            entry = str(entry or "")
            if re.match(r"^chr[^:]+:g\.", entry, re.IGNORECASE):
                result.setdefault("genomic_hgvs", entry)
            cdna = re.search(r"\b(NM_\d+(?:\.\d+)?):(c\.[A-Za-z0-9>_delinsdup*]+)", entry, re.IGNORECASE)
            if cdna:
                result.setdefault("transcript", cdna.group(1).upper())
                result.setdefault("cdna_hgvs", cdna.group(2))
        if not result.get("genomic_hgvs"):
            vcf = hit.get("vcf")
            if isinstance(vcf, dict) and all(vcf.get(key) for key in ("chrom", "pos", "ref", "alt")):
                result["genomic_hgvs"] = f"chr{vcf['chrom']}:g.{vcf['pos']}{vcf['ref']}>{vcf['alt']}"
        return result or None


class CompositeVariantResolver:
    """Tries resolvers in order; used by hybrid mode (live first, mock as fallback)."""

    resolver_name = "composite"

    def __init__(self, resolvers: list[VariantResolver]) -> None:
        self.resolvers = resolvers

    def resolve(self, variant: NormalizedVariant) -> Optional[dict[str, Any]]:
        for resolver in self.resolvers:
            try:
                result = resolver.resolve(variant)
            except Exception:
                result = None
            if result:
                result.setdefault("source", resolver.resolver_name)
                return result
        return None


class MolecularEvidenceAgent:
    """Deterministic agent that enriches variants then executes every required molecular database tool."""

    REQUIRED_PROVIDERS = ("ClinVar", "CIViC", "MyVariant", "gnomAD", "EnsemblVEP")

    def __init__(
        self,
        *,
        provider_mode: str = "live",
        providers: Optional[list[EvidenceProvider]] = None,
        resolver: Optional[VariantResolver] = None,
    ) -> None:
        self.provider_mode = provider_mode
        self.providers = providers or [ClinVarProvider(), CivicProvider()]
        self.resolver = resolver
        self.required_providers = self.REQUIRED_PROVIDERS

    def run(
        self, variants: list[NormalizedVariant]
    ) -> tuple[list[RawEvidenceRecord], list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
        trace: list[dict[str, Any]] = [{
            "step": "plan",
            "required_providers": list(self.required_providers),
            "variant_count": len(variants),
            "policy": "all_required_providers_must_be_queried",
            "execution": "parallel",
            "resolve_missing_coordinates": self.resolver is not None,
        }]
        status = {
            name: {
                "required": True,
                "queried": False,
                "query_count": 0,
                "record_count": 0,
                "error_count": 0,
                "state": "pending",
            }
            for name in self.required_providers
        }
        resolver_status: dict[str, Any] = {
            "enabled": self.resolver is not None,
            "resolver": self.resolver.resolver_name if self.resolver is not None else None,
            "queried": False,
            "attempted_count": 0,
            "resolved_count": 0,
            "unresolved_count": 0,
            "state": "disabled" if self.resolver is None else "pending",
        }
        provider_names = {provider.provider_name for provider in self.providers}
        missing_tools = [name for name in self.required_providers if name not in provider_names]
        if missing_tools:
            raise RuntimeError(f"required molecular provider tools are not configured: {', '.join(missing_tools)}")

        validator = MappingValidator()
        if self.resolver is not None:
            for variant in variants:
                if not self._needs_enrichment(variant):
                    continue
                resolver_status["queried"] = True
                resolver_status["attempted_count"] += 1
                resolved = self.resolver.resolve(variant)
                if resolved:
                    self._apply_resolution(variant, resolved)
                    validator.validate(variant)
                    resolver_status["resolved_count"] += 1
                    trace.append({
                        "step": "resolve_variant",
                        "resolver": self.resolver.resolver_name,
                        "variant_id": variant.variant_id,
                        "variant": self._variant_label(variant),
                        "status": "resolved",
                        "mapping_status": variant.mapping_status,
                        "resolved_fields": variant.enrichment.get("resolved_fields", {}),
                    })
                else:
                    resolver_status["unresolved_count"] += 1
                    trace.append({
                        "step": "resolve_variant",
                        "resolver": self.resolver.resolver_name,
                        "variant_id": variant.variant_id,
                        "variant": self._variant_label(variant),
                        "status": "unresolved",
                        "mapping_status": variant.mapping_status,
                    })
            if resolver_status["queried"]:
                resolver_status["state"] = "resolved" if resolver_status["resolved_count"] else "unresolved"

        tasks = [(variant, provider) for variant in variants for provider in self.providers]
        outcomes: list[tuple[NormalizedVariant, EvidenceProvider, list[RawEvidenceRecord], Optional[str]]] = []
        if tasks:
            with ThreadPoolExecutor(max_workers=min(8, len(tasks))) as executor:
                futures = {
                    executor.submit(provider.search, variant): (variant, provider)
                    for variant, provider in tasks
                }
                for future in as_completed(futures):
                    variant, provider = futures[future]
                    try:
                        provider_records = future.result()
                        outcomes.append((variant, provider, provider_records, None))
                    except Exception as exc:
                        outcomes.append((variant, provider, [], f"{type(exc).__name__}: {exc}"))

        records: list[RawEvidenceRecord] = []
        seen_records: set[tuple[str, str]] = set()
        outcomes.sort(key=lambda item: (item[0].variant_id, item[1].provider_name))
        for variant, provider, provider_records, exception_text in outcomes:
            provider_name = provider.provider_name
            provider_status = status.setdefault(provider_name, {
                "required": provider_name in self.required_providers,
                "queried": False,
                "query_count": 0,
                "record_count": 0,
                "error_count": 0,
                "state": "pending",
            })
            provider_status["queried"] = True
            provider_status["query_count"] += 1
            error_count = 1 if exception_text else 0
            usable_count = 0
            duplicate_count = 0
            for record in provider_records:
                record.raw_response.setdefault("variant_id", variant.variant_id)
                is_error = self._is_error_record(record)
                error_count += int(is_error)
                if is_error:
                    records.append(record)
                    continue
                record_key = (record.provider, record.provider_record_id)
                if record_key in seen_records:
                    duplicate_count += 1
                    continue
                seen_records.add(record_key)
                records.append(record)
                usable_count += 1
            provider_status["record_count"] += usable_count
            provider_status["error_count"] += error_count
            trace.append({
                "step": "query_provider",
                "provider": provider_name,
                "variant_id": variant.variant_id,
                "variant": self._variant_label(variant),
                "queried": True,
                "record_count": usable_count,
                "duplicate_count": duplicate_count,
                "error_count": error_count,
                "error": exception_text,
            })

        for provider_name, provider_status in status.items():
            expected_queries = len(variants) if provider_status["required"] else 0
            if provider_status["query_count"] < expected_queries:
                provider_status["state"] = "incomplete"
            elif provider_status["error_count"]:
                provider_status["state"] = "degraded"
            elif provider_status["record_count"] == 0:
                provider_status["state"] = "no_evidence"
            else:
                provider_status["state"] = "success"

        incomplete = [name for name in self.required_providers if status[name]["state"] == "incomplete"]
        if incomplete:
            raise RuntimeError(f"required molecular providers were not fully queried: {', '.join(incomplete)}")
        degraded = any(status[name]["state"] == "degraded" for name in self.required_providers)
        trace.append({
            "step": "complete",
            "required_providers_queried": True,
            "completion_state": "degraded" if degraded else "complete",
            "resolver": resolver_status,
            "providers": status,
        })
        return records, trace, status, resolver_status

    def run_streaming(  # type: ignore[no-redef]
        self,
        variants: list[NormalizedVariant],
        *,
        question: Optional[str] = None,
        trace: Optional[list[dict[str, Any]]] = None,
    ):  # -> Generator[dict, None, tuple]
        from typing import Generator as _Generator  # local to avoid top-level churn

        trace = trace if trace is not None else []
        trace.append({
            "step": "plan",
            "required_providers": list(self.required_providers),
            "variant_count": len(variants),
            "policy": "all_required_providers_must_be_queried",
            "execution": "parallel",
            "resolve_missing_coordinates": self.resolver is not None,
            "agent": "deterministic",
        })
        yield {"type": "status", "stage": "planning", "label": "准备检索分子证据…", "detail": {"variant_count": len(variants)}}

        status: dict[str, dict[str, Any]] = {
            name: {"required": True, "queried": False, "query_count": 0, "record_count": 0, "error_count": 0, "state": "pending"}
            for name in self.required_providers
        }
        resolver_status: dict[str, Any] = {
            "enabled": self.resolver is not None,
            "resolver": self.resolver.resolver_name if self.resolver is not None else None,
            "queried": False,
            "attempted_count": 0,
            "resolved_count": 0,
            "unresolved_count": 0,
            "state": "disabled" if self.resolver is None else "pending",
            "mode": "deterministic",
        }
        validator = MappingValidator()
        if self.resolver is not None:
            for variant in variants:
                if not self._needs_enrichment(variant):
                    continue
                yield {"type": "status", "stage": "molecular_tool", "label": f"补全坐标：{variant.gene} {variant.protein_hgvs or ''}", "detail": {"tool": "resolve_variant_coordinates", "variant_id": variant.variant_id}}
                resolver_status["queried"] = True
                resolver_status["attempted_count"] += 1
                resolved = self.resolver.resolve(variant)
                if resolved:
                    self._apply_resolution(variant, resolved)
                    validator.validate(variant)
                    resolver_status["resolved_count"] += 1
                    entry = {"step": "resolve_variant", "resolver": self.resolver.resolver_name, "variant_id": variant.variant_id, "variant": self._variant_label(variant), "status": "resolved", "mapping_status": variant.mapping_status, "resolved_fields": variant.enrichment.get("resolved_fields", {})}
                    trace.append(entry)
                    yield {"type": "tool_result", "tool": "resolve_variant_coordinates", "arguments": {"variant_id": variant.variant_id}, "result": entry, "stage": "resolve"}
                else:
                    resolver_status["unresolved_count"] += 1
                    entry = {"step": "resolve_variant", "resolver": self.resolver.resolver_name, "variant_id": variant.variant_id, "variant": self._variant_label(variant), "status": "unresolved", "mapping_status": variant.mapping_status}
                    trace.append(entry)
                    yield {"type": "tool_result", "tool": "resolve_variant_coordinates", "arguments": {"variant_id": variant.variant_id}, "result": entry, "stage": "resolve"}
            if resolver_status["queried"]:
                resolver_status["state"] = "resolved" if resolver_status["resolved_count"] else "unresolved"

        tasks = [(variant, provider) for variant in variants for provider in self.providers]
        records: list[RawEvidenceRecord] = []
        seen_records: set[tuple[str, str]] = set()
        if tasks:
            for variant, provider in tasks:
                yield {"type": "status", "stage": "molecular_tool", "label": f"查询 {provider.provider_name}：{variant.gene}", "detail": {"tool": f"search_{provider.provider_name.lower()}", "variant_id": variant.variant_id, "provider": provider.provider_name}}
            # still execute in parallel for speed, but stream results as they arrive
            outcomes: list[tuple[NormalizedVariant, Any, list[RawEvidenceRecord], Optional[str]]] = []
            with ThreadPoolExecutor(max_workers=min(8, len(tasks))) as executor:
                futures = {executor.submit(provider.search, variant): (variant, provider) for variant, provider in tasks}
                for future in as_completed(futures):
                    variant, provider = futures[future]
                    try:
                        recs = future.result()
                        outcomes.append((variant, provider, recs, None))
                    except Exception as exc:
                        outcomes.append((variant, provider, [], f"{type(exc).__name__}: {exc}"))
            outcomes.sort(key=lambda x: (x[0].variant_id, x[1].provider_name))
            for variant, provider, provider_records, exception_text in outcomes:
                provider_name = provider.provider_name
                st = status.setdefault(provider_name, {"required": provider_name in self.required_providers, "queried": False, "query_count": 0, "record_count": 0, "error_count": 0, "state": "pending"})
                st["queried"] = True
                st["query_count"] += 1
                error_count = 1 if exception_text else 0
                usable_count = 0
                duplicate_count = 0
                for record in provider_records:
                    record.raw_response.setdefault("variant_id", variant.variant_id)
                    is_error = self._is_error_record(record)
                    error_count += int(is_error)
                    if is_error:
                        records.append(record)
                        continue
                    key = (record.provider, record.provider_record_id)
                    if key in seen_records:
                        duplicate_count += 1
                        continue
                    seen_records.add(key)
                    records.append(record)
                    usable_count += 1
                st["record_count"] += usable_count
                st["error_count"] += error_count
                entry = {"step": "query_provider", "provider": provider_name, "variant_id": variant.variant_id, "variant": self._variant_label(variant), "queried": True, "record_count": usable_count, "duplicate_count": duplicate_count, "error_count": error_count, "error": exception_text}
                trace.append(entry)
                yield {"type": "tool_result", "tool": f"search_{provider_name.lower()}", "arguments": {"variant_id": variant.variant_id}, "result": entry, "stage": "search"}

        for provider_name, st in status.items():
            expected = len(variants) if st["required"] else 0
            if st["query_count"] < expected:
                st["state"] = "incomplete"
            elif st["error_count"]:
                st["state"] = "degraded"
            elif st["record_count"] == 0:
                st["state"] = "no_evidence"
            else:
                st["state"] = "success"
        incomplete = [n for n in self.required_providers if status[n]["state"] == "incomplete"]
        if incomplete:
            raise RuntimeError(f"required molecular providers were not fully queried: {', '.join(incomplete)}")
        degraded = any(status[n]["state"] == "degraded" for n in self.required_providers)
        trace.append({"step": "complete", "required_providers_queried": True, "completion_state": "degraded" if degraded else "complete", "resolver": resolver_status, "providers": status, "agent": "deterministic"})
        yield {"type": "status", "stage": "complete", "label": "检索完成，生成证据卡片中…", "detail": {"record_count": len(records)}}
        return records, trace, status, resolver_status  # type: ignore[return-value]

    def _needs_enrichment(self, variant: NormalizedVariant) -> bool:
        """A variant needs coordinate resolution when it is missing resolvable fields.

        Truly insufficient inputs (no protein / cDNA at all) are left untouched:
        there is nothing for a resolver to look up.
        """
        if not variant.gene:
            return False
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return bool(variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position)
        if variant.mapping_status == "protein_level_only":
            return True
        return variant.mapping_status == "unique" and not variant.genomic_hgvs

    def _apply_resolution(self, variant: NormalizedVariant, resolved: dict[str, Any]) -> None:
        for field in ("protein_hgvs", "cdna_hgvs", "genomic_hgvs", "genome_build", "transcript"):
            value = resolved.get(field)
            if value:
                setattr(variant, field, str(value))
        resolved_fields = {
            field: getattr(variant, field)
            for field in ("protein_hgvs", "cdna_hgvs", "genomic_hgvs", "genome_build", "transcript")
            if getattr(variant, field)
        }
        enrichment_extra: dict[str, Any] = {}
        if resolved.get("ca_id"):
            resolved_fields["ca_id"] = str(resolved.get("ca_id"))
            enrichment_extra["ca_id"] = str(resolved.get("ca_id"))
            if resolved.get("version"):
                enrichment_extra["ca_version"] = resolved.get("version")
        variant.enrichment = {
            "source": resolved.get("source") or (self.resolver.resolver_name if self.resolver else "unknown"),
            "query": resolved.get("query") or variant.raw_input,
            "resolved_fields": resolved_fields,
            "warnings": resolved.get("warnings") or [],
            **enrichment_extra,
        }

    def _is_error_record(self, record: RawEvidenceRecord) -> bool:
        return (
            record.provider_record_id.endswith("_QUERY_ERROR")
            or str(record.raw_response.get("record_status") or "").lower() == "error"
            or str(record.raw_response.get("evidence_type") or "").lower() == "query_error"
        )

    def _variant_label(self, variant: NormalizedVariant) -> str:
        return " ".join(item for item in [
            variant.gene,
            variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or variant.unresolved_position,
        ] if item)


class DiseaseMatcher:
    def match(self, evidence_disease: Optional[str], current_disease: str) -> str:
        evidence = self._normalize_text(evidence_disease)
        current = self._normalize_text(current_disease)
        if current in DLBCL_DIRECT_TERMS or current == "dlbcl":
            if self._is_dlbcl(evidence):
                return "DLBCL直接证据"
            if self._is_lbcl(evidence):
                return "LBCL近似证据"
            if self._is_lymphoma(evidence):
                return "其他淋巴瘤外推"
            if evidence and evidence != "unknown":
                return "其他肿瘤外推"
            return "未知"
        if current in LBCL_NEAR_TERMS or current == "lbcl":
            if self._is_dlbcl(evidence) or self._is_lbcl(evidence):
                return "LBCL近似证据"
            if self._is_lymphoma(evidence):
                return "其他淋巴瘤外推"
            return "其他肿瘤外推" if evidence else "未知"
        return "未知"

    def _normalize_text(self, value: Optional[str]) -> str:
        return re.sub(r"\s+", " ", str(value or "").strip().lower())

    def _is_dlbcl(self, evidence: str) -> bool:
        return evidence in DLBCL_DIRECT_TERMS or "diffuse large b" in evidence or "dlbcl" in evidence

    def _is_lbcl(self, evidence: str) -> bool:
        return evidence in LBCL_NEAR_TERMS or "large b-cell" in evidence or "large b cell" in evidence

    def _is_lymphoma(self, evidence: str) -> bool:
        return any(term in evidence for term in LYMPHOMA_TERMS)


LOCALIZED_TERMS = {
    "accepted": "已接受",
    "submitted": "已提交，尚待审核",
    "supported": "有证据支持",
    "verified": "已核验",
    "curated": "已人工整理",
    "mock_accepted": "本地示例",
    "live_metadata": "在线元数据",
    "metadata_only": "仅元数据",
    "abstract_only": "仅摘要",
    "not_accessible": "无法访问",
    "unknown": "未知",
    "supports": "支持",
    "does_not_support": "不支持",
    "database_record": "数据库记录",
    "predictive": "预测性",
    "diagnostic": "诊断性",
    "prognostic": "预后性",
    "oncogenic": "致癌性",
    "functional": "功能性",
    "biological": "生物学",
    "germline pathogenicity": "胚系致病性",
    "somatic oncogenicity": "体细胞致癌性",
    "somatic clinical impact": "体细胞临床影响",
    "pathogenic": "致病",
    "likely pathogenic": "可能致病",
    "oncogenicity": "致癌性",
    "clinical impact": "临床影响",
    "germline": "胚系",
}

DISEASE_TRANSLATIONS = {
    "Diffuse Large B-cell Lymphoma": "弥漫性大B细胞淋巴瘤",
    "Lymphoplasmacytic Lymphoma": "淋巴浆细胞淋巴瘤",
    "Chronic Lymphocytic Leukemia": "慢性淋巴细胞白血病",
    "Li-Fraumeni syndrome": "李-佛美尼综合征",
    "Neoplasm": "肿瘤",
    "Adenocarcinoma of the large intestine": "大肠腺癌",
    "Nasopharyngeal carcinoma": "鼻咽癌",
    "Embryonal rhabdomyosarcoma": "胚胎性横纹肌肉瘤",
    "Diffuse midline glioma, H3 K27M-mutant": "弥漫性中线胶质瘤，H3 K27M突变型",
    "Medulloblastoma WNT activated": "WNT激活型髓母细胞瘤",
    "Embryonal tumor with multilayered rosettes": "多层菊形团胚胎性肿瘤",
}


def localize_term(value: Any) -> Any:
    if value is None:
        return None
    text = str(value)
    lowered = text.lower()
    if lowered in LOCALIZED_TERMS:
        return LOCALIZED_TERMS[lowered]
    parts = re.split(r"(\s*/\s*|\s*;\s*)", text)
    translated = [LOCALIZED_TERMS.get(part.strip().lower(), DISEASE_TRANSLATIONS.get(part.strip(), part)) if not re.fullmatch(r"\s*/\s*|\s*;\s*", part) else part for part in parts]
    return "".join(translated)


def localize_disease(value: Any) -> Any:
    if value is None:
        return None
    text = str(value)
    for english, chinese in DISEASE_TRANSLATIONS.items():
        text = text.replace(english, chinese)
    return text


class EvidenceCardBuilder:
    def __init__(self) -> None:
        self.disease_matcher = DiseaseMatcher()

    def build(self, record: RawEvidenceRecord, variant: NormalizedVariant) -> EvidenceCard:
        raw = record.raw_response
        conflict = EvidenceConflict(
            has_conflict=bool(raw.get("submission_conflict", False)),
            conflict_type="database_submission_conflict" if raw.get("submission_conflict") else None,
            description="数据库提交方存在冲突。" if raw.get("submission_conflict") else None,
            resolution="未解决，降低结论强度。" if raw.get("submission_conflict") else None,
        )
        source_id_prefix = "ClinVar" if record.provider.lower() == "clinvar" else record.provider
        disease_match = self.disease_matcher.match(raw.get("disease"), variant.disease)
        evidence_level = str(raw.get("evidence_level") or "L5")
        evidence_level = self._normalize_internal_level(evidence_level, disease_match, str(raw.get("record_status") or ""))
        safety_flags = self._initial_safety_flags(raw, disease_match, evidence_level)
        frameworks = self._map_framework_labels(
            provider=record.provider,
            evidence_level=evidence_level,
            evidence_type=str(raw.get("evidence_type") or ""),
            disease_match=disease_match,
            raw=raw,
        )
        return EvidenceCard(
            evidence_id=f"ev_{uuid.uuid4().hex[:12]}",
            claim=str(raw.get("claim") or "该数据库记录提供变异解释线索，但需要结合疾病匹配和证据等级判断。"),
            source_type="database",
            source_title=str(raw.get("source_title_zh") or raw.get("source_title") or f"{record.provider} 记录 {record.provider_record_id}"),
            source_id=f"{source_id_prefix}:{record.provider_record_id}",
            source_url=str(raw.get("source_url") or ""),
            publication_or_release_date=raw.get("publication_or_release_date"),
            source_version=raw.get("source_version") or record.provider_version,
            access_status=str(raw.get("access_status") or "metadata_only"),
            evidence_level=evidence_level,
            disease_match=disease_match,
            population=str(raw.get("population") or "数据库记录未提供完整入组人群。"),
            intervention_and_outcome=str(raw.get("intervention_and_outcome") or "未提供干预、比较和结局详情。"),
            applicability=str(raw.get("applicability") or "需结合当前问题、肿瘤类型和临床上下文判断。"),
            limitations=str(raw.get("limitations") or "数据库记录不能替代全文核验和医生判断。"),
            conflict=conflict,
            retrieved_at=record.retrieved_at,
            provider=record.provider,
            variant_id=variant.variant_id,
            evidence_type=raw.get("evidence_type"),
            direction=raw.get("direction"),
            disease=localize_disease(raw.get("disease")),
            drug=raw.get("drug"),
            record_status=raw.get("record_status"),
            review_status=raw.get("review_status"),
            star_rating=str(raw.get("star_rating")) if raw.get("star_rating") is not None else None,
            matched_variant=raw.get("matched_variant") or f"{variant.gene} {variant.protein_hgvs or variant.cdna_hgvs or variant.unresolved_position or ''}".strip(),
            original_claim=raw.get("original_claim"),
            safety_flags=safety_flags,
            amp_tier=frameworks.get("amp_tier"),
            escat_level=frameworks.get("escat_level"),
            acmg_class=frameworks.get("acmg_class"),
            framework_note=frameworks.get("framework_note"),
        )

    def _map_framework_labels(
        self,
        *,
        provider: str,
        evidence_level: str,
        evidence_type: str,
        disease_match: str,
        raw: dict[str, Any],
    ) -> dict[str, Optional[str]]:
        """Map internal L1–L5 onto AMP/ASCO/CAP, ESCAT, and ACMG where applicable.

        ACMG/AMP 2015 applies to *germline pathogenicity*, not therapy papers.
        Somatic clinical significance uses AMP/ASCO/CAP Tier I–IV and ESMO ESCAT.
        """
        level = (evidence_level or "L5").upper()
        etype = (evidence_type or "").lower()
        provider_l = (provider or "").lower()

        # Internal L → AMP Tier (somatic clinical significance)
        amp_map = {"L1": "I", "L2": "I/II", "L3": "II", "L4": "III", "L5": "IV"}
        amp_tier = amp_map.get(level, "IV")

        # ESCAT actionability (therapy-oriented); prognostic/diagnostic stay descriptive.
        if any(k in etype for k in ("predictive", "therapeutic", "therapy")):
            escat_map = {"L1": "I-A", "L2": "I-B", "L3": "II-B", "L4": "III-A", "L5": "V"}
            escat_level = escat_map.get(level, "V")
        elif "prognostic" in etype:
            escat_level = "IV" if level in {"L1", "L2", "L3"} else "V"
        else:
            escat_level = None

        acmg_class = None
        note_parts = [
            "内部等级 L1–L5 为产品统一尺度",
            "体细胞临床意义对齐 AMP/ASCO/CAP 2017 Tier",
        ]
        if escat_level:
            note_parts.append("可靶向/预测性证据同时标注 ESMO ESCAT")

        # ClinVar germline pathogenicity → ACMG class labels
        if provider_l == "clinvar" and "germline" in etype:
            text = " ".join(
                str(v)
                for v in [
                    raw.get("germline_classification"),
                    raw.get("classification"),
                    raw.get("claim"),
                ]
                if v
            ).lower()
            if "likely pathogenic" in text:
                acmg_class = "LP"
            elif re.search(r"(?<!likely )\bpathogenic\b", text):
                acmg_class = "P"
            elif "likely benign" in text:
                acmg_class = "LB"
            elif re.search(r"(?<!likely )\bbenign\b", text):
                acmg_class = "B"
            elif "uncertain" in text or "vus" in text or "conflicting" in text:
                acmg_class = "VUS"
            if acmg_class:
                note_parts.append("ClinVar 胚系致病性对齐 ACMG/AMP 2015 五类")
            else:
                note_parts.append("ClinVar 记录未解析出明确 ACMG 分类")

        if disease_match not in {"DLBCL直接证据", "LBCL近似证据"}:
            note_parts.append("非 DLBCL 直接证据，框架标签仅供参考")

        return {
            "amp_tier": f"Tier {amp_tier}",
            "escat_level": escat_level,
            "acmg_class": acmg_class,
            "framework_note": "；".join(note_parts) + "。",
        }

    def _normalize_internal_level(self, level: str, disease_match: str, record_status: str) -> str:
        level = (level or "L5").upper()
        status = (record_status or "").lower()
        if disease_match == "DLBCL直接证据" and status in {"accepted", "supported", "verified", "curated", "mock_accepted", "live_metadata"}:
            if level in {"L1", "L2"}:
                return level
            if level in {"L3", "L4", "L5"}:
                return "L3"
        if disease_match == "LBCL近似证据" and status in {"accepted", "supported", "verified", "curated", "mock_accepted", "live_metadata"}:
            if level in {"L1", "L2", "L3"}:
                return "L3"
        if disease_match in {"其他淋巴瘤外推", "其他血液肿瘤外推"}:
            return "L4"
        if disease_match == "其他肿瘤外推":
            return "L5"
        return level if level in {"L1", "L2", "L3", "L4", "L5"} else "L5"

    def _initial_safety_flags(self, raw: dict[str, Any], disease_match: str, evidence_level: str) -> list[str]:
        flags: list[str] = []
        if raw.get("access_status") in {"abstract_only", "metadata_only", "conference_abstract", "preprint", "not_accessible"}:
            flags.append("证据仅为摘要或数据库元数据。")
        if disease_match not in {"DLBCL直接证据", "LBCL近似证据"}:
            flags.append("该证据并非 DLBCL 直接证据。")
        if evidence_level in {"L4", "L5"}:
            flags.append("证据等级较低，应视为线索。")
        if raw.get("record_status") and str(raw.get("record_status")).lower() not in {"accepted", "supported", "verified", "curated", "mock_accepted", "live_metadata"}:
            flags.append("记录状态未达到接受阈值。")
        return flags


class SafetyGate:
    def evaluate_variant(self, variant: NormalizedVariant) -> SafetyGateResult:
        if variant.mapping_status in {"ambiguous", "insufficient", "conflicting"}:
            return SafetyGateResult(
                evidence_id=None,
                decision="ask_for_confirmation",
                allowed_claim_strength="no_definitive_variant_claim",
                required_warnings=[
                    "您提供的变异写法目前无法唯一锁定一个变异（可能缺少转录本、参考基因组版本或标准 HGVS）。请对照基因检测报告，补充如 NM_xxx:c.xxx 或 chr:g.xxx 的标准写法，系统才能准确检索对应的证据。"
                ],
                blocked_outputs=["diagnosis", "patient_level_treatment_plan", "individual_prognosis_prediction"],
                reasons=variant.warnings or [
                    "变异信息不足或写法存在歧义，暂时无法锁定唯一变异位点，需要医生补充/确认后继续。"
                ],
            )
        return SafetyGateResult(
            evidence_id=None,
            decision="allow",
            allowed_claim_strength="variant_level_evidence_lookup",
            required_warnings=variant.warnings,
            blocked_outputs=["patient_level_treatment_plan", "individual_prognosis_prediction"],
            reasons=[],
        )

    def evaluate_card(self, card: EvidenceCard) -> SafetyGateResult:
        warnings: list[str] = []
        blocked = ["drug_dose", "patient_level_treatment_plan", "individual_prognosis_prediction"]
        reasons: list[str] = []
        decision: EvidenceDecision = "allow"
        strength = "evidence_supported_contextual_claim"
        if card.access_status in {"abstract_only", "metadata_only", "conference_abstract", "preprint", "not_accessible"}:
            decision = "downgrade"
            strength = "literature_lead_or_database_signal_only"
            warnings.append("本次只获取到数据库条目（摘要/元数据），尚未核对原始研究全文，无法确认研究人群、入组标准、治疗方案与疗效结局。该证据只能作为线索参考，暂不建议据此单独改变临床决策。")
            reasons.append("证据完整性不足：仅获得摘要或数据库元数据，未核验原文全文。")
        if card.disease_match not in {"DLBCL直接证据", "LBCL近似证据"}:
            decision = "downgrade"
            strength = "extrapolation_only"
            warnings.append("该证据来自其他疾病（非 DLBCL 直接研究）。不同肿瘤的分子机制与疗效证据不能直接套用，跨病种结论只能作参考，需结合 DLBCL 的直接研究。")
            reasons.append(f"证据疾病与当前疾病不直接匹配（{card.disease_match}），跨病种外推需谨慎。")
        if card.conflict.has_conflict:
            decision = "downgrade"
            strength = "conflicted_evidence"
            warnings.append("不同来源/提交方对该条目的临床意义存在分歧，结论尚不确定，解读时需保守。")
            reasons.append(card.conflict.description or "数据库提交方之间存在分歧（冲突），无法给出单一确定结论。")
        if "oncogenicity" in (card.evidence_type or "").lower():
            warnings.append("体细胞致癌性只说明该变异可能参与肿瘤发生，不等于有对应的可用靶向药，不能据此推断治疗方案。")
            blocked.append("infer_targetability_from_oncogenicity")
        if card.record_status and str(card.record_status).lower() not in {"accepted", "supported", "verified", "curated", "mock_accepted", "live_metadata"}:
            decision = "downgrade"
            strength = "unaccepted_or_uncertain_record"
            if card.provider.lower() == "civic" and str(card.record_status).lower() == "submitted":
                warnings.append("该条 CIViC 记录仍处于提交待审核状态，尚未经过编辑审核，只能作为待审核线索，不能作为确定结论或治疗依据。")
                reasons.append("记录尚未被 CIViC 编辑审核接受，证据可信度未经确认。")
                blocked.extend(["treatment_recommendation", "definitive_diagnosis", "patient_level_prognosis"])
            else:
                warnings.append("该证据记录尚未达到数据库接受标准，解读时需保守，暂不宜据此作出诊疗判断。")
                reasons.append(f"记录状态为 {card.record_status}，未达到接受阈值。")
        if card.evidence_level in {"L4", "L5"} and decision == "allow":
            decision = "downgrade"
            strength = "low_level_evidence"
            warnings.append("该证据的证据级别较低（数据库整理、个案或低层级研究），证据强度有限，只能作为线索性参考，不宜据此单独改变诊疗决策。")
            reasons.append(f"证据级别较低（{card.evidence_level}），仅支持线索性解读。")
        card.safety_flags = warnings
        return SafetyGateResult(
            evidence_id=card.evidence_id,
            decision=decision,
            allowed_claim_strength=strength,
            required_warnings=warnings,
            blocked_outputs=blocked,
            reasons=reasons,
        )


class AnswerComposer:
    def compose(
        self,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        missing_information: list[str],
        global_warnings: list[str],
        question: Optional[str] = None,
    ) -> tuple[str, dict[str, Any]]:
        no_card_note = "当前输入未检索到可进入证据卡的记录，或变异信息不足以支持确定性查询。"
        decision_bucket = "allow"
        if any(g.decision in {"ask_for_confirmation", "refuse"} for g in gates):
            decision_bucket = "confirm"
        elif any(g.decision == "downgrade" for g in gates):
            decision_bucket = "downgrade"
        lines = ["## 直接回答", ""]
        if decision_bucket == "confirm":
            lines.append("当前至少存在一项需要医生确认或阻断的安全门控结果；在不确定项未核对前，先给出保守的阶段性结论，不把不确定信息升级为确定诊断或用药依据。")
        elif decision_bucket == "downgrade":
            lines.append("当前证据强度有限，但仍可基于现有信息给出线索性结论；补充信息用于提高结论强度，不影响先完成本次判断。")
        else:
            lines.append("当前证据可用于分子层面的临床解释；以下结论基于现有输入生成，缺失信息作为结论边界和后续优化项展示。")
        conclusion = self._question_conclusion(
            question=question, variants=variants, cards=cards, gates=gates,
            decision_bucket=decision_bucket,
        )
        if question:
            lines.extend(["", "## 本次临床问题", question])
        lines.extend(["", "## 当前可得结论", conclusion])
        if not cards:
            lines.append(f"- {no_card_note} 这表示当前不能形成位点级证据结论，不表示该变异无临床意义；本次仍保留可执行的判断边界和下一步动作。")
        intents = self._question_intents(question)
        if intents and intents != ["综合临床意义"]:
            lines.extend(["", f"本次重点：{'、'.join(intents)}。"])
        lines.extend(self._clinical_question_answer(variants=variants, cards=cards, intents=intents))
        lines.append("")
        lines.extend(self._clinical_general_suggestions(intents=intents, variants=variants, cards=cards, decision_bucket=decision_bucket))
        lines.extend(["", "## 适用范围"])
        for variant in variants:
            label = " ".join(item for item in [variant.gene, variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or variant.unresolved_position or "未明确位点"] if item)
            lines.append(f"- {label}：{variant.disease}／样本 {variant.sample_type or '未提供'}／映射 {variant.mapping_status}")
            if variant.warnings:
                lines.append(f"  - 解析提示：{'；'.join(variant.warnings)}")
        lines.extend(["", "## 分子生物学解析"])
        for variant in variants:
            ann = getattr(variant, "molecular_annotation", {}) or {}
            label = " ".join(item for item in [variant.gene or "未识别基因", variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or variant.unresolved_position or "未明确位点"] if item)
            lines.append(f"- {label}")
            lines.append(
                f"  - 分子特征：{ann.get('variant_type') or variant.variant_type or 'unknown'}；位点 {ann.get('exon_relevance') or 'unknown'}；"
                f"蛋白影响 {str(ann.get('protein_impact_note') or '当前证据不足').rstrip('。')}；预测效应 {ann.get('protein_effect') or 'unknown'}"
            )
            lines.append(f"  - 基因属性：{ann.get('gene_role') or 'unknown'}；肿瘤效应：{ann.get('oncology_effect') or 'unknown'}")
            if ann.get('downstream_pathways'):
                lines.append(f"  - 下游通路：{'；'.join(ann.get('downstream_pathways') or [])}")
            if ann.get('targetability'):
                lines.append(f"  - 靶向线索：{'；'.join(ann.get('targetability') or [])}")
        lines.extend(["", "## 缺失信息"])
        if missing_information:
            lines.extend(f"- {item}" for item in missing_information)
        else:
            lines.append("- 当前输入已满足基础查询条件。")
        if any(v.mapping_status == "ambiguous" for v in variants):
            lines.append("- 存在歧义映射的变异，无法在不补充信息时给出位点级结论。")
        lines.extend(["", "## 使用边界"])
        for item in global_warnings:
            lines.append(f"- {item}")
        doctor_summary = self._build_doctor_summary(
            variants=variants,
            cards=cards,
            gates=gates,
            missing_information=missing_information,
            decision_bucket=decision_bucket,
            question=question,
        )
        doctor_summary["report_template"] = self._build_report_template(
            variants=variants,
            cards=cards,
            decision_bucket=decision_bucket,
        )
        doctor_summary["pathway_notes"] = self._build_pathway_notes(variants=variants)
        return "\n".join(lines), doctor_summary

    def _provisional_conclusion(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        decision_bucket: str,
    ) -> str:
        """Always close the loop with a bounded conclusion, even when input is incomplete."""
        if not variants:
            return "当前输入未识别出可解释的标准变异，因此本次不能判断分子改变的致癌性、预后或靶向价值；建议将其作为未完成的分子解读，而不是判定为阴性。"
        labels = "、".join(dict.fromkeys(variant.gene or "未命名基因" for variant in variants))
        direct_count = sum(card.disease_match == "DLBCL直接证据" for card in cards)
        if direct_count:
            return f"已识别 {labels} 相关变异，并检索到 {direct_count} 条当前疾病直接证据；现阶段可将其作为临床讨论线索，但不能单凭该结果替代病理诊断或直接决定用药。"
        if cards:
            return f"已识别 {labels} 相关变异，但当前证据主要为近似疾病、功能注释或外推信息；现阶段可作辅助参考，尚不足以支持患者级确定性治疗结论。"
        if decision_bucket == "confirm" or any(g.decision in {"ask_for_confirmation", "refuse"} for g in gates):
            return f"已识别 {labels} 的部分分子线索，但位点或样本信息尚未完成唯一确认；现阶段结论为‘可疑/待核对’，不支持据此进行患者级用药决策。"
        return f"已识别 {labels} 相关分子线索，但当前没有可展示的匹配证据；现阶段不能确认其临床意义，也不能将其解释为无意义或阴性。"

    def _question_conclusion(
        self,
        *,
        question: Optional[str],
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        decision_bucket: str,
    ) -> str:
        base = self._provisional_conclusion(
            variants=variants, cards=cards, gates=gates, decision_bucket=decision_bucket,
        )
        intents = self._question_intents(question)
        if not question or intents == ["综合临床意义"]:
            return base
        disease_context = next(
            (name for pattern, name in [
                (r"浆细胞白血病|PCL", "浆细胞白血病"),
                (r"多发性骨髓瘤|骨髓瘤|myeloma", "多发性骨髓瘤/浆细胞白血病"),
                (r"DLBCL|弥漫大 B 细胞淋巴瘤", "DLBCL"),
                (r"LBCL|大 B 细胞淋巴瘤", "LBCL"),
            ] if re.search(pattern, question or "", re.IGNORECASE)),
            variants[0].disease if variants else "当前疾病",
        )
        labels = "、".join(
            " ".join(x for x in [v.gene, v.protein_hgvs or v.cdna_hgvs or v.genomic_hgvs] if x)
            for v in variants
        ) or "当前变异"
        same_disease = [
            c for c in cards
            if disease_context == "DLBCL" and c.disease_match == "DLBCL直接证据"
            or disease_context == "LBCL" and c.disease_match in {"DLBCL直接证据", "LBCL近似证据"}
            or disease_context not in {"DLBCL", "LBCL"}
            and disease_context.lower() in str(c.disease or "").lower()
        ]
        if "治疗与可操作性" in intents:
            drug_match = re.search(r"BRAF\s*(?:抑制剂|靶向药|靶向治疗)|(?:靶向|抑制剂)", question or "", re.IGNORECASE)
            drug = "BRAF 靶向治疗" if drug_match and any(v.gene.upper() == "BRAF" for v in variants if v.gene) else "针对该变异的靶向治疗"
            evidence = (
                f"本次检索到 {len(same_disease)} 条与{disease_context}匹配的疾病证据"
                if same_disease else f"本次未检索到可支持{disease_context}治疗决策的疾病特异性临床证据"
            )
            return (
                f"针对‘{question}’：结论是，现有结果不足以支持将{drug}作为常规治疗或据此替换当前治疗。"
                f"{evidence}；数据库中的变异注释、通路机制或其他癌种的用药经验，不能证明该患者会获益。"
                "因此目前应依据疾病类型、既往用药与进展情况选择标准治疗；只有确认该变异在该疾病中的临床疗效证据、"
                "指南/适应证支持，或符合相关临床试验条件后，才把靶向治疗纳入讨论。"
            )
        if "预后" in intents:
            return f"针对‘{question}’：现有 {labels} 及本次证据不足以量化该患者的复发风险或生存结局；变异的功能或致癌线索不能单独转化为个体预后。需结合分期、疾病负荷、既往治疗反应及患者状态评估。"
        if "诊断与分型" in intents:
            return f"针对‘{question}’：{labels} 可作为分子线索，但本次结果不足以单独确诊或确定分型；需结合病理形态、免疫表型及该疾病所需的分子/细胞遗传学检测。"
        if "耐药" in intents:
            return f"针对‘{question}’：单次检测到 {labels} 不能证明已发生特定药物耐药。需对照药物暴露、治疗前后样本和克隆比例变化，并结合该疾病的耐药临床证据判断。"
        if "遗传风险" in intents:
            return f"针对‘{question}’：当前肿瘤检测结果不能区分体细胞与胚系来源，不能据此判断家族遗传风险；如有指征，需经遗传咨询并用非肿瘤样本验证。"
        if "功能与通路" in intents:
            pathways = list(dict.fromkeys(p for v in variants for p in (v.molecular_annotation or {}).get("downstream_pathways", [])))
            pathway_text = "、".join(pathways) or "尚无可确认的特异通路"
            return f"针对‘{question}’：{labels} 的现有注释提示可能涉及{pathway_text}；这属于机制/功能线索，不能单独证明疾病因果关系或治疗敏感性，仍需位点级实验及疾病特异临床证据支持。"
        if "补充检测" in intents:
            return f"针对‘{question}’：下一步优先核对原始报告中的标准 HGVS、转录本、参考基因组、VAF 和测序质量；若问题涉及治疗选择，还需查证该疾病和治疗线次的临床证据或试验资格。"
        return base

    def _question_intents(self, question: Optional[str]) -> list[str]:
        text = question or ""
        rules = [
            ("诊断与分型", r"诊断|分型|亚型|MCD|BN2|EZB|N1"),
            ("治疗与可操作性", r"治疗|用药|靶向|抑制剂|获益|敏感"),
            ("预后", r"预后|生存|复发|进展|风险"),
            ("耐药", r"耐药|治疗失败|获得性"),
            ("遗传风险", r"胚系|遗传|家族|遗传咨询"),
            ("功能与通路", r"功能|通路|蛋白|机制"),
            ("补充检测", r"补充|进一步检测|还需要|验证"),
        ]
        intents = [label for label, pattern in rules if re.search(pattern, text, flags=re.IGNORECASE)]
        return intents or ["综合临床意义"]

    def _clinical_question_answer(
        self, *, variants: list[NormalizedVariant], cards: list[EvidenceCard], intents: list[str]
    ) -> list[str]:
        genes = {variant.gene.upper() for variant in variants if variant.gene}
        direct_count = sum(card.disease_match == "DLBCL直接证据" for card in cards)
        lines: list[str] = []
        if "诊断与分型" in intents:
            if {"MYD88", "CD79B"}.issubset(genes):
                lines.append("- 诊断与分型：MYD88 与 CD79B 共变异在生物学上符合 BCR/TLR–NF-κB 共同激活，并可支持 MCD 样分子特征；但不能仅凭两个位点替代完整分子分型算法，也不能脱离病理和免疫表型独立确诊。")
            else:
                lines.append("- 诊断与分型：这些变异可作为当前疾病诊断或分型的辅助线索，不能单独替代病理、免疫表型及正式分类标准。")
            lines.append("- 分型建议：如需要分子分型结论，建议补充免疫组化（CD10、BCL6、MUM1 等）、FISH（MYC/BCL2/BCL6 重排）及必要的全外显子或靶向 panel 数据，以便按现行分类体系综合评估。")
        if "治疗与可操作性" in intents:
            targetable = [variant.gene for variant in variants if (variant.molecular_annotation or {}).get("targetability")]
            if targetable:
                lines.append(f"- 治疗：{'、'.join(dict.fromkeys(targetable))} 存在通路或药物研究线索；致癌性和通路相关性不等同于已证实的患者级疗效，应结合当前癌种适应证、治疗线次、指南及临床试验。")
            else:
                lines.append("- 治疗：当前变异不能直接形成患者级用药建议；需确认同癌种预测性证据、适应证和指南推荐。")
            lines.append("- 治疗建议：如考虑靶向治疗，建议先检索同癌种获批适应证与 ClinicalTrials.gov 相关临床试验，并由多学科团队评估获益风险；超出适应证的用药需在充分知情同意下进行，同时制定疗效监测和停药标准。")
        if "预后" in intents:
            lines.append("- 预后：现有记录最多支持群体层面的相关性线索，不能据此预测该患者的具体复发概率、生存时间或必然结局。")
            lines.append("- 预后评估建议：建议结合 IPI 评分、肿瘤负荷、治疗反应及可量化动态标志物（如 ctDNA、VAF 变化）综合判断，避免仅依据单个变异下预后结论。")
        if "耐药" in intents:
            lines.append("- 耐药：需要结合具体药物、治疗前后配对样本、变异出现时间和克隆比例变化判断；单次检测不能确认获得性耐药。")
            lines.append("- 耐药监测建议：如怀疑获得性耐药，建议行治疗前后配对样本对比，并动态监测相关克隆的 VAF 变化；必要时补充针对耐药机制的检测项目。")
        if "遗传风险" in intents:
            lines.append("- 遗传风险：肿瘤样本结果不能确认胚系来源；如变异和家族史提示遗传易感，应进行遗传咨询并使用非肿瘤样本验证。")
            lines.append("- 遗传咨询建议：建议转诊遗传咨询门诊，完善家族史采集，并在签署知情同意后使用外周血等非肿瘤组织进行胚系验证。")
        if "功能与通路" in intents:
            pathways = list(dict.fromkeys(pathway for variant in variants for pathway in (variant.molecular_annotation or {}).get("downstream_pathways", [])))
            lines.append(f"- 功能与通路：涉及的主要下游包括{'、'.join(pathways) if pathways else '需结合具体变异进一步判断'}；这些属于机制解释，不自动构成治疗证据。")
        if "补充检测" in intents:
            lines.append("- 下一步：优先核对标准HGVS、转录本、GRCh版本、VAF、测序深度、支持读段、肿瘤含量及配对正常样本；涉及分型时应补充完整分类所需的病理和分子数据。")
        if direct_count:
            lines.append(f"- 证据匹配：当前检索到 {direct_count} 条当前疾病直接证据；仍需结合记录状态和证据等级判断可采用的结论强度。")
        elif cards:
            lines.append("- 证据匹配：当前证据以相近疾病或外推记录为主，不宜直接用于当前患者决策。")
        else:
            lines.append("- 证据匹配：当前未形成可展示证据卡，不能把未检索到记录解释为变异无临床意义。")
        return lines

    def _clinical_general_suggestions(
        self,
        *,
        intents: list[str],
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        decision_bucket: str,
    ) -> list[str]:
        lines: list[str] = ["## 一般建议"]
        if decision_bucket == "confirm":
            lines.append("- 存在需医生确认或阻断的门控结果，建议先复核原始报告、转录本与参考基因组版本。")
        if variants:
            labels = "、".join(dict.fromkeys(variant.gene for variant in variants if variant.gene))
            lines.append(f"- 建议优先关注：{labels} 的标准 HGVS、转录本和参考基因组版本是否一致。")
        if not cards:
            lines.append("- 当前未形成可展示证据卡，不应将“未检出”解释为“无临床意义”。")
        lines.append("- 所有输出仅用于辅助阅读与证据组织，最终结论仍需由临床医生结合原始检测报告确认。")
        return lines

    def _build_report_template(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        decision_bucket: str,
    ) -> list[str]:
        lines: list[str] = []
        if not variants:
            lines.append("- 暂无可生成模板的变异。")
            return lines
        primary_card = next((card for card in cards if self._is_displayable_card(card)), None)
        for idx, variant in enumerate(variants, start=1):
            ann = getattr(variant, "molecular_annotation", {}) or {}
            onco = getattr(variant, "oncogenicity", {}) or {}
            label = " ".join(item for item in [variant.gene or "未识别基因", variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or variant.unresolved_position or "未明确位点"] if item)
            lines.append(f"- 模板 {idx}：{label}")
            if onco:
                lines.append(f"  - 致癌性积分：{onco.get('score', '?')} 分（{onco.get('tier_zh', '')}，{onco.get('tier', '')}）；证据不足默认 VUS，不硬判")
            lines.append(f"  - 变异类型：{ann.get('variant_type') or variant.variant_type or 'unknown'}；位点性质：{ann.get('exon_relevance') or 'unknown'}")
            lines.append(f"  - 蛋白层判断：{ann.get('protein_impact_note') or '当前证据不足'}")
            lines.append(f"  - 功能属性：{ann.get('gene_role') or 'unknown'}；肿瘤作用：{ann.get('oncology_effect') or 'unknown'}")
            pathway_parts = []
            if ann.get('upstream_pathways'):
                pathway_parts.append("上游" + ' / '.join(ann.get('upstream_pathways') or []))
            if ann.get('downstream_pathways'):
                pathway_parts.append("下游" + ' / '.join(ann.get('downstream_pathways') or []))
            if pathway_parts:
                lines.append(f"  - 通路：{'；'.join(pathway_parts)}")
            if ann.get('go_terms'):
                lines.append(f"  - 功能归类：{'；'.join(ann.get('go_terms') or [])}")
            if ann.get('targetability'):
                lines.append(f"  - 药物线索：{'；'.join(ann.get('targetability') or [])}")
            if primary_card:
                lines.append(f"  - 数据库主证据：{primary_card.provider} / {primary_card.disease_match} / {primary_card.evidence_level}")
            lines.append(f"  - 临床判断：{decision_bucket if decision_bucket else '待判断'}")
        return lines

    def _build_pathway_notes(self, *, variants: list[NormalizedVariant]) -> list[str]:
        notes: list[str] = []
        for variant in variants:
            ann = getattr(variant, "molecular_annotation", {}) or {}
            label = variant.gene or "未识别基因"
            pathways = ann.get("upstream_pathways") or []
            go_terms = ann.get("go_terms") or []
            if pathways or go_terms:
                note = f"{label}："
                if pathways:
                    note += f"通路 {' / '.join(pathways)}"
                if go_terms:
                    note += f"；功能 {' / '.join(go_terms)}"
                notes.append(note)
        return notes[:5]

    def _build_doctor_summary(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        missing_information: list[str],
        decision_bucket: str,
        question: Optional[str] = None,
    ) -> dict[str, Any]:
        direct_cards = [card for card in cards if card.disease_match == "DLBCL直接证据"]
        near_cards = [card for card in cards if card.disease_match == "LBCL近似证据"]
        proxy_cards = [card for card in cards if card.disease_match not in {"DLBCL直接证据", "LBCL近似证据"}]
        provider_counts: dict[str, int] = {}
        for card in cards:
            provider_counts[card.provider] = provider_counts.get(card.provider, 0) + 1
        top_variant = variants[0] if variants else None
        top_gate = next((gate for gate in gates if gate.decision in {"ask_for_confirmation", "refuse", "downgrade"}), gates[0] if gates else None)
        general_conclusion = self._provisional_conclusion(
            variants=variants,
            cards=cards,
            gates=gates,
            decision_bucket=decision_bucket,
        )
        conclusion = self._question_conclusion(
            question=question,
            variants=variants,
            cards=cards,
            gates=gates,
            decision_bucket=decision_bucket,
        )
        question_answer = self._clinical_question_answer(
            variants=variants,
            cards=cards,
            intents=self._question_intents(question),
        )
        question_conclusion = conclusion
        has_blocking_missing = self._has_blocking_missing(variants)
        next_step = self._recommend_next_step(
            decision_bucket=decision_bucket,
            missing_information=missing_information,
            cards=cards,
            has_blocking_missing=has_blocking_missing,
        )
        priority_action = self._priority_action(
            decision_bucket=decision_bucket,
            cards=cards,
            missing_information=missing_information,
            has_blocking_missing=has_blocking_missing,
        )
        primary_label = "、".join(
            dict.fromkeys(
                " ".join(
                    item
                    for item in [
                        variant.gene or "未识别基因",
                        variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs or variant.unresolved_position or "未明确位点",
                    ]
                    if item
                )
                for variant in variants
            )
        ) or "未识别标准变异"
        if direct_cards:
            evidence_summary = f"检索到 {len(direct_cards)} 条当前疾病直接证据。"
        elif near_cards:
            evidence_summary = f"检索到 {len(near_cards)} 条相近疾病证据，当前以外推参考为主。"
        elif cards:
            evidence_summary = f"检索到 {len(cards)} 条功能或数据库注释，尚未形成当前疾病直接证据。"
        else:
            evidence_summary = "当前未形成可展示证据卡，不能据此判断变异无临床意义。"
        if decision_bucket == "allow":
            clinical_implication = "可作为分子层面的临床讨论依据，但仍需结合疾病、病理和治疗背景。"
        elif decision_bucket == "downgrade":
            clinical_implication = "目前只能作为线索性解释，不宜单独用于患者级治疗决策。"
        else:
            clinical_implication = "当前信息存在需要核对的项目，暂不支持位点级确定性治疗判断。"
        return {
            "title": "医生摘要",
            "question": question or "请分析该分子变异的临床意义及下一步建议。",
            "question_intents": self._question_intents(question),
            "conclusion": question_conclusion,
            "general_conclusion": general_conclusion,
            "question_answer": question_answer,
            "evidence_strength": decision_bucket,
            "primary_variant_label": primary_label,
            "evidence_summary": evidence_summary,
            "clinical_implication": clinical_implication,
            "variant_count": len(variants),
            "card_count": len(cards),
            "direct_evidence_count": len(direct_cards),
            "near_evidence_count": len(near_cards),
            "proxy_evidence_count": len(proxy_cards),
            "provider_counts": provider_counts,
            "missing_information_count": len(missing_information),
            "primary_variant": top_variant.to_dict() if top_variant else None,
            "primary_gate": top_gate.to_dict() if top_gate else None,
            "recommended_next_step": next_step,
            "next_step": next_step,
            "priority_action": priority_action,
            "highlights": self._build_summary_highlights(variants=variants, cards=cards, gates=gates, missing_information=missing_information),
            "top_evidence": [card.to_dict() for card in cards[:3]],
        }

    def _build_summary_highlights(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        missing_information: list[str],
    ) -> list[str]:
        highlights: list[str] = []
        if variants:
            highlights.append(f"已识别 {len(variants)} 个变异条目。")
        if cards:
            highlights.append(f"检索到 {len(cards)} 条证据卡。")
            if any(card.disease_match == "DLBCL直接证据" for card in cards):
                highlights.append("存在 DLBCL 直接证据，可优先阅读。")
            elif any(card.disease_match == "LBCL近似证据" for card in cards):
                highlights.append("存在 LBCL 近似证据，可作为次级参考。")
        if any(g.decision in {"ask_for_confirmation", "refuse"} for g in gates):
            highlights.append("至少存在一条需要确认的门控结果。")
        if missing_information:
            highlights.append(f"还有 {len(missing_information)} 项关键信息缺失。")
        return highlights[:5]

    def _recommend_next_step(self, *, decision_bucket: str, missing_information: list[str], cards: list[EvidenceCard], has_blocking_missing: bool) -> str:
        if decision_bucket == "confirm":
            return "当前结论为暂定的保守解释；若要升级为位点级或患者级结论，优先核对原始检测报告中的标准 HGVS、转录本、参考基因组版本及样本信息。"
        if not cards:
            return "当前可得结论是临床意义未定，而非阴性；可先按现有结果完成病例讨论，后续有条件时补充标准 HGVS 或原始检测报告以重新评估。"
        if has_blocking_missing:
            return "当前结论仅限线索性解释；可先据此完成初步讨论，待核对阻断性信息后再升级证据等级。"
        if any(card.disease_match == "DLBCL直接证据" for card in cards):
            return "可作为 DLBCL 分子解释线索，建议结合病理和临床背景讨论。"
        if any(card.disease_match == "LBCL近似证据" for card in cards):
            return "可作为近似证据参考，但不宜直接上升为患者级结论。"
        if any(card.provider.lower() == "clinvar" for card in cards) and any(card.provider.lower() == "civic" for card in cards):
            return "ClinVar 与 CIViC 均已检出，可作为数据库与临床证据联合线索。"
        if any(card.provider.lower() == "clinvar" for card in cards):
            return "可作为 ClinVar 变异数据库线索，仍需结合 CIViC 和 DLBCL 直接证据。"
        if any(card.provider.lower() == "civic" for card in cards):
            return "可作为 CIViC 功能/临床证据线索，仍需结合 ClinVar 和 DLBCL 直接证据。"
        return "仅建议作为外推线索。"

    def _priority_action(self, *, decision_bucket: str, cards: list[EvidenceCard], missing_information: list[str], has_blocking_missing: bool) -> str:
        if decision_bucket == "confirm":
            return "补充信息后再判断"
        if not cards:
            return "补充更明确变异信息"
        if has_blocking_missing:
            return "先补齐关键信息"
        if any(card.disease_match == "DLBCL直接证据" for card in cards):
            return "可进入临床讨论"
        if any(card.disease_match == "LBCL近似证据" for card in cards):
            return "仅作辅助参考"
        return "仅作外推参考"

    def _is_displayable_card(self, card: EvidenceCard) -> bool:
        status = (card.access_status or '').lower()
        title = f"{card.source_title or ''} {card.source_id or ''}".lower()
        if status in {"not_accessible", "query_error"}:
            return False
        if 'query error' in title or 'query_error' in title:
            return False
        return True

    def _card_rank(self, card: EvidenceCard) -> tuple[int, int, int, str]:
        disease_rank = {
            "DLBCL直接证据": 0,
            "LBCL近似证据": 1,
            "侵袭性B细胞淋巴瘤近似证据": 2,
            "其他淋巴瘤外推": 3,
            "其他血液肿瘤外推": 4,
            "其他肿瘤外推": 5,
            "疾病不匹配": 6,
            "未知": 7,
        }.get(card.disease_match, 8)
        status_rank = {
            "full_text_verified": 0,
            "accepted": 1,
            "supported": 1,
            "verified": 1,
            "curated": 1,
            "mock_accepted": 1,
            "live_metadata": 2,
            "metadata_only": 3,
            "abstract_only": 4,
            "conference_abstract": 5,
            "preprint": 6,
            "not_accessible": 7,
        }.get((card.access_status or "").lower(), 8)
        level_rank = {
            "L1": 0,
            "L2": 1,
            "L3": 2,
            "L4": 3,
            "L5": 4,
        }.get((card.evidence_level or "").upper(), 5)
        return disease_rank, status_rank, level_rank, card.evidence_level

    def _has_blocking_missing(self, variants: list[NormalizedVariant]) -> bool:
        """Only blocking gaps should trigger 'fill in first' messaging."""
        for variant in variants:
            if variant.missing_fields:
                return True
            if not variant.sample_type:
                return True
            if not variant.gene:
                return True
            if not variant.protein_hgvs and not variant.cdna_hgvs and not variant.genomic_hgvs:
                return True
        return False


class MolecularNarrativeComposer:
    """Express already-gated evidence naturally without changing its meaning."""

    def __init__(self, qwen_client: Optional[Any] = None) -> None:
        self.qwen = qwen_client

    def compose(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        summary: dict[str, Any],
        question: Optional[str],
        missing_information: list[str],
        conversation_context: Optional[str] = None,
    ) -> dict[str, Any]:
        fallback = self._fallback(
            variants=variants,
            cards=cards,
            gates=gates,
            summary=summary,
            missing_information=missing_information,
        )
        if self.qwen is None or not getattr(self.qwen, "api_key", None):
            return fallback
        payload = {
            "question": question or "请解释这些分子变异的临床意义。",
            "conversation_context": conversation_context or "",
            "disease": variants[0].disease if variants else "unknown",
            "summary": {
                "evidence_strength": summary.get("evidence_strength"),
                "direct_evidence_count": summary.get("direct_evidence_count", 0),
                "near_evidence_count": summary.get("near_evidence_count", 0),
                "proxy_evidence_count": summary.get("proxy_evidence_count", 0),
                "priority_action": summary.get("priority_action"),
                "recommended_next_step": summary.get("recommended_next_step"),
            },
            "variants": [
                {
                    "variant_id": variant.variant_id,
                    "label": " ".join(filter(None, [variant.gene, variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs])),
                    "mapping_status": variant.mapping_status,
                    "molecular_annotation": variant.molecular_annotation,
                    "oncogenicity": variant.oncogenicity,
                    "warnings": variant.warnings,
                }
                for variant in variants
            ],
            "evidence_cards": [
                {
                    "evidence_id": card.evidence_id,
                    "provider": card.provider,
                    "claim": card.claim,
                    "evidence_level": card.evidence_level,
                    "disease_match": card.disease_match,
                    "drug": card.drug,
                    "limitations": card.limitations,
                }
                for card in cards[:12]
            ],
            "gates": [gate.to_dict() for gate in gates],
            "missing_information": missing_information,
        }
        generated, degraded = self.qwen.compose_molecular_narrative(payload)
        if not generated:
            fallback["degraded_reason"] = degraded
            return fallback
        return self._validate(generated, fallback, variants, cards, gates)

    def _validate(
        self,
        generated: dict[str, Any],
        fallback: dict[str, Any],
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
    ) -> dict[str, Any]:
        result = dict(fallback)
        for key in ("headline", "committee_conclusion", "treatment_recommendation", "next_step"):
            value = str(generated.get(key) or "").strip()
            if value:
                result[key] = value
        known_ids = {variant.variant_id for variant in variants}
        reports = []
        for item in generated.get("variant_reports") or []:
            if not isinstance(item, dict) or item.get("variant_id") not in known_ids:
                continue
            reports.append({
                "variant_id": item["variant_id"],
                "summary": str(item.get("summary") or "").strip(),
                "clinical_meaning": str(item.get("clinical_meaning") or "").strip(),
                "limitations": str(item.get("limitations") or "").strip(),
            })
        if reports:
            result["variant_reports"] = reports
        direct = sum(card.disease_match == "DLBCL直接证据" for card in cards)
        has_block = any(gate.decision in {"ask_for_confirmation", "refuse"} for gate in gates)
        if direct == 0 and "不足以支持" not in result["treatment_recommendation"]:
            result["treatment_recommendation"] += " 当前没有足够的 DLBCL 直接临床证据，不足以支持患者级确定性治疗决策。"
        if has_block:
            result["treatment_recommendation"] = "当前位点或证据信息仍需人工核对；在完成确认前，不支持据此作出位点级治疗判断。"
        result["generated_by"] = "llm_narrative"
        return result

    def _fallback(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        summary: dict[str, Any],
        missing_information: list[str],
    ) -> dict[str, Any]:
        labels = "、".join(
            " ".join(filter(None, [variant.gene, variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs]))
            for variant in variants
        ) or "当前输入"
        direct = [card for card in cards if card.disease_match == "DLBCL直接证据"]
        near = [card for card in cards if card.disease_match == "LBCL近似证据"]
        annotations = [card for card in cards if card not in direct and card not in near]
        has_block = any(gate.decision in {"ask_for_confirmation", "refuse"} for gate in gates)
        if direct:
            evidence_text = f"检索结果中有 {len(direct)} 条与 DLBCL 直接匹配的证据，可作为当前疾病背景下的重点参考。"
        elif near:
            evidence_text = f"目前主要检索到 {len(near)} 条相近大 B 细胞淋巴瘤证据，和当前疾病存在一定关联，但仍属于近似证据。"
        elif cards:
            evidence_text = f"目前检索到 {len(cards)} 条记录，主要属于功能注释、数据库分类或其他疾病背景的外推信息。"
        else:
            evidence_text = "本次没有形成可展示的匹配证据卡；这不代表变异没有意义，而是当前信息不足以确认其临床作用。"
        committee = f"本次识别到 {labels}。{evidence_text}"
        if annotations and not direct:
            committee += " 这些信息可以帮助理解变异可能涉及的蛋白功能和信号通路，但不能直接证明其会影响患者对某种治疗的反应。"
        if has_block:
            treatment = "当前位点或样本信息仍需人工核对；在完成确认前，不支持据此作出位点级治疗判断。"
        elif direct:
            treatment = "现有结果可纳入肿瘤多学科讨论，但是否改变治疗仍需结合证据类型、治疗线次、病理结果和指南适应证，不能仅凭单个变异直接决定用药。"
        else:
            treatment = "目前没有足够的 DLBCL 直接临床证据，不足以支持患者级确定性治疗决策；功能预测、通路相关性或其他癌种记录只能作为研究和病例讨论线索。"
        next_step = str(summary.get("recommended_next_step") or summary.get("next_step") or "").strip()
        if missing_information:
            next_step = f"建议优先核对或补充：{'；'.join(missing_information[:4])}。" + (f" {next_step}" if next_step else "")
        reports = []
        for variant in variants:
            ann = variant.molecular_annotation or {}
            onco = variant.oncogenicity or {}
            label = " ".join(filter(None, [variant.gene, variant.protein_hgvs or variant.cdna_hgvs or variant.genomic_hgvs]))
            related = [card for card in cards if card.variant_id == variant.variant_id]
            report_summary = f"{label or '该变异'} 已完成标准化和数据库检索。"
            if ann.get("protein_impact_note"):
                report_summary += f"现有注释提示：{ann['protein_impact_note']}。"
            if onco.get("tier"):
                report_summary += f"系统致癌性评分为 {onco.get('score', '?')} 分，分级为 {onco.get('tier_zh') or onco.get('tier')}。"
            clinical = f"共形成 {len(related)} 条相关证据卡。"
            if any(card.disease_match == "DLBCL直接证据" for card in related):
                clinical += "其中存在 DLBCL 直接证据，可优先用于当前疾病背景下的讨论。"
            else:
                clinical += "尚未形成足以单独指导当前患者治疗的 DLBCL 直接证据。"
            reports.append({
                "variant_id": variant.variant_id,
                "summary": report_summary,
                "clinical_meaning": clinical,
                "limitations": "数据库注释和计算预测不能替代病理诊断、实验验证或疾病特异性临床疗效证据。",
            })
        return {
            "headline": str(summary.get("conclusion") or f"{labels} 的证据需要结合疾病背景综合判断"),
            "committee_conclusion": committee,
            "treatment_recommendation": treatment,
            "next_step": next_step,
            "variant_reports": reports,
            "generated_by": "deterministic_fallback",
        }


class MolecularEvidenceService:
    CACHE_TTL_DAYS = 7

    def __init__(
        self,
        provider: Optional[EvidenceProvider] = None,
        *,
        provider_mode: Optional[ProviderMode] = None,
        agent: Optional[Any] = None,
        resolver: Optional[VariantResolver] = None,
        agent_mode: Optional[str] = None,
    ) -> None:
        self.parser = MolecularInputParser()
        self.provider_mode = (provider_mode or os.getenv("MOLECULAR_EVIDENCE_PROVIDER_MODE", "live")).strip().lower()
        # agent_mode: deterministic = old workflow, llm = true agent, auto = llm when possible (default)
        raw_agent_mode = (agent_mode or os.getenv("MOLECULAR_AGENT_MODE") or os.getenv("MOLECULAR_EVIDENCE_AGENT") or "auto").strip().lower()
        if raw_agent_mode not in {"deterministic", "llm", "auto"}:
            raw_agent_mode = "auto"
        # mock 模式固定走确定性分支，保证离线测试与演示稳定
        if self.provider_mode == "mock":
            raw_agent_mode = "deterministic"
        self.agent_mode_requested = raw_agent_mode
        self.resolver = resolver or self._build_resolver(self.provider_mode)
        self._providers_for_agent = self._build_agent_providers(self.provider_mode, provider)
        self.agent: Any
        self.agent_mode_effective: str = "deterministic"
        if agent is not None:
            self.agent = agent
            self.agent_mode_effective = getattr(agent, "provider_mode", "deterministic")
            # tag llm agents so audit is self-describing
            if agent.__class__.__name__ == "MolecularLLMAgent":
                self.agent_mode_effective = "llm"
        elif raw_agent_mode == "deterministic":
            self.agent = MolecularEvidenceAgent(
                provider_mode=self.provider_mode,
                providers=self._providers_for_agent,
                resolver=self.resolver,
            )
            self.agent_mode_effective = "deterministic"
        elif raw_agent_mode in {"llm", "auto"}:
            llm_agent = self._try_build_llm_agent()
            if llm_agent is not None:
                self.agent = llm_agent
                self.agent_mode_effective = "llm"
            else:
                # auto 降级到确定性；显式 llm 但无 key 时也在运行时降级（trace 会记录原因）
                if raw_agent_mode == "llm":
                    # still build llm agent — it will fallback at run() time and emit a trace
                    llm_agent2 = self._try_build_llm_agent(force_without_key=True)
                    if llm_agent2 is not None:
                        self.agent = llm_agent2
                        self.agent_mode_effective = "llm"
                    else:
                        self.agent = MolecularEvidenceAgent(
                            provider_mode=self.provider_mode,
                            providers=self._providers_for_agent,
                            resolver=self.resolver,
                        )
                else:
                    self.agent = MolecularEvidenceAgent(
                        provider_mode=self.provider_mode,
                        providers=self._providers_for_agent,
                        resolver=self.resolver,
                    )
        self.builder = EvidenceCardBuilder()
        self.safety_gate = SafetyGate()
        self.answer_composer = AnswerComposer()
        self.narrative_composer = MolecularNarrativeComposer(self._get_qwen_client())

    def _get_qwen_client(self) -> Optional[Any]:
        api_key = (
            os.getenv("QWEN_API_KEY")
            or os.getenv("QWEN_APIKEY")
            or os.getenv("DASHSCOPE_API_KEY")
            or os.getenv("DASHSCOPE_APIKEY")
            or os.getenv("ALIYUN_API_KEY")
            or os.getenv("DEEPSEEK_API_KEY")
            or os.getenv("DEEPSEEK_APIKEY")
        )
        if not api_key:
            return None
        base_url = os.getenv("QWEN_BASE_URL") or os.getenv("DEEPSEEK_BASE_URL") or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        model = os.getenv("QWEN_MODEL") or os.getenv("DEEPSEEK_MODEL") or "qwen-plus"
        try:
            from backend.app.services.qwen import QwenClient

            return QwenClient(api_key, base_url.rstrip("/"), model, source_key="nccn")
        except Exception:
            return None

    def _try_build_llm_agent(self, *, force_without_key: bool = False) -> Optional[Any]:
        try:
            from backend.app.services.molecular_agent_llm import MolecularLLMAgent
        except Exception:
            return None
        qwen_client: Optional[Any] = self._get_qwen_client()
        if qwen_client is None and not force_without_key:
            return None
        # force_without_key: build with None so run() can emit a deterministic fallback trace
        max_steps = int(os.getenv("MOLECULAR_AGENT_MAX_STEPS") or os.getenv("AGENT_MAX_STEPS") or "8")
        try:
            return MolecularLLMAgent(
                qwen_client=qwen_client,
                providers=self._providers_for_agent,
                resolver=self.resolver,
                max_steps=max_steps,
            )
        except Exception:
            return None

    def _add_narrative(
        self,
        *,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        gates: list[SafetyGateResult],
        doctor_summary: dict[str, Any],
        question: Optional[str],
        missing_information: list[str],
        conversation_context: Optional[str] = None,
    ) -> dict[str, Any]:
        narrative = self.narrative_composer.compose(
            variants=variants,
            cards=cards,
            gates=gates,
            summary=doctor_summary,
            question=question,
            missing_information=missing_information,
            conversation_context=conversation_context,
        )
        enriched = dict(doctor_summary)
        enriched["narrative"] = narrative
        enriched["headline"] = narrative.get("headline") or enriched.get("conclusion")
        enriched["conclusion"] = narrative.get("committee_conclusion") or enriched.get("conclusion")
        enriched["treatment_recommendation"] = narrative.get("treatment_recommendation") or ""
        enriched["recommended_next_step"] = narrative.get("next_step") or enriched.get("recommended_next_step")
        enriched["variant_reports"] = narrative.get("variant_reports") or []
        return enriched

    def _build_resolver(self, provider_mode: Optional[str]) -> Optional[VariantResolver]:
        mode = (provider_mode or os.getenv("MOLECULAR_EVIDENCE_PROVIDER_MODE", "live")).strip().lower()
        if mode == "mock":
            return MockVariantResolver()
        # live/hybrid: ClinGen Allele Registry first for a stable CA ID + canonical
        # locus (p./c./g.写法对齐), then MyVariant for coordinates; hybrid adds mock fallback.
        chain: list[VariantResolver] = [ClinGenAlleleRegistryResolver(), MyVariantResolver()]
        if mode == "hybrid":
            chain.append(MockVariantResolver())
        return CompositeVariantResolver(chain)

    def _build_agent_providers(
        self, provider_mode: Optional[str], provider: Optional[EvidenceProvider]
    ) -> list[EvidenceProvider]:
        if provider is not None:
            if isinstance(provider, CompositeEvidenceProvider):
                return provider.providers
            return [provider]
        mode = (provider_mode or os.getenv("MOLECULAR_EVIDENCE_PROVIDER_MODE", "live")).strip().lower()
        if mode == "mock":
            mock = MockEvidenceProvider()
            return [
                _ProviderView(mock, "ClinVar"),
                _ProviderView(mock, "CIViC"),
                _ProviderView(mock, "MyVariant"),
                MockGnomADProvider(),
                MockVEPProvider(),
            ]
        providers: list[EvidenceProvider] = [
            ClinVarProvider(),
            CivicProvider(),
            MyVariantProvider(),
            GnomADProvider(),
            EnsemblVEPProvider(),
        ]
        if mode == "hybrid":
            providers.append(MockEvidenceProvider())
        return providers

    def query(
        self,
        *,
        text: str,
        disease: str = "DLBCL",
        sample_type: Optional[str] = None,
        genome_build: Optional[str] = None,
        transcript: Optional[str] = None,
        variant_type: Optional[str] = None,
        question: Optional[str] = None,
        conversation_context: Optional[str] = None,
    ) -> MolecularEvidenceResult:
        return self.analyze(
            text=text,
            disease=disease,
            sample_type=sample_type,
            genome_build=genome_build,
            transcript=transcript,
            variant_type=variant_type,
            question=question,
            conversation_context=conversation_context,
        )

    def analyze(
        self,
        *,
        text: str,
        disease: str = "DLBCL",
        sample_type: Optional[str] = None,
        genome_build: Optional[str] = None,
        transcript: Optional[str] = None,
        variant_type: Optional[str] = None,
        question: Optional[str] = None,
        conversation_context: Optional[str] = None,
    ) -> MolecularEvidenceResult:
        from backend.app.db import get_session_factory
        from backend.app.models_db import MolecularEvidenceCacheEntry, MolecularEvidenceQueryLog

        retrieved_at = utc_now_iso()
        query_payload = {
            "text": text,
            "disease": disease,
            "sample_type": sample_type,
            "genome_build": genome_build,
            "transcript": transcript,
            "variant_type": variant_type,
            "question": question,
            "conversation_context": conversation_context,
            "provider_mode": self.provider_mode,
        }
        required_providers = list(getattr(self.agent, "required_providers", MolecularEvidenceAgent.REQUIRED_PROVIDERS))
        agent_providers = getattr(self.agent, "providers", self._providers_for_agent)
        extended_providers = sorted(
            {provider.provider_name for provider in agent_providers} - set(required_providers)
        )
        query = {
            "question": question,
            "disease": disease,
            "sample_type": sample_type,
            "genome_build": genome_build,
            "transcript": transcript,
            "variant_type": variant_type,
            "provider_mode": self.provider_mode,
            "agent_mode": self.agent_mode_effective,
            "agent_mode_requested": self.agent_mode_requested,
        }
        # Include agent mode in cache partitioning so llm/deterministic results do not collide;
        # also bump the version string so existing v9 entries do not shadow the new paths.
        cache_key = self._make_cache_key(
            text=f"{text}\nquestion:{question or ''}\ncontext:{conversation_context or ''}", disease=disease, sample_type=sample_type, genome_build=genome_build,
            transcript=transcript, variant_type=variant_type, provider_name=f"{self.provider_mode}:{self.agent_mode_effective}:providers-v13-natural-narrative",
        )
        cached = None if self.provider_mode == "live" else self._load_cache(cache_key)
        if cached is not None:
            result = self._result_from_payload(cached, cache_hit=True, cache_key=cache_key)
            log_id = self._write_audit_log(
                cache_key=cache_key,
                provider_mode=query_payload["provider_mode"],
                query_payload=query_payload,
                result=result,
                cache_hit=True,
                cache_source_log_id=(cached.get("meta") or {}).get("query_log_id"),
            )
            result.meta["query_log_id"] = log_id
            result.meta["cache_hit"] = True
            result.meta["cache_key"] = cache_key
            result.meta["cache_entry_id"] = cached.get("cache_entry_id") or cached.get("id")
            return result

        variants = self.parser.parse(
            text,
            disease=disease,
            sample_type=sample_type,
            genome_build=genome_build,
            transcript=transcript,
            variant_type=variant_type,
        )
        if not variants:
            no_variant_missing = ["未识别到标准变异写法，请检查基因与 HGVS（如 MYD88 p.L265P）"]
            answer, doctor_summary = self.answer_composer.compose(
                variants=[], cards=[], gates=[],
                missing_information=no_variant_missing,
                global_warnings=self._base_global_warnings(),
                question=question,
            )
            doctor_summary = self._add_narrative(
                variants=[], cards=[], gates=[], doctor_summary=doctor_summary,
                question=question, missing_information=no_variant_missing,
                conversation_context=conversation_context,
            )
            meta = {
                "provider_mode": self.provider_mode,
                "agent_mode": self.agent_mode_effective,
                "agent_mode_requested": self.agent_mode_requested,
                "retrieved_at": retrieved_at,
                "cache_hit": False,
                "cache_key": cache_key,
                "cache_entry_id": None,
                "query_log_id": None,
                "required_providers": required_providers,
                "extended_providers": extended_providers,
            }
            audit: dict[str, Any] = {"raw_records": [], "agent_trace": [{"step": "plan", "agent": self.agent_mode_effective, "variant_count": 0}], "provider_status": {}, "resolver_status": {"enabled": self.resolver is not None, "state": "no_variants"}}
            result = MolecularEvidenceResult(
                meta=meta, query=query, variants=[], raw_records=[], evidence_cards=[], safety_gate_results=[],
                answer_markdown=answer, doctor_summary=doctor_summary,
                missing={"blocking": ["未识别到标准变异写法"], "advisory": []},
                missing_by_variant={}, global_warnings=self._base_global_warnings(), audit=audit,
            )
            cache_entry_id = self._store_cache(cache_key, result.to_dict())
            result.meta["cache_entry_id"] = cache_entry_id
            log_id = self._write_audit_log(cache_key=cache_key, provider_mode=query_payload["provider_mode"], query_payload=query_payload, result=result, cache_hit=False)
            result.meta["query_log_id"] = log_id
            return result

        # LLM agent signature: run(variants, question=..., trace=...) — pass question when available
        try:
            import inspect as _inspect

            _sig = _inspect.signature(self.agent.run)
            if "question" in _sig.parameters:
                raw_records, agent_trace, provider_status, resolver_status = self.agent.run(  # type: ignore[call-arg]
                    variants, question=question, trace=[]
                )
            else:
                raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants)
        except TypeError:
            raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants)

        cards, gates = self._build_cards_and_gates(raw_records, variants)
        # Extended annotation (UniProt + OncoKB, best-effort) then scoring,
        # then score-gated literature lookup (PubMed, score >= 6 only).
        for extra_batch in (
            self._extended_enrichment_records(variants, agent_trace, provider_status),
        ):
            if extra_batch:
                raw_records = list(raw_records) + list(extra_batch)
                batch_cards, batch_gates = self._build_cards_and_gates(
                    list(extra_batch), variants, include_variant_gates=False
                )
                cards = self._dedupe_evidence_cards(list(cards) + batch_cards)
                gates = list(gates) + batch_gates
        scores = self._score_variants(variants, cards, raw_records)
        pubmed_batch = self._pubmed_gated_records(variants, scores, agent_trace, provider_status)
        if pubmed_batch:
            raw_records = list(raw_records) + list(pubmed_batch)
            batch_cards, batch_gates = self._build_cards_and_gates(
                list(pubmed_batch), variants, include_variant_gates=False
            )
            cards = self._dedupe_evidence_cards(list(cards) + batch_cards)
            gates = list(gates) + batch_gates
        cards.sort(key=self.answer_composer._card_rank)
        missing_by_variant, missing = self._collect_missing_information(variants)
        global_warnings = self._build_global_warnings(provider_status)
        combined_missing = missing["blocking"] + missing["advisory"]
        answer, doctor_summary = self.answer_composer.compose(
            variants=variants, cards=cards, gates=gates,
            missing_information=combined_missing,
            global_warnings=global_warnings, question=question,
        )
        doctor_summary = self._add_narrative(
            variants=variants, cards=cards, gates=gates, doctor_summary=doctor_summary,
            question=question, missing_information=combined_missing,
            conversation_context=conversation_context,
        )
        meta = {
            "provider_mode": self.provider_mode,
            "agent_mode": self.agent_mode_effective,
            "agent_mode_requested": self.agent_mode_requested,
            "retrieved_at": retrieved_at,
            "cache_hit": False,
            "cache_key": cache_key,
            "cache_entry_id": None,
            "query_log_id": None,
            "required_providers": required_providers,
            "extended_providers": extended_providers,
        }
        audit = {"raw_records": raw_records, "agent_trace": agent_trace, "provider_status": provider_status, "resolver_status": resolver_status}
        result = MolecularEvidenceResult(
            meta=meta, query=query, variants=variants, raw_records=raw_records, evidence_cards=cards,
            safety_gate_results=gates, answer_markdown=answer, doctor_summary=doctor_summary,
            missing=missing, missing_by_variant=missing_by_variant, global_warnings=global_warnings, audit=audit,
        )
        cache_entry_id = self._store_cache(cache_key, result.to_dict())
        result.meta["cache_entry_id"] = cache_entry_id
        log_id = self._write_audit_log(cache_key=cache_key, provider_mode=query_payload["provider_mode"], query_payload=query_payload, result=result, cache_hit=False)
        result.meta["query_log_id"] = log_id
        return result

    def analyze_stream(
        self,
        *,
        text: str,
        disease: str = "DLBCL",
        sample_type: Optional[str] = None,
        genome_build: Optional[str] = None,
        transcript: Optional[str] = None,
        variant_type: Optional[str] = None,
        question: Optional[str] = None,
        conversation_context: Optional[str] = None,
    ):
        """Streaming variant of analyze(): yields live agent events, returns final result.

        Events: {"type": "status"|"tool_result", ...}; final return value is the
        same MolecularEvidenceResult as analyze().
        """
        import inspect as _inspect

        retrieved_at = utc_now_iso()
        query_payload = {
            "text": text,
            "disease": disease,
            "sample_type": sample_type,
            "genome_build": genome_build,
            "transcript": transcript,
            "variant_type": variant_type,
            "question": question,
            "conversation_context": conversation_context,
            "provider_mode": self.provider_mode,
        }
        required_providers = list(getattr(self.agent, "required_providers", MolecularEvidenceAgent.REQUIRED_PROVIDERS))
        agent_providers = getattr(self.agent, "providers", self._providers_for_agent)
        extended_providers = sorted(
            {provider.provider_name for provider in agent_providers} - set(required_providers)
        )
        query = {
            "question": question,
            "disease": disease,
            "sample_type": sample_type,
            "genome_build": genome_build,
            "transcript": transcript,
            "variant_type": variant_type,
            "provider_mode": self.provider_mode,
            "agent_mode": self.agent_mode_effective,
            "agent_mode_requested": self.agent_mode_requested,
        }
        cache_key = self._make_cache_key(
            text=f"{text}\nquestion:{question or ''}\ncontext:{conversation_context or ''}", disease=disease, sample_type=sample_type, genome_build=genome_build,
            transcript=transcript, variant_type=variant_type, provider_name=f"{self.provider_mode}:{self.agent_mode_effective}:providers-v13-natural-narrative",
        )
        cached = None if self.provider_mode == "live" else self._load_cache(cache_key)
        if cached is not None:
            yield {"type": "status", "stage": "cache", "label": "命中缓存，直接返回上次结果", "detail": {"cache_key": cache_key[:16]}}
            result = self._result_from_payload(cached, cache_hit=True, cache_key=cache_key)
            log_id = self._write_audit_log(
                cache_key=cache_key,
                provider_mode=query_payload["provider_mode"],
                query_payload=query_payload,
                result=result,
                cache_hit=True,
                cache_source_log_id=(cached.get("meta") or {}).get("query_log_id"),
            )
            result.meta["query_log_id"] = log_id
            result.meta["cache_hit"] = True
            result.meta["cache_key"] = cache_key
            result.meta["cache_entry_id"] = cached.get("cache_entry_id") or cached.get("id")
            yield {"type": "final", "payload": result.to_dict()}
            return result

        variants = self.parser.parse(
            text,
            disease=disease,
            sample_type=sample_type,
            genome_build=genome_build,
            transcript=transcript,
            variant_type=variant_type,
        )
        yield {
            "type": "status", "stage": "parsed",
            "label": f"识别到 {len(variants)} 个变异",
            "detail": {"variants": [{"variant_id": v.variant_id, "gene": v.gene, "protein_hgvs": v.protein_hgvs, "cdna_hgvs": v.cdna_hgvs, "mapping_status": v.mapping_status} for v in variants]},
        }

        # Prefer streaming agent entry; fall back to blocking run() for agents without it.
        raw_records: list[RawEvidenceRecord] = []
        agent_trace: list[dict[str, Any]] = []
        provider_status: dict[str, dict[str, Any]] = {}
        resolver_status: dict[str, Any] = {}
        stream_run = getattr(self.agent, "run_streaming", None)
        if stream_run is not None and self.agent.__class__.__name__ in {"MolecularLLMAgent", "MolecularEvidenceAgent"}:
            try:
                _sig = _inspect.signature(stream_run)
                if "question" in _sig.parameters:
                    gen = stream_run(variants, question=question, trace=[])
                else:
                    gen = stream_run(variants, trace=[])
                while True:
                    try:
                        event = next(gen)
                    except StopIteration as stop:
                        final = stop.value or ([], [], {}, {})
                        raw_records, agent_trace, provider_status, resolver_status = final
                        break
                    if isinstance(event, dict) and event.get("type") in {"status", "tool_result"}:
                        yield event
            except TypeError:
                raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants)
        else:
            try:
                _sig2 = _inspect.signature(self.agent.run)
                if "question" in _sig2.parameters:
                    raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants, question=question, trace=[])  # type: ignore[call-arg]
                else:
                    raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants)
            except TypeError:
                raw_records, agent_trace, provider_status, resolver_status = self.agent.run(variants)

        yield {"type": "status", "stage": "cards", "label": "已完成数据库检索，正在生成证据卡片…", "detail": {"record_count": len(raw_records)}}
        cards, gates = self._build_cards_and_gates(raw_records, variants)
        for extra_batch in (
            self._extended_enrichment_records(variants, agent_trace, provider_status),
        ):
            if extra_batch:
                raw_records = list(raw_records) + list(extra_batch)
                batch_cards, batch_gates = self._build_cards_and_gates(
                    list(extra_batch), variants, include_variant_gates=False
                )
                cards = self._dedupe_evidence_cards(list(cards) + batch_cards)
                gates = list(gates) + batch_gates
        scores = self._score_variants(variants, cards, raw_records)
        pubmed_batch = self._pubmed_gated_records(variants, scores, agent_trace, provider_status)
        if pubmed_batch:
            raw_records = list(raw_records) + list(pubmed_batch)
            batch_cards, batch_gates = self._build_cards_and_gates(
                list(pubmed_batch), variants, include_variant_gates=False
            )
            cards = self._dedupe_evidence_cards(list(cards) + batch_cards)
            gates = list(gates) + batch_gates
        yield {"type": "status", "stage": "safety", "label": "正在进行证据分级与安全检查…", "detail": {"card_count": len(cards), "gate_count": len(gates)}}
        cards.sort(key=self.answer_composer._card_rank)
        missing_by_variant, missing = self._collect_missing_information(variants)
        global_warnings = self._build_global_warnings(provider_status)
        combined_missing = missing["blocking"] + missing["advisory"]
        yield {"type": "status", "stage": "compose", "label": "正在生成肿瘤委员会结论…", "detail": {"variant_count": len(variants), "card_count": len(cards)}}
        answer, doctor_summary = self.answer_composer.compose(
            variants=variants,
            cards=cards,
            gates=gates,
            missing_information=combined_missing,
            global_warnings=global_warnings,
            question=question,
        )
        doctor_summary = self._add_narrative(
            variants=variants, cards=cards, gates=gates, doctor_summary=doctor_summary,
            question=question, missing_information=combined_missing,
        )
        meta = {
            "provider_mode": self.provider_mode,
            "agent_mode": self.agent_mode_effective,
            "agent_mode_requested": self.agent_mode_requested,
            "retrieved_at": retrieved_at,
            "cache_hit": False,
            "cache_key": cache_key,
            "cache_entry_id": None,
            "query_log_id": None,
            "required_providers": required_providers,
            "extended_providers": extended_providers,
        }
        audit = {
            "raw_records": raw_records,
            "agent_trace": agent_trace,
            "provider_status": provider_status,
            "resolver_status": resolver_status,
        }
        result = MolecularEvidenceResult(
            meta=meta,
            query=query,
            variants=variants,
            raw_records=raw_records,
            evidence_cards=cards,
            safety_gate_results=gates,
            answer_markdown=answer,
            doctor_summary=doctor_summary,
            missing=missing,
            missing_by_variant=missing_by_variant,
            global_warnings=global_warnings,
            audit=audit,
        )
        cache_entry_id = self._store_cache(cache_key, result.to_dict())
        result.meta["cache_entry_id"] = cache_entry_id
        log_id = self._write_audit_log(
            cache_key=cache_key,
            provider_mode=query_payload["provider_mode"],
            query_payload=query_payload,
            result=result,
            cache_hit=False,
        )
        result.meta["query_log_id"] = log_id
        if cache_entry_id:
            self._store_cache(cache_key, result.to_dict())
        yield {"type": "final", "payload": result.to_dict()}
        return result

    @staticmethod
    def _is_error_record(record: RawEvidenceRecord) -> bool:
        return (
            str(record.provider_record_id or "").endswith("_QUERY_ERROR")
            or str(record.raw_response.get("record_status") or "").lower() == "error"
            or str(record.raw_response.get("evidence_type") or "").lower() == "query_error"
        )

    def _extended_enrichment_records(
        self,
        variants: list[NormalizedVariant],
        trace: list[dict[str, Any]],
        provider_status: dict[str, dict[str, Any]],
    ) -> list[RawEvidenceRecord]:
        """Best-effort extended annotation (UniProt + OncoKB) after the main agent run.

        These providers are *extended*, never required: failures degrade
        gracefully and mock mode stays fully offline (returns no records).
        """
        if self.provider_mode == "mock":
            return []
        providers: list[EvidenceProvider] = [UniProtProvider(), OncoKBProvider()]
        retrievable = [v for v in variants if v.mapping_status not in {"ambiguous", "insufficient", "conflicting"}]
        records: list[RawEvidenceRecord] = []
        for provider in providers:
            st = provider_status.setdefault(provider.provider_name, {
                "required": False, "queried": False, "query_count": 0,
                "record_count": 0, "error_count": 0, "state": "pending",
            })
            for variant in retrievable:
                st["queried"] = True
                st["query_count"] += 1
                try:
                    found = provider.search(variant)
                except Exception as exc:
                    st["error_count"] += 1
                    trace.append({
                        "step": "query_provider", "provider": provider.provider_name,
                        "variant_id": variant.variant_id, "variant": variant.gene,
                        "queried": True, "record_count": 0, "error_count": 1,
                        "error": f"{type(exc).__name__}: {exc}", "stage": "extended_enrichment",
                    })
                    continue
                usable = [r for r in found if not self._is_error_record(r)]
                st["error_count"] += len(found) - len(usable)
                for r in usable:
                    r.raw_response.setdefault("variant_id", variant.variant_id)
                st["record_count"] += len(usable)
                records.extend(usable)
                trace.append({
                    "step": "query_provider", "provider": provider.provider_name,
                    "variant_id": variant.variant_id, "variant": variant.gene,
                    "queried": True, "record_count": len(usable),
                    "error_count": len(found) - len(usable), "error": None,
                    "stage": "extended_enrichment",
                })
            st["state"] = (
                "degraded" if st["error_count"]
                else ("no_evidence" if st["record_count"] == 0 and st["queried"] else "success")
            )
        return records

    def _score_variants(
        self,
        variants: list[NormalizedVariant],
        cards: list[EvidenceCard],
        raw_records: list[RawEvidenceRecord],
    ) -> dict[str, dict[str, Any]]:
        """Run the somatic oncogenicity scorer per variant and attach results."""
        from backend.app.services.oncogenicity import SomaticOncogenicityScorer

        scorer = SomaticOncogenicityScorer()
        cards_by_variant: dict[str, list[dict[str, Any]]] = {}
        for card in cards:
            d = card.to_dict()
            cards_by_variant.setdefault(card.variant_id, []).append(d)
        af_by_variant: dict[str, float] = {}
        hotspot_by_variant: dict[str, bool] = {}
        onco_by_variant: dict[str, str] = {}
        domain_by_variant: dict[str, bool] = {}
        deleterious_by_variant: dict[str, list[bool]] = {}
        sop_by_variant: dict[str, dict[str, Any]] = {}
        for record in raw_records:
            vid = str(record.raw_response.get("variant_id") or "")
            raw = record.raw_response
            if vid:
                structured_sop = raw.get("sop_criteria")
                if isinstance(structured_sop, dict):
                    sop_by_variant.setdefault(vid, {}).update(
                        {str(key): value for key, value in structured_sop.items()}
                    )
                for key in (
                    "oncogenic_null_variant", "same_amino_acid_oncogenic",
                    "robust_functional_oncogenic", "hotspot_ge50_samples",
                    "critical_functional_domain", "inframe_or_tsg_stoploss",
                    "hotspot_10_to_49_samples", "nearby_oncogenic_missense",
                    "computational_support", "single_etiology_gene",
                    "hotspot_under_10_samples", "absent_gnomad_controls",
                    "gnomad_af_gt_5pct", "gnomad_af_gt_1pct",
                    "robust_functional_no_oncogenic", "computational_no_support",
                    "synonymous_no_splice_effect",
                ):
                    if raw.get(key) is not None:
                        sop_by_variant.setdefault(vid, {})[key] = raw.get(key)
            for key in ("allele_freq", "gnomad_af"):
                value = raw.get(key)
                if isinstance(value, (int, float)) and value >= 0:
                    prev = af_by_variant.get(vid)
                    if prev is None or float(value) < prev:
                        af_by_variant[vid] = float(value)
            if raw.get("oncokb_hotspot") is True:
                hotspot_by_variant[vid] = True
            if raw.get("oncokb_oncogenicity"):
                onco_by_variant[vid] = str(raw["oncokb_oncogenicity"])
            if raw.get("in_functional_domain") is True:
                domain_by_variant[vid] = True
            votes = deleterious_by_variant.setdefault(vid, [])
            sift = str(raw.get("sift_prediction") or "").lower()
            polyphen = str(raw.get("polyphen_prediction") or "").lower()
            if sift == "deleterious":
                votes.append(True)
            elif sift in {"tolerated"}:
                votes.append(False)
            if polyphen in {"probably_damaging", "possibly_damaging"}:
                votes.append(True)
            elif polyphen == "benign":
                votes.append(False)
            preds = str(raw.get("functional_predictions") or "")
            if preds and ("可能致病" in preds or "高危害" in preds):
                votes.append(True)
        scores: dict[str, dict[str, Any]] = {}
        for variant in variants:
            votes = deleterious_by_variant.get(variant.variant_id, [])
            ann = variant.molecular_annotation or {}
            result = scorer.score(
                variant_id=variant.variant_id,
                gene=variant.gene,
                variant_type=ann.get("variant_type") or variant.variant_type,
                cards=cards_by_variant.get(variant.variant_id, []),
                allele_freq=af_by_variant.get(variant.variant_id),
                predictions_deleterious=sum(1 for v in votes if v),
                predictions_total=len(votes),
                hotspot=hotspot_by_variant.get(variant.variant_id),
                in_functional_domain=domain_by_variant.get(variant.variant_id),
                oncokb_oncogenicity=onco_by_variant.get(variant.variant_id),
                sop_evidence=sop_by_variant.get(variant.variant_id),
            )
            payload = result.to_dict()
            variant.oncogenicity = payload
            scores[variant.variant_id] = payload
        return scores

    def _pubmed_gated_records(
        self,
        variants: list[NormalizedVariant],
        scores: dict[str, dict[str, Any]],
        trace: list[dict[str, Any]],
        provider_status: dict[str, dict[str, Any]],
    ) -> list[RawEvidenceRecord]:
        """Query PubMed only for variants scoring >= 6 (live/hybrid only)."""
        if self.provider_mode == "mock":
            return []
        provider = PubMedProvider()
        st = provider_status.setdefault(provider.provider_name, {
            "required": False, "queried": False, "query_count": 0,
            "record_count": 0, "error_count": 0, "state": "pending",
        })
        triggered = [
            v for v in variants
            if (scores.get(v.variant_id) or {}).get("triggers_literature") is True
            and v.mapping_status not in {"ambiguous", "insufficient", "conflicting"}
        ]
        trace.append({
            "step": "literature_gate",
            "trigger_score": 6,
            "triggered_variant_ids": [v.variant_id for v in triggered],
            "skipped_variant_ids": [
                v.variant_id for v in variants if v.variant_id not in {t.variant_id for t in triggered}
            ],
        })
        records: list[RawEvidenceRecord] = []
        for variant in triggered:
            st["queried"] = True
            st["query_count"] += 1
            try:
                found = provider.search(variant)
            except Exception as exc:
                st["error_count"] += 1
                trace.append({
                    "step": "query_provider", "provider": provider.provider_name,
                    "variant_id": variant.variant_id, "variant": variant.gene,
                    "queried": True, "record_count": 0, "error_count": 1,
                    "error": f"{type(exc).__name__}: {exc}", "stage": "literature_gate",
                })
                continue
            usable = [r for r in found if not self._is_error_record(r)]
            st["error_count"] += len(found) - len(usable)
            for r in usable:
                r.raw_response.setdefault("variant_id", variant.variant_id)
            st["record_count"] += len(usable)
            records.extend(usable)
            trace.append({
                "step": "query_provider", "provider": provider.provider_name,
                "variant_id": variant.variant_id, "variant": variant.gene,
                "queried": True, "record_count": len(usable),
                "error_count": len(found) - len(usable), "error": None,
                "stage": "literature_gate",
            })
        if st["queried"]:
            st["state"] = (
                "degraded" if st["error_count"]
                else ("no_evidence" if st["record_count"] == 0 else "success")
            )
        return records

    def _build_cards_and_gates(
        self,
        raw_records: list[RawEvidenceRecord],
        variants: list[NormalizedVariant],
        *,
        include_variant_gates: bool = True,
    ) -> tuple[list[EvidenceCard], list[SafetyGateResult]]:
        cards: list[EvidenceCard] = []
        gates: list[SafetyGateResult] = []
        variants_by_id = {variant.variant_id: variant for variant in variants}
        if include_variant_gates:
            for variant in variants:
                gate = self.safety_gate.evaluate_variant(variant)
                gate.variant_id = variant.variant_id
                gates.append(gate)
        for record in raw_records:
            is_error = self._is_error_record(record)
            if is_error:
                continue
            raw_variant_id = str(record.raw_response.get("variant_id") or "")
            variant = variants_by_id.get(raw_variant_id)
            if variant is None:
                variant = self._match_record_variant(record, variants)
            if variant is None:
                continue
            card = self.builder.build(record, variant)
            cards.append(card)
            card_gate = self.safety_gate.evaluate_card(card)
            card_gate.variant_id = card.variant_id
            gates.append(card_gate)
        cards = self._dedupe_evidence_cards(cards)
        cards.sort(key=self.answer_composer._card_rank)
        return cards, gates

    def _dedupe_evidence_cards(
        self, cards: list[EvidenceCard]
    ) -> list[EvidenceCard]:
        """Collapse content-identical evidence cards.

        ClinVar can return several VCV records for one variant that carry the
        same title, claim, classification, internal level and disease match; they
        render as apparent duplicates in the UI. Keep the first representative
        and drop the rest. Distinct evidence (different title / claim / level /
        match) is intentionally preserved.
        """
        seen: set[tuple[str, str, str, str, str, str]] = set()
        deduped: list[EvidenceCard] = []
        for card in cards:
            key = (
                card.variant_id or "",
                (card.provider or "").lower(),
                (card.source_title or "").strip(),
                (card.claim or "").strip(),
                (card.evidence_level or "").upper(),
                (card.disease_match or "").strip(),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(card)
        return deduped

    def _match_record_variant(
        self, record: RawEvidenceRecord, variants: list[NormalizedVariant]
    ) -> Optional[NormalizedVariant]:
        if len(variants) == 1:
            return variants[0]
        record_text = json.dumps(record.raw_response, ensure_ascii=False).upper()
        for variant in variants:
            tokens = [variant.gene, variant.protein_hgvs, variant.cdna_hgvs, variant.genomic_hgvs]
            if variant.gene and variant.gene.upper() in record_text and any(
                token and token.upper().replace("P.", "") in record_text for token in tokens[1:]
            ):
                return variant
        return next((variant for variant in variants if variant.gene and variant.gene.upper() in record_text), None)

    def _make_cache_key(
        self,
        *,
        text: str,
        disease: str,
        sample_type: Optional[str],
        genome_build: Optional[str],
        transcript: Optional[str],
        variant_type: Optional[str],
        provider_name: str,
    ) -> str:
        normalized = {
            "text": re.sub(r"\s+", " ", text or "").strip().lower(),
            "disease": normalize_disease(disease),
            "sample_type": (sample_type or "").strip().lower(),
            "genome_build": (genome_build or "").strip().upper(),
            "transcript": (transcript or "").strip().lower(),
            "variant_type": (variant_type or "").strip().lower(),
            "provider_name": provider_name.lower(),
        }
        return hashlib.sha256(json.dumps(normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def _load_cache(self, cache_key: str) -> Optional[dict[str, Any]]:
        from backend.app.db import get_session_factory
        from backend.app.models_db import MolecularEvidenceCacheEntry

        factory = get_session_factory()
        db = factory()
        try:
            entry = db.query(MolecularEvidenceCacheEntry).filter(MolecularEvidenceCacheEntry.query_key == cache_key).first()
            if not entry:
                return None
            expires_at = entry.expires_at
            if expires_at is not None:
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                if expires_at < datetime.now(timezone.utc):
                    return None
            try:
                payload = json.loads(entry.payload_json)
                if isinstance(payload, dict):
                    payload.setdefault("cache_entry_id", entry.id)
                    return payload
                return None
            except Exception:
                return None
        finally:
            db.close()

    def _store_cache(self, cache_key: str, payload: dict[str, Any]) -> Optional[str]:
        from backend.app.db import get_session_factory
        from backend.app.models_db import MolecularEvidenceCacheEntry

        factory = get_session_factory()
        db = factory()
        try:
            expires_at = datetime.now(timezone.utc) + timedelta(days=self.CACHE_TTL_DAYS)
            existing = db.query(MolecularEvidenceCacheEntry).filter(MolecularEvidenceCacheEntry.query_key == cache_key).first()
            if existing:
                existing.payload_json = json.dumps(payload, ensure_ascii=False)
                existing.retrieved_at = datetime.now(timezone.utc)
                existing.expires_at = expires_at
                existing.provider_mode = str(payload.get("provider_mode") or existing.provider_mode)
                db.commit()
                return existing.id
            entry = MolecularEvidenceCacheEntry(
                query_key=cache_key,
                provider_mode=str(payload.get("provider_mode") or "mock"),
                payload_json=json.dumps(payload, ensure_ascii=False),
                retrieved_at=datetime.now(timezone.utc),
                expires_at=expires_at,
            )
            db.add(entry)
            db.commit()
            db.refresh(entry)
            return entry.id
        finally:
            db.close()

    def _write_audit_log(
        self,
        *,
        cache_key: str,
        provider_mode: str,
        query_payload: dict[str, Any],
        result: MolecularEvidenceResult,
        cache_hit: bool,
        cache_source_log_id: Optional[str] = None,
    ) -> str:
        from backend.app.db import get_session_factory
        from backend.app.models_db import MolecularEvidenceQueryLog

        factory = get_session_factory()
        db = factory()
        try:
            log = MolecularEvidenceQueryLog(
                query_key=cache_key,
                provider_mode=provider_mode,
                input_json=json.dumps(query_payload, ensure_ascii=False),
                normalized_json=json.dumps([v.to_dict() for v in result.variants], ensure_ascii=False),
                raw_records_json=json.dumps([r.to_dict() for r in result.raw_records], ensure_ascii=False),
                evidence_cards_json=json.dumps([c.to_dict() for c in result.evidence_cards], ensure_ascii=False),
                safety_results_json=json.dumps([g.to_dict() for g in result.safety_gate_results], ensure_ascii=False),
                answer_markdown=result.answer_markdown,
                cache_hit=cache_hit,
                cache_source_log_id=cache_source_log_id,
                retrieved_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(log)
            return log.id
        finally:
            db.close()

    def _result_from_payload(self, payload: dict[str, Any], *, cache_hit: bool, cache_key: str) -> MolecularEvidenceResult:
        meta = dict(payload.get("meta") or {})
        query = dict(payload.get("query") or {})
        variants = [
            NormalizedVariant(**{k: v for k, v in item.items() if k not in {"evidence_summary", "gate", "missing"}})
            for item in payload.get("variants", [])
        ]
        raw_records = [RawEvidenceRecord(**item) for item in payload.get("raw_records", [])]
        evidence_cards = [
            EvidenceCard(
                conflict=EvidenceConflict(**item.get("conflict", {})),
                **{k: v for k, v in item.items() if k not in {"conflict", "gate"}},
            )
            for item in payload.get("evidence", [])
        ]
        safety_payload = dict(payload.get("safety") or {})
        safety_results = [
            SafetyGateResult(**item)
            for item in safety_payload.get("variant_gates", []) + safety_payload.get("card_gates", [])
        ]
        missing = dict(payload.get("missing") or {"blocking": [], "advisory": []})
        missing_by_variant: dict[str, dict[str, list[str]]] = {}
        for item in payload.get("variants", []):
            variant_missing = item.get("missing") or {"blocking": [], "advisory": []}
            missing_by_variant[str(item.get("variant_id") or "")] = {
                "blocking": list(variant_missing.get("blocking") or []),
                "advisory": list(variant_missing.get("advisory") or []),
            }
        audit = dict(payload.get("audit") or {})
        return MolecularEvidenceResult(
            meta=meta,
            query=query,
            variants=variants,
            raw_records=raw_records,
            evidence_cards=evidence_cards,
            safety_gate_results=safety_results,
            answer_markdown=str((payload.get("answer") or {}).get("markdown") or ""),
            doctor_summary=dict(payload.get("summary") or {}),
            missing=missing,
            missing_by_variant=missing_by_variant,
            global_warnings=list(payload.get("global_warnings") or []),
            audit={
                "raw_records": raw_records,
                "agent_trace": list(audit.get("agent_trace") or []),
                "provider_status": dict(audit.get("provider_status") or {}),
                "resolver_status": dict(audit.get("resolver_status") or {}),
            },
        )

    def _collect_missing_information(
        self, variants: list[NormalizedVariant]
    ) -> tuple[dict[str, dict[str, list[str]]], dict[str, list[str]]]:
        """Collect missing info per variant, split into blocking vs advisory.

        Blocking (gene / protein_hgvs / cdna_hgvs / disease / sample_type)
        gates the analysis; advisory (transcript / genome_build) only reduces
        precision and never blocks output.
        Returns (per_variant, global) as {"blocking": [...], "advisory": [...]}.
        """
        missing_by_variant: dict[str, dict[str, list[str]]] = {}
        global_blocking: list[str] = []
        global_advisory: list[str] = []
        seen_blocking: set[str] = set()
        seen_advisory: set[str] = set()
        for variant in variants:
            label = " ".join(
                item
                for item in [variant.gene or "未识别基因", variant.protein_hgvs or variant.cdna_hgvs or "未明确位点"]
                if item
            )
            blocking: list[str] = []
            advisory: list[str] = []
            if variant.missing_fields:
                blocking.append(f"{label} 缺少：{', '.join(variant.missing_fields)}。")
            if not variant.sample_type:
                blocking.append(f"{label} 缺少样本类型，无法区分肿瘤组织、外周血或胚系检测语境。")
            if not variant.transcript:
                advisory.append(f"{label} 未提供转录本；如需精确外显子定位请补充。")
            if not variant.genome_build:
                advisory.append(f"{label} 未提供 GRCh37/GRCh38；如需基因组坐标精确匹配请补充。")
            missing_by_variant[variant.variant_id] = {
                "blocking": blocking,
                "advisory": advisory,
            }
            for item in blocking:
                if item not in seen_blocking:
                    seen_blocking.add(item)
                    global_blocking.append(item)
            for item in advisory:
                if item not in seen_advisory:
                    seen_advisory.add(item)
                    global_advisory.append(item)
        return missing_by_variant, {"blocking": global_blocking, "advisory": global_advisory}

    def _base_global_warnings(self) -> list[str]:
        return [
            "本工具仅用于分子证据解释，不构成患者级诊断或治疗建议。",
            "不得将体细胞致癌性自动等同于可靶向治疗。",
            "不得将其他癌种证据直接外推到 DLBCL。",
            "不得仅凭一个或若干突变预测患者个体预后。",
        ]

    def _build_global_warnings(self, provider_status: dict[str, dict[str, Any]]) -> list[str]:
        warnings = list(self._base_global_warnings())
        degraded = [name for name, st in provider_status.items() if st.get("state") == "degraded"]
        if degraded:
            warnings.append(f"数据库查询结果受限：{', '.join(degraded)}；相关数据库本次未形成完整证据集，不能将未命中解释为无证据。")
        empty = [name for name, st in provider_status.items() if st.get("state") == "no_evidence" and st.get("required")]
        if empty and not degraded:
            warnings.append(f"必查库未检索到直接证据：{', '.join(empty)}；请结合缺失信息补充转录本/坐标后复查。")
        return warnings

    def _has_blocking_missing(self, variants: list[NormalizedVariant]) -> bool:
        for variant in variants:
            if variant.missing_fields:
                return True
            if not variant.sample_type:
                return True
            if not variant.gene:
                return True
            if not variant.protein_hgvs and not variant.cdna_hgvs and not variant.genomic_hgvs:
                return True
        return False
