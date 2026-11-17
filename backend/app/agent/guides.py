"""Document templates and guided procedures grounded in Algerian law.

Kanonix publishes fill-in templates whose clauses carry a legal basis, plus
step-by-step administrative procedures.  Ostade's offline equivalent is a
small curated catalogue: each clause names the real instrument and, where the
provision is available in the bundled consolidated texts, its exact article.
Article numbers used here were checked against those texts; nothing is invented.

The match is intentionally conservative: a template or procedure is offered
only when the message carries an explicit intent ("modèle", "قالب", "how to",
"خطوات", …) together with a subject term.  Ordinary legal questions keep using
the normal answer pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from app.agent import legal_refs
from app.agent.knowledge import DISCLAIMER, JORADP

_TEMPLATE_INTENT = (
    "نموذج", "نماذج", "قالب", "صيغة", "modèle", "modele", "modeles",
    "template", "formulaire", "sample", "draft",
)
_PROCEDURE_INTENT = (
    "كيفية", "خطوات", "إجراءات", "طريقة", "procédure",
    "procedure", "démarche", "demarche", "steps", "how to", "how do i",
    "comment faire", "comment proceder", "comment procéder",
)


def _basis(code: str, article: str) -> Dict[str, Any]:
    """A verified article citation with its real source URL."""
    catalogue = legal_refs._BY_KEY[code]
    index = legal_refs._part_index_for(catalogue, article)
    return {
        "code": code,
        "article": article,
        "instrument": catalogue["instrument"]["fr"],
        "instrument_ar": catalogue["instrument"]["ar"],
        "publisher": catalogue["publisher"]["en"],
        "url": catalogue["parts"][index]["url"],
    }


TEMPLATES: List[Dict[str, Any]] = [
    {
        "id": "mise_en_demeure",
        "titles": {
            "ar": "إعذار رسمي بالتنفيذ",
            "fr": "Mise en demeure de remplir un contrat",
            "en": "Formal notice to perform a contract",
        },
        "keywords": [
            "mise en demeure", "demande", "contrat", "inexécution", "paiement",
            "اعذار", "إعذار", "تنفيذ", "عقد", "notice", "breach",
        ],
        "fields": {
            "ar": ["اسم المرسل وعنوانه", "اسم المرسل إليه وعنوانه", "تاريخ العقد وموضوعه", "الالتزام المطلوب تنفيذه", "الأجل الممنوح"],
            "fr": ["Nom et adresse de l'expéditeur", "Nom et adresse du destinataire", "Date et objet du contrat", "Obligation à exécuter", "Délai accordé"],
            "en": ["Sender name and address", "Recipient name and address", "Contract date and subject", "Obligation to perform", "Deadline granted"],
        },
        "basis": [_basis("civil", "59"), _basis("civil", "106")],
        "clauses": [
            {
                "heading": {"ar": "التعريف بالطرفين", "fr": "Identification des parties", "en": "Identification of the parties"},
                "text": {
                    "ar": "أنا، [الاسم]، المقيم في [العنوان)، أُوجّه هذا الإعذار إلى [الاسم]، المقيم في [العنوان].",
                    "fr": "Je soussigné(e) [nom], demeurant à [adresse], adresse la présente mise en demeure à [nom], demeurant à [adresse].",
                    "en": "I, [name], of [address], address this formal notice to [name], of [address].",
                },
            },
            {
                "heading": {"ar": "الوقائع والأساس", "fr": "Rappel des faits et fondement", "en": "Background and basis"},
                "text": {
                    "ar": "بموجب العقد المبرم في [التاريخ]، التزمتم بـ [الالتزام]. وبينما يرتبط العقد بالرضا المتبادل ويُعدّ قانونَ الطرفين، لم يتم التنفيذ حتى تاريخه.",
                    "fr": "Aux termes du contrat conclu le [date], vous vous êtes engagé(e) à [obligation]. Le contrat, formé par l'échange des volontés, fait la loi des parties ; or l'exécution n'a pas eu lieu à ce jour.",
                    "en": "Under the contract concluded on [date], you undertook to [obligation]. A contract formed by exchanged consent binds the parties, yet performance has not taken place.",
                },
            },
            {
                "heading": {"ar": "المطالبة والأجل", "fr": "Sommation et délai", "en": "Demand and deadline"},
                "text": {
                    "ar": "أطالبكم بتنفيذ الالتزام خلال [الأجل] من استلام هذا الإعذار، وإلا لجأتُ إلى الإجراءات القضائية المترتبة على الإخلال، مع تحفّظي على التعويض.",
                    "fr": "Je vous somme d'exécuter dans un délai de [délai] à compter de la réception, faute de quoi je saisirai la juridiction compétente et réclamerai réparation, sous réserve de tous mes droits.",
                    "en": "I require performance within [deadline] of receipt; failing that I will refer the matter to the competent court and claim damages, without prejudice to my rights.",
                },
            },
        ],
    },
    {
        "id": "contrat_travail_cdd",
        "titles": {
            "ar": "عقد عمل محدد المدة (CDD)",
            "fr": "Contrat de travail à durée déterminée",
            "en": "Fixed-term employment contract",
        },
        "keywords": [
            "contrat de travail", "cdd", "عقد عمل", "employment", "فترة تجربة",
            " probation", " licenciement", "تسريح", "salaire", "أجر",
        ],
        "fields": {
            "ar": ["اسم المستخدم وعنوانه", "اسم العامل ورقمه الوطني", "المسمى الوظيفي ومكان العمل", "مدة العقد وتاريخ البدء", "الأجر وفترة التجربة"],
            "fr": ["Nom et adresse de l'employeur", "Nom du travailleur et numéro national", "Fonction et lieu de travail", "Durée et date de début", "Salaire et période d'essai"],
            "en": ["Employer name and address", "Worker name and national number", "Position and workplace", "Term and start date", "Wage and probation period"],
        },
        "basis": [
            _basis("travail", "6"),
            _basis("travail", "20"),
            _basis("travail", "73"),
        ],
        "clauses": [
            {
                "heading": {"ar": "نوع العقد والمدة", "fr": "Type et durée du contrat", "en": "Type and term"},
                "text": {
                    "ar": "يُبرم هذا العقد لمدة محددة من [التاريخ] إلى [التاريخ]، ويخضع لأحكام القانون 90-11 المتعلق بعلاقات العمل.",
                    "fr": "Le présent contrat est conclu pour une durée déterminée du [date] au [date], sous le régime de la loi n° 90-11 relative aux relations de travail.",
                    "en": "This contract is concluded for a fixed term from [date] to [date], under Law No. 90-11 on labour relations.",
                },
            },
            {
                "heading": {"ar": "الوظيفة والأجر", "fr": "Fonction et rémunération", "en": "Duties and remuneration"},
                "text": {
                    "ar": "يُكلَّف العامل بـ [المهام] في [المكان] مقابل أجر شهري قدره [المبلغ]، مع احترام حقه في الأجر وفي ظروف عمل تكفل كرامته.",
                    "fr": "Le travailleur est affecté à [tâches] à [lieu] moyennant une rémunération mensuelle de [montant], dans le respect de son droit au salaire et à la dignité au travail.",
                    "en": "The worker is assigned to [duties] at [place] for a monthly wage of [amount], with respect for the right to pay and to dignity at work.",
                },
            },
            {
                "heading": {"ar": "فترة التجربة", "fr": "Période d'essai", "en": "Probation period"},
                "text": {
                    "ar": "تُحدَّد فترة تجربة قدرها [المدة]؛ خلالها يجوز لكل طرف إنهاء العلاقة دون إشعار مسبق أو تعويض، وفق المادة 20 من القانون 90-11.",
                    "fr": "Une période d'essai de [durée] est prévue ; pendant celle-ci, chaque partie peut résilier sans préavis ni indemnité, conformément à l'article 20 de la loi 90-11.",
                    "en": "A probation period of [duration] applies; during it either party may terminate without notice or compensation, under article 20 of Law 90-11.",
                },
            },
        ],
    },
    {
        "id": "vente_fonds_commerce",
        "titles": {
            "ar": "عقد بيع محل تجاري",
            "fr": "Contrat de vente d'un fonds de commerce",
            "en": "Sale of a business (fonds de commerce)",
        },
        "keywords": [
            "fonds de commerce", "vente", "commerce", "محل تجاري", "بيع",
            "business sale", "clientele", "goodwill", "تجارة",
        ],
        "fields": {
            "ar": ["اسم البائع والمشتري", "وصف المحل وعنوانه", "العناصر المكوّنة للمحل", "السنة وطريقة الدفع", "تاريخ النقل والشروط"],
        },
        "basis": [_basis("commerce", "110")],
        "clauses": [
            {
                "heading": {"ar": "المحل المباع", "fr": "Fonds vendu", "en": "Business sold"},
                "text": {
                    "ar": "يبيع البائع للمشتري المحل التجاري الكائن بـ [العنوان]، بما يشمل الزبائن والسمعة التجارية وعناصر الاستغلال المحددة في الكشوف المرفقة.",
                    "fr": "Le vendeur cède à l'acheteur le fonds de commerce sis à [adresse], comprenant la clientèle, l'achalandage et les éléments d'exploitation détaillés en annexe.",
                    "en": "The seller transfers to the buyer the business at [address], including the clientele, goodwill and the operating assets listed in the schedule.",
                },
            },
            {
                "heading": {"ar": "السعر والدفع", "fr": "Prix et paiement", "en": "Price and payment"},
                "text": {
                    "ar": "يُحدَّد الثمن في [المبلغ] يُؤدّى وفق [الطريقة]، مع بيان أية تأمينات مُتفق عليها.",
                    "fr": "Le prix est fixé à [montant], payable selon [modalités], avec indication des sûretés convenues.",
                    "en": "The price is [amount], payable as follows: [terms], with any agreed securities stated.",
                },
            },
            {
                "heading": {"ar": "الفسخ واسترداد العناصر", "fr": "Résolution et reprise", "en": "Termination and repossession"},
                "text": {
                    "ar": "في حالة الفسخ القضائي أو الاتفاقي للبيع، يلتزم البائع باسترداد جميع عناصر المحل التي كانت جزءاً منه، طبقاً للمادة 110 من قانون التجارة.",
                    "fr": "En cas de résolution judiciaire ou amiable de la vente, le vendeur reprend tous les éléments du fonds, conformément à l'article 110 du code de commerce.",
                    "en": "On judicial or amicable termination of the sale, the seller repossesses all elements of the business, under article 110 of the Commercial Code.",
                },
            },
        ],
    },
    {
        "id": "reglement_interieur",
        "titles": {
            "ar": "النظام الداخلي للعمل",
            "fr": "Règlement intérieur de l'entreprise",
            "en": "Internal workplace regulations",
        },
        "keywords": [
            "règlement intérieur", "reglement", "workplace rules", "نظام داخلي",
            "employeurs", "ترتيبات العمل", "discipline", "انضباط",
        ],
        "fields": {
            "ar": ["اسم المؤسسة وعدد العمال", "ساعات العمل والراحة", "قواعد الانضباط", "جهة إبداء الرأي"],
        },
        "basis": [_basis("travail", "75")],
        "clauses": [
            {
                "heading": {"ar": "النطاق", "fr": "Champ d'application", "en": "Scope"},
                "text": {
                    "ar": "يُطبَّق هذا النظام على جميع عمال المؤسسة، ويُودَع لدى مفتشية العمل بعد استيفاء إجراءات إبداء الرأي.",
                    "fr": "Le présent règlement s'applique à l'ensemble des travailleurs de l'entreprise et est déposé auprès de l'inspection du travail après avis des représentants du personnel.",
                    "en": "These rules apply to all workers of the undertaking and are filed with the labour inspectorate after consultation of worker representatives.",
                },
            },
            {
                "heading": {"ar": "مدة العمل والراحة", "fr": "Durée du travail et repos", "en": "Working time and rest"},
                "text": {
                    "ar": "تُحدَّد أوقات العمل وفق النظام القانوني، وتُنظَّم فترات الراحة بما يضمن سلامة العامل وصحته.",
                    "fr": "Le temps de travail est fixé selon les règles légales, et les temps de pause sont organisés dans le respect de la santé et de la sécurité du travailleur.",
                    "en": "Working time is set according to the legal rules, and rest breaks are organised to protect the worker's health and safety.",
                },
            },
            {
                "heading": {"ar": "الأساس القانوني", "fr": "Fondement légal", "en": "Legal basis"},
                "text": {
                    "ar": "يُستند في إعداد هذا النظام إلى المادة 75 من القانون 90-11 التي تُلزم المؤسسات التي تستخدم عشرين عاملاً فأكثر بإعداد نظام داخلي وعرضه للإبداء الرأي.",
                    "fr": "Le présent règlement est établi sur le fondement de l'article 75 de la loi 90-11, qui impose aux organismes employant vingt travailleurs et plus d'élaborer un règlement intérieur et de le soumettre pour avis.",
                    "en": "These rules are drawn up under article 75 of Law 90-11, which requires undertakings employing twenty or more workers to adopt internal regulations and submit them for an opinion.",
                },
            },
        ],
    },
]

PROCEDURES: List[Dict[str, Any]] = [
    {
        "id": "divorce",
        "titles": {"ar": "إجراءات الطلاق", "fr": "Démarche de divorce", "en": "Divorce procedure"},
        "keywords": ["divorce", "طلاق", "خلع", "garde", "حضانة", "family court"],
        "basis": {
            "instrument": "Loi n° 84-11 du 9 juin 1984 portant code de la famille",
            "instrument_ar": "القانون رقم 84-11 المتضمن قانون الأسرة",
            "url": JORADP,
        },
        "documents": {
            "ar": ["عقد الزواج", "شهادات ميلاد الأطفال", "إثبات الدخل والسكن", " أي اتفاق على النفقة والحضانة"],
            "fr": ["Acte de mariage", "Actes de naissance des enfants", "Justificatifs de revenus et de logement", "Tout accord sur pension et garde"],
            "en": ["Marriage deed", "Children's birth certificates", "Proof of income and housing", "Any agreement on maintenance and custody"],
        },
        "steps": {
            "ar": [
                "راجع محامياً أو مكتب المساعدة القانونية لتحديد نوع الطلاق (اتفاق، طلب أحد الزوجين، أو خلع).",
                "قدّم عريضة إلى قسم شؤون الأسرة بالمحكمة المختصة مع المستندات الداعمة.",
                "احضر جلسة الصلح؛ يسعى القاضي إلى التوفيق قبل الفصل.",
                "بعد الحكم، اتبع إجراءات النفقة والحضانة وأبلّغ الحالة المدنية.",
            ],
            "fr": [
                "Consultez un avocat ou un bureau d'aide juridique pour choisir le type de divorce (consentement, demande d'un époux ou khul').",
                "Déposez une requête devant la section des affaires familiales du tribunal compétent avec les pièces jointes.",
                "Assistez à l'audience de conciliation ; le juge tente généralement le rapprochement avant de statuer.",
                "Après le jugement, suivez les voies relatives à la pension et à la garde et faites transcrire la décision à l'état civil.",
            ],
            "en": [
                "Consult a lawyer or legal-aid office to choose the type of divorce (mutual consent, one spouse's petition, or khul').",
                "File a petition with the family affairs section of the competent court and attach the supporting documents.",
                "Attend the conciliation hearing; the judge usually attempts reconciliation before ruling.",
                "After judgment, follow up on maintenance and custody and have the decision recorded at civil status.",
            ],
        },
    },
    {
        "id": "licenciement",
        "titles": {"ar": "إجراءات التسريح من العمل", "fr": "Démarche de licenciement", "en": "Dismissal procedure"},
        "keywords": ["licenciement", "تسريح", "faute grave", "خطأ جسيم", "préavis", "إشعار"],
        "basis": {
            "instrument": "Loi n° 90-11 du 21 avril 1990 relative aux relations de travail",
            "instrument_ar": "القانون رقم 90-11 المتعلق بعلاقات العمل",
            "url": legal_refs._BY_KEY["travail"]["parts"][0]["url"],
        },
        "documents": {
            "ar": ["عقد العمل", "الرسائل والإنذارات السابقة", "ما يثبت الخطأ المُنسوب"],
            "fr": ["Contrat de travail", "Avertissements écrits antérieurs", "Éléments prouvant le grief invoqué"],
            "en": ["Employment contract", "Previous written warnings", "Evidence of the alleged misconduct"],
        },
        "steps": {
            "ar": [
                "حدّد السبب: خطأ جسيم (المادة 73) أو سبب اقتصادي/تقني، فلكل نظام إجراءاته.",
                "وجهّ إشعاراً كتابياً يبيّن الأسباب واحترم مدة الإخطار أو أدّ بدلها.",
                "استدعِ العامل إلى مقابلة قبل القرار النهائي ووفّر له فرصة الدفاع.",
                "حرّر قرار كتابياً مسبّباً وأبلغ مفتشية العمل والجهات المختصة عند الاقتضاء.",
            ],
            "fr": [
                "Identifiez le motif : faute grave (article 73) ou motif économique/technique ; chaque régime a ses règles.",
                "Notifiez par écrit les motifs et respectez le préavis ou son indemnité.",
                "Convoquez le travailleur à un entretien préalable et permettez-lui de se défendre.",
                "Rédigez une décision écrite et motivée et informez l'inspection du travail le cas échéant.",
            ],
            "en": [
                "Identify the ground: serious misconduct (article 73) or an economic/technical reason; each has its own rules.",
                "Give written notice stating the reasons and observe the notice period or pay in lieu.",
                "Invite the worker to a pre-dismissal interview and allow a defence.",
                "Issue a written, reasoned decision and notify the labour inspectorate where required.",
            ],
        },
    },
    {
        "id": "creation_societe",
        "titles": {"ar": "تأسيس شركة تجارية", "fr": "Créer une société commerciale", "en": "Set up a commercial company"},
        "keywords": [
            "société", "شركة", "commerce", "تجارة", "registre", "سجل", "création",
            "company", "companies", "sarl", "business registration", "immatriculation",
        ],
        "basis": {
            "instrument": "Ordonnance n° 75-59 du 26 septembre 1975 portant code de commerce",
            "instrument_ar": "الأمر رقم 75-59 المتضمن قانون التجارة",
            "url": legal_refs._BY_KEY["commerce"]["parts"][0]["url"],
        },
        "documents": {
            "ar": ["عقد التأسيس والنظام الأساسي", "وثائق هوية الشركاء", "إثبات مقر الشركة", "شهادة توفر الاسم التجاري"],
            "fr": ["Acte de constitution et statuts", "Pièces d'identité des associés", "Justificatif du siège social", "Attestation de disponibilité du nom"],
            "en": ["Deed of incorporation and articles", "Partners' identity documents", "Proof of registered office", "Name availability certificate"],
        },
        "steps": {
            "ar": [
                "اختر الشكل القانوني (شركة ذات مسؤولية محدودة، شركة بالأسهم، إلخ) واحجز الاسم التجاري.",
                "حرّر عقد التأسيس والنظام الأساسي لدى الموثق عند الاقتضاء وحدّد رأس المال.",
                "أودع الوثائق وطلب التسجيل في السجل التجاري لدى المركز الوطني للسجل التجاري.",
                "استخرج بطاقة التعريف الضريبية ورقم التسجيل وافتح حساباً بنكياً للشركة.",
            ],
            "fr": [
                "Choisissez la forme juridique (SARL, SPA, etc.) et réservez la dénomination sociale.",
                "Rédigez l'acte de constitution et les statuts chez le notaire si requis, et fixez le capital.",
                "Déposez le dossier et demandez l'immatriculation au registre du commerce auprès du CNC.",
                "Obtenez l'identifiant fiscal et le numéro d'immatriculation, puis ouvrez un compte bancaire.",
            ],
            "en": [
                "Choose the legal form (LLC, joint-stock company, etc.) and reserve the company name.",
                "Draft the deed of incorporation and articles, before a notary where required, and set the capital.",
                "File the documents and register with the commercial register (CNC).",
                "Obtain the tax identification and registration number, then open a company bank account.",
            ],
        },
    },
    {
        "id": "retraite",
        "titles": {"ar": "طلب المعاش (التقاعد)", "fr": "Demande de pension de retraite", "en": "Retirement pension claim"},
        "keywords": ["retraite", "تقاعد", "معاش", "cnas", "cnr", "pension", "سن التقاعد"],
        "basis": {
            "instrument": "Caisse nationale des retraites / CNAS — régime de retraite",
            "instrument_ar": "الصندوق الوطني للتقاعد / CNAS — نظام التقاعد",
            "url": "https://www.cnr.dz/",
        },
        "documents": {
            "ar": ["بطاقة التعريف الوطنية", "شهادة العمل ومدد الخدمة", "كشوف الأجر", "شهادة عائلية"],
            "fr": ["Carte nationale d'identité", "Attestations de travail et trimestres", "Bulletins de salaire", "Fiche familiale d'état civil"],
            "en": ["National identity card", "Employment and contribution records", "Payslips", "Family status certificate"],
        },
        "steps": {
            "ar": [
                "تحقّق من بلوغ السن القانوني ومن إجمالي مدة التأمين المطلوبة.",
                "اجمع شهادات العمل وكشوف الأجر من المستخدم أو من CNAS.",
                "ودّع ملف الطلب لدى وكالة CNAS/CNR المختصة وتابع رقم الملف.",
                "بعد البت، راجع قرار المعاش وأي تسوية أو مكافأة مستحقة.",
            ],
            "fr": [
                "Vérifiez l'âge légal et la durée totale d'assurance requise.",
                "Rassemblez les attestations de travail et bulletins de salaire auprès de l'employeur ou de la CNAS.",
                "Déposez le dossier à l'agence CNAS/CNR compétente et suivez votre numéro de dossier.",
                "Après décision, vérifiez le montant de la pension et tout rappel ou indemnité dû.",
            ],
            "en": [
                "Check the legal retirement age and the total contribution period required.",
                "Collect employment certificates and payslips from the employer or CNAS.",
                "File the claim with the competent CNAS/CNR office and track your file number.",
                "After the decision, verify the pension amount and any arrears or lump sum due.",
            ],
        },
    },
]


def _hit(text: str, terms: Sequence[str]) -> bool:
    folded = legal_refs._fold(text)
    return any(legal_refs._fold(term) in folded for term in terms if term.strip())


def _score(item: Dict[str, Any], text: str) -> int:
    """Weight a match by phrase length so specific topics beat generic words."""
    folded = legal_refs._fold(text)
    total = 0
    for term in set(item["keywords"]):
        needle = legal_refs._fold(term)
        if needle and needle in folded:
            total += len(needle)
    return total


def match(text: str, lang: str = "en") -> Optional[Dict[str, Any]]:
    """Return a template/procedure only on explicit intent plus a subject hit."""
    value = str(text or "")
    template_intent = _hit(value, _TEMPLATE_INTENT)
    procedure_intent = _hit(value, _PROCEDURE_INTENT)
    if not template_intent and not procedure_intent:
        return None
    candidates = TEMPLATES if template_intent else PROCEDURES
    best = None
    best_score = 0
    for item in candidates:
        score = _score(item, value)
        if score > best_score:
            best, best_score = item, score
    if best is None or best_score < 1:
        return None
    return {"kind": "template" if template_intent else "procedure", "item": best}


def compose(found: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Build a deterministic, clause-by-clause answer with legal bases."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    item = found["item"]
    kind = found["kind"]
    lines: List[str] = [f"**{item['titles'][lang]}**", ""]
    citations: List[Dict[str, Any]] = []

    if kind == "template":
        fields = item["fields"].get(lang) or item["fields"]["en"]
        field_label = {
            "ar": "المعلومات المطلوبة",
            "fr": "Informations à compléter",
            "en": "Details to fill in",
        }[lang]
        lines.append(f"**{field_label}**")
        lines.extend(f"- {field}" for field in fields)
        lines.append("")
        clause_label = {
            "ar": "مسوّدة البنود",
            "fr": "Projet de clauses",
            "en": "Draft clauses",
        }[lang]
        lines.append(f"**{clause_label}**")
        for index, clause in enumerate(item["clauses"], start=1):
            heading = clause["heading"].get(lang) or clause["heading"]["en"]
            body = clause["text"].get(lang) or clause["text"]["en"]
            lines.append(f"{index}. **{heading}** — {body}")
        lines.append("")
        basis_label = {
            "ar": "الأساس القانوني لهذه البنود",
            "fr": "Fondement légal des clauses",
            "en": "Legal basis of the clauses",
        }[lang]
        lines.append(f"**{basis_label}**")
        for basis in item["basis"]:
            instrument = (
                basis["instrument_ar"] if lang == "ar" else basis["instrument"]
            )
            article_label = "المادة" if lang == "ar" else "art."
            lines.append(
                f"- {instrument} — {article_label} {basis['article']} — {basis['url']}"
            )
            citations.append(
                {
                    "id": f"basis_{basis['code']}_{basis['article']}",
                    "title": f"{basis['code']} — {article_label} {basis['article']}",
                    "source": basis["publisher"],
                    "url": basis["url"],
                }
            )
    else:
        basis = item["basis"]
        documents = item["documents"].get(lang) or item["documents"]["en"]
        doc_label = {
            "ar": "الوثائق المطلوبة",
            "fr": "Pièces à préparer",
            "en": "Documents to prepare",
        }[lang]
        lines.append(f"**{doc_label}**")
        lines.extend(f"- {document}" for document in documents)
        lines.append("")
        step_label = {
            "ar": "الخطوات",
            "fr": "Étapes",
            "en": "Steps",
        }[lang]
        lines.append(f"**{step_label}**")
        for index, step in enumerate(item["steps"].get(lang) or item["steps"]["en"], 1):
            lines.append(f"{index}. {step}")
        instrument = basis["instrument_ar"] if lang == "ar" else basis["instrument"]
        source_label = {
            "ar": "المصدر",
            "fr": "Source",
            "en": "Source",
        }[lang]
        lines.extend(
            [
                "",
                f"**{source_label}**",
                f"{instrument} — {basis['url']}",
            ]
        )
        citations.append(
            {
                "id": "procedure_basis",
                "title": instrument,
                "source": "Official Journal / competent body",
                "url": basis["url"],
            }
        )

    lines.extend(["", DISCLAIMER[lang]])
    return {
        "answer": "\n".join(lines),
        "language": lang,
        "confidence": 0.82,
        "confidence_level": "high",
        "topics": [],
        "actions": [],
        "citations": citations,
        "follow_ups": [],
        "disclaimer": DISCLAIMER[lang],
        "engine": "guide",
        "guide": {"kind": kind, "id": item["id"]},
    }


def catalog(lang: str = "en") -> List[Dict[str, Any]]:
    """Machine-readable catalogue for external agents."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    output: List[Dict[str, Any]] = []
    for kind, items in (("template", TEMPLATES), ("procedure", PROCEDURES)):
        for item in items:
            output.append(
                {
                    "id": item["id"],
                    "kind": kind,
                    "title": item["titles"][lang],
                    "keywords": item["keywords"],
                }
            )
    return output
