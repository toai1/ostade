"""Curated catalogue of Algerian legal sources used by Ostade research.

The catalogue is the single source of truth for the deep-research tool:

* the web UI lists the official and reference sites so a member can open them
  directly;
* :mod:`app.agent.research` turns the relevant entries into ``site:`` searches,
  labels every downloaded document with the site it came from and prefers the
  authoritative domains when two pages say the same thing.

Entries are deliberately data-only. Adding a site means adding one dict here;
nothing else needs to change.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlparse

from app.agent import jurisdiction

# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------
# ``keywords`` are lower-case, accent-free hints used to match a question to
# the sites that are most likely to answer it. They are not exhaustive: a
# question that matches nothing still gets the general legislation sources.

SOURCES: List[Dict[str, Any]] = [
    {
        "id": "joradp",
        "names": {
            "ar": "بوابة الجريدة الرسمية",
            "fr": "Portail du Journal officiel",
            "en": "Official Gazette Portal",
        },
        "domain": "joradp.dz",
        "url": "https://www.joradp.dz/",
        "category": "legislation",
        "official": True,
        "weight": 10,
        "keywords": [
            "loi", "texte", "journal officiel", "decret", "arrete", "code",
            "قانون", "مرسوم", "قرار", "الجريدة الرسمية", "نص",
        ],
        "note": {
            "ar": "النصوص القانونية والتنظيمية المنشورة.",
            "fr": "Textes législatifs et réglementaires publiés.",
            "en": "Published legislation and regulations.",
        },
    },
    {
        "id": "joradp_journal",
        "names": {
            "ar": "الجريدة الرسمية (JORADP)",
            "fr": "Journal officiel (JORADP)",
            "en": "JORADP",
        },
        "domain": "joradp.dz",
        "url": "https://www.joradp.dz/FRA/JoFrancais.htm",
        "category": "legislation",
        "official": True,
        "weight": 10,
        "keywords": [
            "joradp", "journal officiel", "publication", "edition",
            "الجريدة الرسمية", "النشرة الرسمية",
        ],
        "note": {
            "ar": "أرشيف الإصدارات والجريدة الرسمية.",
            "fr": "Archives et éditions du Journal officiel.",
            "en": "Gazette editions and archive.",
        },
    },
    {
        "id": "cour_supreme",
        "names": {
            "ar": "المحكمة العليا",
            "fr": "Cour suprême",
            "en": "Supreme Court",
        },
        "domain": "coursupreme.dz",
        "url": "https://www.coursupreme.dz/",
        "category": "judiciary",
        "official": True,
        "weight": 9,
        "keywords": [
            "cassation", "arret", "jurisprudence", "cour supreme", "pourvoi",
            "نقض", "قرار", "اجتهاد", "المحكمة العليا", "طعن",
        ],
        "note": {
            "ar": "قرارات واجتهادات المحكمة العليا.",
            "fr": "Décisions et jurisprudence de la Cour suprême.",
            "en": "Supreme Court decisions and case law.",
        },
    },
    {
        "id": "conseil_etat",
        "names": {
            "ar": "مجلس الدولة",
            "fr": "Conseil d'État",
            "en": "Council of State",
        },
        "domain": "conseildetat.dz",
        "url": "https://www.conseildetat.dz/",
        "category": "judiciary",
        "official": True,
        "weight": 9,
        "keywords": [
            "administratif", "conseil d etat", "recours", "annulation", "administration",
            "إداري", "مجلس الدولة", "إلغاء", "طعن", "قرار",
        ],
        "note": {
            "ar": "قرارات القضاء الإداري.",
            "fr": "Décisions de la juridiction administrative.",
            "en": "Administrative jurisdiction decisions.",
        },
    },
    {
        "id": "cour_constitutionnelle",
        "names": {
            "ar": "المحكمة الدستورية",
            "fr": "Cour constitutionnelle",
            "en": "Constitutional Court",
        },
        "domain": "cour-constitutionnelle.dz",
        "url": "https://www.cour-constitutionnelle.dz/",
        "category": "constitutional",
        "official": True,
        "weight": 9,
        "keywords": [
            "constitution", "constitutionnel", "droit fondamental", "libertes",
            "دستور", "دستورية", "حقوق", "حريات", "المحكمة الدستورية",
        ],
        "note": {
            "ar": "قرارات الرقابة الدستورية.",
            "fr": "Décisions de contrôle de constitutionnalité.",
            "en": "Constitutional review decisions.",
        },
    },
    {
        "id": "mjustice",
        "names": {
            "ar": "وزارة العدل",
            "fr": "Ministère de la Justice",
            "en": "Ministry of Justice",
        },
        "domain": "mjustice.dz",
        "url": "https://www.mjustice.dz/",
        "category": "ministry",
        "official": True,
        "weight": 8,
        "keywords": [
            "procedure", "tribunal", "justice", "greffe", "casier", "acte",
            "إجراء", "محكمة", "عدالة", "وزارة العدل", "سجل", "وثيقة",
        ],
        "note": {
            "ar": "الإجراءات والخدمات القضائية.",
            "fr": "Procédures et services judiciaires.",
            "en": "Judicial procedures and services.",
        },
    },
    {
        "id": "commerce",
        "names": {
            "ar": "وزارة التجارة — قانون التجارة",
            "fr": "Ministère du Commerce — code de commerce",
            "en": "Ministry of Commerce — Commercial Code",
        },
        "domain": "commerce.gov.dz",
        "url": "https://www.commerce.gov.dz/fr/code-du-commerce",
        "category": "legislation",
        "official": True,
        "weight": 9,
        "keywords": [
            "commerce", "commercial", "code de commerce", "societe", "societes",
            "commercant", "registre de commerce", "facture", "cheque", "effet",
            "lettre de change", "billet a ordre", "rechange", "concurrence",
            "marque", "fonds de commerce", "تجارة", "قانون التجارة", "شركة",
            "تاجر", "السجل التجاري", "كمبيالة", "شيك", "منافسة",
        ],
        "note": {
            "ar": "النص الموحد لقانون التجارة، livres 1-5.",
            "fr": "Texte consolidé du code de commerce (livres 1 à 5).",
            "en": "Consolidated Commercial Code (books 1 to 5).",
        },
    },
    {
        "id": "dgapr",
        "names": {
            "ar": "المديرية العامة لإدارة السجون وإعادة الإدماج",
            "fr": "Direction générale de l'administration pénitentiaire",
            "en": "Prison Administration",
        },
        "domain": "dgapr.mjustice.gov.dz",
        "url": "https://dgapr.mjustice.gov.dz/",
        "category": "penal",
        "official": True,
        "weight": 7,
        "keywords": [
            "prison", "detention", "penitentiaire", "detenu", "liberation", "remise",
            "سجن", "حبس", "مؤسسة عقابية", "إفراج", "معتقل",
        ],
        "note": {
            "ar": "إدارة المؤسسات العقابية وإعادة الإدماج.",
            "fr": "Administration pénitentiaire et réinsertion.",
            "en": "Prisons and rehabilitation administration.",
        },
    },
    {
        "id": "asjp",
        "names": {
            "ar": "الجزائر: المنصة الجزائرية للمجلات العلمية",
            "fr": "ASJP — revues scientifiques algériennes",
            "en": "ASJP — Algerian scientific journals",
        },
        "domain": "asjp.cerist.dz",
        "url": "https://www.asjp.cerist.dz/",
        "category": "academic",
        "official": False,
        "weight": 6,
        "keywords": [
            "doctrine", "etude", "recherche", "article", "revue", "these",
            "دراسة", "بحث", "مقال", "مجلة", "أطروحة", "فقه",
        ],
        "note": {
            "ar": "مجلات ودوريات قانونية جزائرية محكّمة.",
            "fr": "Revues juridiques algériennes à comité de lecture.",
            "en": "Peer-reviewed Algerian legal journals.",
        },
    },
    {
        "id": "legal_doctrine",
        "names": {
            "ar": "العقيدة القانونية",
            "fr": "Legal Doctrine",
            "en": "Legal Doctrine",
        },
        "domain": "legal-doctrine.com",
        "url": "https://www.legal-doctrine.com/",
        "category": "doctrine",
        "official": False,
        "weight": 6,
        "keywords": [
            "doctrine", "commentaire", "analyse", "juriste", "ouvrage",
            "فقه", "تعليق", "تحليل", "مؤلف", "قانوني",
        ],
        "note": {
            "ar": "تحليلات وأعمال فقهية.",
            "fr": "Analyses et travaux doctrinaux.",
            "en": "Doctrinal analyses and commentary.",
        },
    },
    {
        "id": "algeria_law_library",
        "names": {
            "ar": "المكتبة القانونية الجزائرية",
            "fr": "Algeria Law Library",
            "en": "Algeria Law Library",
        },
        "domain": "algerialawlibrary.com",
        "url": "https://www.algerialawlibrary.com/",
        "category": "library",
        "official": False,
        "weight": 6,
        "keywords": [
            "bibliotheque", "texte", "loi", "code", "document",
            "مكتبة", "نص", "قانون", "مدونة", "وثيقة",
        ],
        "note": {
            "ar": "نصوص ووثائق قانونية جزائرية.",
            "fr": "Textes et documents juridiques algériens.",
            "en": "Algerian legal texts and documents.",
        },
    },
    {
        "id": "juridilab",
        "names": {
            "ar": "جوريدي لاب",
            "fr": "JuridiLab",
            "en": "JuridiLab",
        },
        "domain": "juridilab.com",
        "url": "https://juridilab.com/",
        "category": "doctrine",
        "official": False,
        "weight": 5,
        "keywords": [
            "analyse", "pratique", "procedure", "formalite", "guide",
            "تحليل", "ممارسة", "إجراء", "دليل", "شكليات",
        ],
        "note": {
            "ar": "أدلة ومقالات قانونية عملية.",
            "fr": "Guides et articles juridiques pratiques.",
            "en": "Practical legal guides and articles.",
        },
    },
    {
        "id": "mizan_dz",
        "names": {
            "ar": "ميزان الجزائر",
            "fr": "Mizan DZ",
            "en": "Mizan DZ",
        },
        "domain": "mizan-dz.com",
        "url": "https://www.mizan-dz.com/",
        "category": "doctrine",
        "official": False,
        "weight": 5,
        "keywords": [
            "droit algerien", "article", "conseil", "contentieux", "procedure",
            "قانون جزائري", "مقال", "استشارة", "نزاع", "إجراء",
        ],
        "note": {
            "ar": "مقالات ومحتوى قانوني جزائري.",
            "fr": "Articles et contenus juridiques algériens.",
            "en": "Algerian legal articles and content.",
        },
    },
    {
        "id": "soslawdz",
        "names": {
            "ar": "سو سو لو دي زد",
            "fr": "SOS Law DZ",
            "en": "SOS Law DZ",
        },
        "domain": "soslawdz.com",
        "url": "https://soslawdz.com/",
        "category": "legal_aid",
        "official": False,
        "weight": 5,
        "keywords": [
            "aide", "assistance", "avocat", "conseil", "gratuit", "urgence",
            "مساعدة", "استشارة", "محام", "مجاني", "استعجال",
        ],
        "note": {
            "ar": "مساعدة واستشارات قانونية.",
            "fr": "Assistance et consultations juridiques.",
            "en": "Legal assistance and consultations.",
        },
    },
    {
        "id": "doulani",
        "names": {
            "ar": "دولاني ومحامون",
            "fr": "Doulani & Associés",
            "en": "Doulani Law",
        },
        "domain": "doulani.ranobit.dz",
        "url": "https://doulani.ranobit.dz/",
        "category": "doctrine",
        "official": False,
        "weight": 4,
        "keywords": [
            "cabinet", "avocat", "affaires", "contentieux", "conseil",
            "مكتب محاماة", "محام", "أعمال", "نزاع", "استشارة",
        ],
        "note": {
            "ar": "منشورات ومقالات مكتب محاماة.",
            "fr": "Publications d'un cabinet d'avocats.",
            "en": "Law-firm publications.",
        },
    },
    {
        "id": "unoa",
        "names": {
            "ar": "الاتحاد الوطني للموثقين",
            "fr": "Union nationale des notaires (UNOA)",
            "en": "National Notaries Union",
        },
        "domain": "unoa.dz",
        "url": "https://www.unoa.dz/",
        "category": "notary",
        "official": True,
        "weight": 7,
        "keywords": [
            "notaire", "acte notarie", "vente", "donation", "succession", "hypotheque",
            "موثق", "عقد توثيقي", "بيع", "هبة", "ميراث", "رهن",
        ],
        "note": {
            "ar": "التوثيق والعقود الرسمية.",
            "fr": "Notariat et actes authentiques.",
            "en": "Notarial acts and deeds.",
        },
    },
    {
        "id": "esm",
        "names": {
            "ar": "المدرسة العليا للقضاء",
            "fr": "École supérieure de la magistrature",
            "en": "Higher School of Magistracy",
        },
        "domain": "esm.dz",
        "url": "https://www.esm.dz/",
        "category": "academic",
        "official": True,
        "weight": 5,
        "keywords": [
            "magistrature", "formation", "juge", "recherche", "publication",
            "قضاء", "تكوين", "قاضي", "بحث", "منشور",
        ],
        "note": {
            "ar": "تكوين القضاة والمنشورات القضائية.",
            "fr": "Formation des magistrats et publications.",
            "en": "Judicial training and publications.",
        },
    },
    {
        "id": "cour_comptes",
        "names": {
            "ar": "مجلس المحاسبة",
            "fr": "Cour des comptes",
            "en": "Court of Auditors",
        },
        "domain": "ccomptes.org.dz",
        "url": "https://www.ccomptes.org.dz/",
        "category": "oversight",
        "official": True,
        "weight": 6,
        "keywords": [
            "comptes", "audit", "finances publiques", "marches publics", "budget",
            "محاسبة", "تدقيق", "مالية عمومية", "صفقات", "ميزانية",
        ],
        "note": {
            "ar": "تقارير الرقابة على المالية العمومية.",
            "fr": "Rapports de contrôle des finances publiques.",
            "en": "Public-finance audit reports.",
        },
    },
    {
        "id": "cnest",
        "names": {
            "ar": "المجلس الوطني الاقتصادي والاجتماعي",
            "fr": "Conseil national économique et social",
            "en": "National Economic and Social Council",
        },
        "domain": "crnest.dz",
        "url": "https://www.crnest.dz/",
        "category": "oversight",
        "official": True,
        "weight": 4,
        "keywords": [
            "economie", "social", "rapport", "emploi", "developpement",
            "اقتصاد", "اجتماعي", "تقرير", "تشغيل", "تنمية",
        ],
        "note": {
            "ar": "تقارير اقتصادية واجتماعية.",
            "fr": "Rapports économiques et sociaux.",
            "en": "Economic and social reports.",
        },
    },
    {
        "id": "cnrc",
        "names": {
            "ar": "المركز الوطني للسجل التجاري",
            "fr": "Centre national du registre du commerce",
            "en": "National Trade Registry",
        },
        "domain": "cnrc.org.dz",
        "url": "https://www.cnrc.org.dz/",
        "category": "registry",
        "official": True,
        "weight": 8,
        "keywords": [
            "societe", "registre", "commerce", "sarl", "eurl", "immatriculation", "entreprise",
            "شركة", "سجل تجاري", "تجارة", "ذات مسؤولية محدودة", "تسجيل", "مؤسسة",
        ],
        "note": {
            "ar": "السجل التجاري وتسجيل الشركات.",
            "fr": "Registre du commerce et immatriculation des sociétés.",
            "en": "Trade registry and company registration.",
        },
    },
    {
        "id": "sidjilcom",
        "names": {
            "ar": "سجل كوم — بوابة السجل التجاري",
            "fr": "Sidjilcom — portail du registre du commerce",
            "en": "Sidjilcom — trade registry portal",
        },
        "domain": "sidjilcom.cnrc.dz",
        "url": "https://sidjilcom.cnrc.dz/",
        "category": "registry",
        "official": True,
        "weight": 8,
        "keywords": [
            "extrait", "registre", "immatriculation", "societe", "sidjilcom",
            "مستخرج", "سجل", "تسجيل", "شركة", "سجل تجاري",
        ],
        "note": {
            "ar": "خدمات السجل التجاري والمستخرجات.",
            "fr": "Services et extraits du registre du commerce.",
            "en": "Trade-registry services and extracts.",
        },
    },
    {
        "id": "inapi",
        "names": {
            "ar": "المعهد الوطني الجزائري للملكية الصناعية",
            "fr": "INAPI — propriété industrielle",
            "en": "INAPI — industrial property",
        },
        "domain": "inapi.org",
        "url": "https://www.inapi.org/",
        "category": "ip",
        "official": True,
        "weight": 8,
        "keywords": [
            "marque", "brevet", "propriete intellectuelle", "dessin", "modele", "inapi",
            "علامة", "براءة", "ملكية فكرية", "رسم", "نموذج", "اختراع",
        ],
        "note": {
            "ar": "العلامات والبراءات والملكية الصناعية.",
            "fr": "Marques, brevets et propriété industrielle.",
            "en": "Trademarks, patents and industrial property.",
        },
    },
]

CATEGORY_LABELS: Dict[str, Dict[str, str]] = {
    "legislation": {"ar": "التشريع", "fr": "Législation", "en": "Legislation"},
    "judiciary": {"ar": "القضاء", "fr": "Juridiction", "en": "Judiciary"},
    "constitutional": {"ar": "الدستوري", "fr": "Constitutionnel", "en": "Constitutional"},
    "ministry": {"ar": "وزارة العدل", "fr": "Ministère", "en": "Ministry"},
    "penal": {"ar": "العقوبات", "fr": "Pénitentiaire", "en": "Penal"},
    "academic": {"ar": "أكاديمي", "fr": "Académique", "en": "Academic"},
    "doctrine": {"ar": "الفقه", "fr": "Doctrine", "en": "Doctrine"},
    "library": {"ar": "مكتبة", "fr": "Bibliothèque", "en": "Library"},
    "legal_aid": {"ar": "مساعدة قانونية", "fr": "Aide juridique", "en": "Legal aid"},
    "notary": {"ar": "التوثيق", "fr": "Notariat", "en": "Notary"},
    "oversight": {"ar": "رقابة", "fr": "Contrôle", "en": "Oversight"},
    "registry": {"ar": "السجل التجاري", "fr": "Registre", "en": "Registry"},
    "ip": {"ar": "الملكية الفكرية", "fr": "Propriété intellectuelle", "en": "Intellectual property"},
}

_BY_ID = {entry["id"]: entry for entry in SOURCES}
_ACCENT_RE = re.compile(r"[\u0300-\u036f]")


def _fold(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").lower())
    text = _ACCENT_RE.sub("", text)
    text = re.sub(r"[^\w\u0600-\u06ff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _lang(value: Optional[str]) -> str:
    code = str(value or "").strip().lower()[:2]
    return code if code in ("ar", "fr", "en") else "en"


def name_for(entry: Dict[str, Any], lang: Optional[str] = None) -> str:
    names = entry.get("names") or {}
    code = _lang(lang)
    return str(names.get(code) or names.get("en") or names.get("fr") or entry.get("domain") or "")


def category_label(entry: Dict[str, Any], lang: Optional[str] = None) -> str:
    labels = CATEGORY_LABELS.get(str(entry.get("category") or ""), {})
    code = _lang(lang)
    return str(labels.get(code) or labels.get("en") or entry.get("category") or "")


def catalog(lang: Optional[str] = None) -> List[Dict[str, Any]]:
    """Serialisable catalogue for the sources screen."""
    items: List[Dict[str, Any]] = []
    for entry in SOURCES:
        items.append(
            {
                "id": entry["id"],
                "name": name_for(entry, lang),
                "names": dict(entry.get("names") or {}),
                "domain": entry["domain"],
                "url": entry["url"],
                "category": entry["category"],
                "category_label": category_label(entry, lang),
                "official": bool(entry.get("official")),
                "weight": int(entry.get("weight") or 5),
                "note": str((entry.get("note") or {}).get(_lang(lang)) or (entry.get("note") or {}).get("en") or ""),
            }
        )
    items.sort(key=lambda item: (-item["weight"], item["name"]))
    return items


def official_domains() -> List[str]:
    seen: List[str] = []
    for entry in SOURCES:
        domain = str(entry["domain"]).lower()
        if domain and domain not in seen:
            seen.append(domain)
    return seen


def _host(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower().strip(".")
    except Exception:
        return ""
    if host.startswith("www."):
        host = host[4:]
    return host


def source_for_domain(domain: str) -> Optional[Dict[str, Any]]:
    host = str(domain or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    for entry in SOURCES:
        candidate = str(entry["domain"]).lower()
        if host == candidate or host.endswith("." + candidate):
            return entry
    return None


def source_for_url(url: str) -> Optional[Dict[str, Any]]:
    return source_for_domain(_host(url))


def matches_domain(host: str, domain: str) -> bool:
    host = str(host or "").lower().strip(".")
    domain = str(domain or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host == domain or host.endswith("." + domain)


def is_official_url(url: str) -> bool:
    entry = source_for_url(url)
    return bool(entry and entry.get("official"))


def pick_sources(
    question: str,
    lang: Optional[str] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Rank sources by keyword overlap with the question.

    The two legislation entries are always included first (every legal answer
    needs the governing text), then the best matching specialised sites.
    """
    text = _fold(question)
    tokens = set(text.split())
    scored: List[Tuple[float, Dict[str, Any]]] = []
    for entry in SOURCES:
        score = float(entry.get("weight") or 5) * 0.35
        for keyword in entry.get("keywords") or []:
            folded = _fold(keyword)
            if not folded:
                continue
            if " " in folded:
                if folded in text:
                    score += 4.0
            elif folded in tokens:
                score += 2.0
            elif folded and folded in text:
                score += 1.0
        if entry.get("category") == "legislation":
            score += 6.0
        scored.append((score, entry))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    chosen: List[Dict[str, Any]] = []
    seen_domains = set()
    for _score, entry in scored:
        domain = str(entry["domain"])
        if domain in seen_domains:
            continue
        seen_domains.add(domain)
        chosen.append(entry)
        if len(chosen) >= max(1, limit):
            break
    return chosen


def search_queries(
    question: str,
    lang: Optional[str] = None,
    limit: int = 6,
    country: Optional[str] = None,
) -> List[Tuple[str, Optional[str]]]:
    """Return ``(query, source_id)`` pairs for the deep-research search step.

    ``country`` is the member's jurisdiction (ISO code or label). The curated
    ``site:`` picks below are Algerian, so they are only used when the resolved
    jurisdiction is Algeria; any other country is searched generically in its
    own name.
    """
    base = re.sub(r"\s+", " ", str(question or "")).strip(" ?!.,;:")
    base = base[:180]
    if not base:
        return []
    info = jurisdiction.resolve(country, base)
    picks = pick_sources(base, lang, limit=max(2, limit)) if info["curated"] else []
    queries: List[Tuple[str, Optional[str]]] = [(base, None)]
    suffix = jurisdiction.country_name(info["code"], _lang(lang)) or "Algeria"
    queries.append((f"{base} {suffix} loi texte", None))
    for entry in picks:
        domain = str(entry["domain"])
        queries.append((f"site:{domain} {base}", str(entry["id"])))
        if len(queries) >= limit:
            break
    return queries


def domain_names() -> Dict[str, Dict[str, str]]:
    """Mapping ``domain -> {ar, fr, en}`` used to label a downloaded page."""
    mapping: Dict[str, Dict[str, str]] = {}
    for entry in SOURCES:
        mapping[str(entry["domain"]).lower()] = dict(entry.get("names") or {})
    return mapping


def all_domains() -> Iterable[str]:
    return official_domains()
