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
        "id": "law_dz",
        "names": {"ar": "Law-DZ", "fr": "Law-DZ", "en": "Law-DZ"},
        "domain": "law-dz.net",
        "url": "https://www.law-dz.net/",
        "category": "legislation_reference",
        "official": False,
        "weight": 5,
        "keywords": ["law dz", "texte", "code", "loi", "قانون", "مدونة", "نص"],
        "note": {"ar": "مرجع قانوني عام للاطلاع؛ يراعى التحقق في الجريدة الرسمية.", "fr": "Référence juridique générale à vérifier au Journal officiel.", "en": "General legal reference; verify against the Official Gazette."},
    },
    {
        "id": "police_algeria",
        "names": {"ar": "الشرطة الجزائرية", "fr": "Police nationale", "en": "Algerian Police"},
        "domain": "dgsn.dz",
        "url": "https://www.dgsn.dz/",
        "category": "public_service",
        "official": True,
        "weight": 7,
        "keywords": ["police", "sécurité", "casier", "permis", "شرطة", "أمن", "حالة"],
        "note": {"ar": "الخدمات والإجراءات الأمنية.", "fr": "Services et procédures de la police.", "en": "Police services and procedures."},
    },
    {
        "id": "public_service",
        "names": {"ar": "المديرية العامة للوظيفة العمومية", "fr": "Direction générale de la fonction publique", "en": "Public Service Directorate"},
        "domain": "dgfp.gov.dz",
        "url": "http://www.dgfp.gov.dz/",
        "category": "public_administration",
        "official": True,
        "weight": 7,
        "keywords": ["fonction publique", "recrutement", "statut", "concours", "موظف", "وظيفة عمومية", "مسابقات"],
        "note": {"ar": "القواعد الإدارية والوظيفة العمومية.", "fr": "Règles de la fonction publique.", "en": "Public-service rules."},
    },
    {
        "id": "waqfeya",
        "names": {"ar": "المكتبة الوقفية", "fr": "Bibliothèque waqfeya", "en": "Waqfeya Library"},
        "domain": "waqfeya.com",
        "url": "https://www.waqfeya.com/",
        "category": "reference_library",
        "official": False,
        "weight": 4,
        "keywords": ["ouvrage", "livre", "bibliothèque", "كتاب", "مكتبة", "بحث"],
        "note": {"ar": "مكتبة مرجعية عامة.", "fr": "Bibliothèque de référence générale.", "en": "General reference library."},
    },
    {
        "id": "juridical_dictionary",
        "names": {"ar": "قاموس قانوني", "fr": "Dictionnaire juridique", "en": "Legal Dictionary"},
        "domain": "dictionnaire-juridique.com",
        "url": "https://www.dictionnaire-juridique.com/",
        "category": "legal_dictionary",
        "official": False,
        "weight": 4,
        "keywords": ["définition", "terme", "dictionnaire", "تعريف", "مصطلح", "قاموس"],
        "note": {"ar": "تعريف المصطلحات القانونية.", "fr": "Définitions des termes juridiques.", "en": "Definitions of legal terms."},
    },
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
        "always": True,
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
        "always": True,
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
            "famille", "mariage", "divorce", "garde", "pension alimentaire",
            "succession", "nationalite", "etat civil",
            "إجراء", "محكمة", "عدالة", "وزارة العدل", "سجل", "وثيقة",
            "الأسرة", "زواج", "طلاق", "حضانة", "نفقة", "ميراث", "جنسية",
            "الحالة المدنية",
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
    {
        "id": "ora_constantine",
        "names": {
            "ar": "منظمة المحامين لناحية قسنطينة",
            "fr": "Ordre des avocats de Constantine",
            "en": "Constantine Bar Association",
        },
        "domain": "oraconstantine.com",
        "url": "https://oraconstantine.com/",
        "category": "legal_aid",
        "official": True,
        "weight": 7,
        "keywords": [
            "avocat", "barreau", "constantine", "ordre des avocats",
            "assistance judiciaire", "aide juridictionnelle", "tableau",
            "honoraires", "deontologie", "procedure", "محام", "منظمة المحامين",
            "قسنطينة", "جدول المحامين", "مساعدة قضائية", "أتعاب", "أخلاقيات",
            "إجراء",
        ],
        "note": {
            "ar": "منصة منظمة المحامين بقسنطينة: القوانين، المساعدة القضائية، جدول المحامين والخدمات القضائية.",
            "fr": "Plateforme du barreau de Constantine : lois, aide juridictionnelle, tableau et services judiciaires.",
            "en": "Constantine bar platform: laws, legal aid, roll of lawyers and court services.",
        },
    },
    {
        "id": "elmouhami",
        "names": {
            "ar": "موقع المحامي — الثقافة القانونية",
            "fr": "El Mouhami — droit algérien",
            "en": "El Mouhami — Algerian law",
        },
        "domain": "elmouhami.com",
        "aliases": ["elmouhami.dz"],
        "url": "https://elmouhami.com/",
        "category": "library",
        "official": False,
        "weight": 7,
        "keywords": [
            "code", "loi", "jurisprudence", "famille", "mariage", "divorce",
            "garde", "pension", "succession", "heritage", "nationalite",
            "قانون الأسرة", "زواج", "طلاق", "حضانة", "نفقة", "ميراث",
            "جنسية", "قرارات قضائية", "مقالات قانونية", "مذكرات", "مدونة",
            "قانون", "اجتهاد",
        ],
        "note": {
            "ar": "نصوص القوانين الجزائرية، قرارات قضائية، قانون الأسرة ومقالات وشرح قانوني.",
            "fr": "Textes de lois algériennes, décisions de justice, droit de la famille et analyses.",
            "en": "Algerian statutes, court decisions, family law and legal commentary.",
        },
    },
    {
        "id": "barreau_alger",
        "names": {
            "ar": "منظمة محامي الجزائر",
            "fr": "Ordre des avocats d'Alger",
            "en": "Algiers Bar Association",
        },
        "domain": "barreau-alger.org",
        "url": "https://www.barreau-alger.org/",
        "category": "legal_aid",
        "official": True,
        "weight": 7,
        "keywords": [
            "avocat", "barreau", "ordre", "assistance judiciaire",
            "aide juridictionnelle", "deontologie", "tableau", "محام",
            "منظمة المحامين", "الجزائر", "مساعدة قضائية", "أخلاقيات", "جدول",
        ],
        "note": {
            "ar": "منظمة محامي الجزائر: المساعدة القضائية، أخلاقيات المهنة والخدمات.",
            "fr": "Barreau d'Alger : aide juridictionnelle, déontologie et services.",
            "en": "Algiers bar: legal aid, professional ethics and services.",
        },
    },
    {
        "id": "juricaf",
        "names": {
            "ar": "جوريكاڤ — اجتهاد المحاكم العليا",
            "fr": "Juricaf — jurisprudence des cours suprêmes",
            "en": "Juricaf — supreme court case law",
        },
        "domain": "juricaf.org",
        "url": "https://juricaf.org/",
        "category": "judiciary",
        "official": False,
        "weight": 6,
        "keywords": [
            "jurisprudence", "cour supreme", "cassation", "arret", "pourvoi",
            "decision", "اجتهاد", "المحكمة العليا", "قرار", "نقض", "طعن",
        ],
        "note": {
            "ar": "قاعدة اجتهادات المحاكم العليا في البلدان الفرنكوفونية.",
            "fr": "Base de jurisprudence des cours suprêmes francophones.",
            "en": "Case-law database of francophone supreme courts.",
        },
    },
    {
        "id": "droit_afrique",
        "names": {
            "ar": "قانون إفريقيا — النصوص الموحدة",
            "fr": "Droit-Afrique — textes consolidés",
            "en": "Droit-Afrique — consolidated texts",
        },
        "domain": "droit-afrique.com",
        "url": "https://www.droit-afrique.com/",
        "category": "library",
        "official": False,
        "weight": 6,
        "keywords": [
            "code", "texte", "loi", "afrique", "pdf", "droit des affaires",
            "مدونة", "نصوص", "قانون", "إفريقيا", "أعمال",
        ],
        "note": {
            "ar": "نصوص قانونية موحدة لبلدان إفريقية، بما فيها الجزائر.",
            "fr": "Textes juridiques consolidés de pays africains, dont l'Algérie.",
            "en": "Consolidated legal texts of African countries, including Algeria.",
        },
    },
    {
        "id": "mfdgi",
        "names": {
            "ar": "المديرية العامة للضرائب",
            "fr": "Direction générale des impôts",
            "en": "General Tax Directorate",
        },
        "domain": "mfdgi.gov.dz",
        "url": "https://www.mfdgi.gov.dz/",
        "category": "tax",
        "official": True,
        "weight": 8,
        "keywords": [
            "impot", "impots", "fiscal", "fiscalite", "taxe", "tva", "irg",
            "ibs", "ifu", "cadastre", "contribution", "declaration",
            "ضريبة", "ضرائب", "جباية", "رسوم", "تصريح", "طابع", "وعاء",
        ],
        "note": {
            "ar": "قانون الضرائب والإجراءات الجبائية والتصريحات.",
            "fr": "Code des impôts, procédures fiscales et déclarations.",
            "en": "Tax code, tax procedures and filings.",
        },
    },
    {
        "id": "cnas",
        "names": {
            "ar": "الصندوق الوطني للتأمينات الاجتماعية للعمال الأجراء",
            "fr": "CNAS — sécurité sociale des salariés",
            "en": "CNAS — employees' social security",
        },
        "domain": "cnas.dz",
        "url": "https://www.cnas.dz/",
        "category": "social",
        "official": True,
        "weight": 7,
        "keywords": [
            "securite sociale", "assurance sociale", "retraite", "maladie",
            "maternite", "accident du travail", "allocation", "cotisation",
            "ضمان اجتماعي", "تأمين اجتماعي", "تقاعد", "مرض", "أمومة",
            "حادث عمل", "تعويض", "اشتراك",
        ],
        "note": {
            "ar": "التأمينات الاجتماعية للأجراء: التقاعد، المرض، الأمومة وحوادث العمل.",
            "fr": "Sécurité sociale des salariés : retraite, maladie, maternité, accidents du travail.",
            "en": "Employees' social security: pensions, sickness, maternity and work accidents.",
        },
    },
    {
        "id": "casnos",
        "names": {
            "ar": "الصندوق الوطني للضمان الاجتماعي لغير الأجراء",
            "fr": "CASNOS — sécurité sociale des non-salariés",
            "en": "CASNOS — self-employed social security",
        },
        "domain": "casnos.dz",
        "url": "https://www.casnos.dz/",
        "category": "social",
        "official": True,
        "weight": 6,
        "keywords": [
            "casnos", "non salarie", "independant", "commercant",
            "profession liberale", "retraite", "cotisation", "تقاعد",
            "غير أجير", "مستقل", "تاجر", "مهنة حرة", "اشتراك",
        ],
        "note": {
            "ar": "الضمان الاجتماعي لغير الأجراء والمهن الحرة.",
            "fr": "Sécurité sociale des non-salariés et professions libérales.",
            "en": "Social security for self-employed and liberal professions.",
        },
    },
    {
        "id": "cnr",
        "names": {
            "ar": "الصندوق الوطني للتقاعد",
            "fr": "CNR — caisse nationale des retraites",
            "en": "CNR — national pension fund",
        },
        "domain": "cnr.dz",
        "url": "https://www.cnr.dz/",
        "category": "social",
        "official": True,
        "weight": 7,
        "keywords": [
            "retraite", "pension", "cnr", "calcul", "carriere", "releve",
            "cotisation", "age de depart", "liquidation", "تقاعد", "معاش",
            "حساب", "المسار المهني", "اشتراك", "تصفية الحقوق",
        ],
        "note": {
            "ar": "حساب التقاعد، شروط السن والاشتراك وتصفية الحقوق.",
            "fr": "Calcul de la retraite, conditions d'âge et de cotisation, liquidation.",
            "en": "Pension calculation, age and contribution conditions, benefits.",
        },
    },
    {
        "id": "interieur",
        "names": {
            "ar": "وزارة الداخلية والجماعات المحلية",
            "fr": "Ministère de l'Intérieur",
            "en": "Ministry of the Interior",
        },
        "domain": "interieur.gov.dz",
        "url": "https://www.interieur.gov.dz/",
        "category": "ministry",
        "official": True,
        "weight": 7,
        "keywords": [
            "etat civil", "nationalite", "association", "passeport",
            "carte nationale", "wilaya", "commune", "immigration", "elections",
            "الحالة المدنية", "الجنسية", "جمعية", "جواز سفر", "بطاقة وطنية",
            "ولاية", "بلدية", "هجرة", "انتخابات",
        ],
        "note": {
            "ar": "الحالة المدنية، الجنسية، الجمعيات والجماعات المحلية.",
            "fr": "État civil, nationalité, associations et collectivités locales.",
            "en": "Civil status, nationality, associations and local government.",
        },
    },
    {
        "id": "sante",
        "names": {
            "ar": "وزارة الصحة",
            "fr": "Ministère de la Santé",
            "en": "Ministry of Health",
        },
        "domain": "sante.gov.dz",
        "url": "https://www.sante.gov.dz/",
        "category": "ministry",
        "official": True,
        "weight": 6,
        "keywords": [
            "sante", "hopital", "medecin", "pharmacie", "medicament",
            "assurance maladie", "الصحة", "مستشفى", "طبيب", "صيدلية",
            "دواء", "مرض",
        ],
        "note": {
            "ar": "التشريع الصحي، الأدوية والمؤسسات الاستشفائية.",
            "fr": "Législation sanitaire, médicaments et établissements de santé.",
            "en": "Health legislation, medicines and health institutions.",
        },
    },
    {
        "id": "banque_algerie",
        "names": {
            "ar": "بنك الجزائر",
            "fr": "Banque d'Algérie",
            "en": "Bank of Algeria",
        },
        "domain": "bank-of-algeria.dz",
        "url": "https://www.bank-of-algeria.dz/",
        "category": "finance",
        "official": True,
        "weight": 7,
        "keywords": [
            "banque", "bancaire", "credit", "change", "monnaie",
            "financement", "taux", "بنك", "مصرف", "قرض", "صرف", "عملة",
            "تمويل", "فائدة",
        ],
        "note": {
            "ar": "القانون البنكي، تنظيم الصرف والسياسة النقدية.",
            "fr": "Droit bancaire, réglementation des changes et politique monétaire.",
            "en": "Banking law, exchange regulations and monetary policy.",
        },
    },
    {
        "id": "cosob",
        "names": {
            "ar": "لجنة تنظيم عمليات البورصة",
            "fr": "COSOB — bourse et marchés financiers",
            "en": "COSOB — stock exchange regulator",
        },
        "domain": "cosob.org",
        "url": "https://www.cosob.org/",
        "category": "finance",
        "official": True,
        "weight": 6,
        "keywords": [
            "bourse", "valeurs mobilieres", "opcvm", "marche financier",
            "investissement", "بورصة", "أوراق مالية", "استثمار", "سوق مالي",
        ],
        "note": {
            "ar": "تنظيم البورصة والاستثمار المالي.",
            "fr": "Régulation de la bourse et de l'investissement financier.",
            "en": "Stock exchange and financial investment regulation.",
        },
    },
    {
        "id": "cna",
        "names": {
            "ar": "المجلس الوطني للتأمينات",
            "fr": "Conseil national des assurances",
            "en": "National Insurance Council",
        },
        "domain": "cna.dz",
        "url": "https://www.cna.dz/",
        "category": "insurance",
        "official": True,
        "weight": 6,
        "keywords": [
            "assurance", "assurances", "sinistre", "police", "indemnisation",
            "risque", "تأمين", "حادث", "تعويض", "وثيقة تأمين", "خطر",
        ],
        "note": {
            "ar": "قانون التأمينات والتعويض عن الأضرار.",
            "fr": "Droit des assurances et indemnisation des sinistres.",
            "en": "Insurance law and claims compensation.",
        },
    },
    {
        "id": "caci",
        "names": {
            "ar": "غرفة التجارة والصناعة",
            "fr": "Chambre algérienne de commerce et d'industrie",
            "en": "Algerian Chamber of Commerce and Industry",
        },
        "domain": "caci.dz",
        "url": "https://www.caci.dz/",
        "category": "registry",
        "official": True,
        "weight": 6,
        "keywords": [
            "chambre de commerce", "entreprise", "arbitrage", "mediation",
            "import", "export", "commerce exterieur", "غرفة التجارة",
            "مؤسسة", "تحكيم", "وساطة", "استيراد", "تصدير", "تجارة خارجية",
        ],
        "note": {
            "ar": "خدمات المؤسسات، التحكيم والوساطة والتجارة الخارجية.",
            "fr": "Services aux entreprises, arbitrage, médiation et commerce extérieur.",
            "en": "Business services, arbitration, mediation and foreign trade.",
        },
    },
    {
        "id": "lexalgeria",
        "names": {
            "ar": "ليكس الجزائر — قانون الأعمال",
            "fr": "LexAlgeria — droit des affaires",
            "en": "LexAlgeria — business law",
        },
        "domain": "lexalgeria.com",
        "url": "https://www.lexalgeria.com/",
        "category": "doctrine",
        "official": False,
        "weight": 5,
        "keywords": [
            "affaires", "societes", "investissement", "contrat", "commercial",
            "droit des affaires", "أعمال", "شركات", "استثمار", "عقد", "تجاري",
        ],
        "note": {
            "ar": "تحليلات في قانون الأعمال والاستثمار.",
            "fr": "Analyses en droit des affaires et de l'investissement.",
            "en": "Business and investment law analysis.",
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
    "tax": {"ar": "الضرائب", "fr": "Fiscalité", "en": "Tax"},
    "social": {"ar": "الضمان الاجتماعي", "fr": "Sécurité sociale", "en": "Social security"},
    "finance": {"ar": "المالية", "fr": "Finance", "en": "Finance"},
    "insurance": {"ar": "التأمين", "fr": "Assurance", "en": "Insurance"},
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
        for domain in _entry_domains(entry):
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


def _entry_domains(entry: Dict[str, Any]) -> List[str]:
    """Primary domain first, then any aliases the site is also known by."""
    domains = [str(entry["domain"]).lower()]
    for alias in entry.get("aliases") or []:
        value = str(alias).lower().strip(".")
        if value:
            domains.append(value)
    return domains


def source_for_domain(domain: str) -> Optional[Dict[str, Any]]:
    host = str(domain or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    for entry in SOURCES:
        for candidate in _entry_domains(entry):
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
        if entry.get("always"):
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
        for domain in _entry_domains(entry):
            mapping[domain] = dict(entry.get("names") or {})
    return mapping


def all_domains() -> Iterable[str]:
    return official_domains()
