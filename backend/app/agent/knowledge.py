"""Curated Algerian-law orientation base for Lavern.

This is deliberately a *retrieval* base, not a legal advice engine. Each entry
summarises a branch of Algerian law in Arabic, French and English, names the
governing text, and is used as a citation. Lavern always tells the member to
verify the current consolidated text in the Journal officiel before relying on
an answer.
"""

DISCLAIMER = {
    "ar": "هذه إحاطة عامة للتوجيه وليست استشارة قانونية. تحقّق دائمًا من النص الرسمي المحدَّث في الجريدة الرسمية.",
    "fr": "Ceci est une orientation générale, pas une consultation juridique. Vérifiez toujours le texte officiel consolidé au Journal officiel.",
    "en": "This is general orientation, not legal advice. Always verify the current consolidated text in the Official Journal.",
}

JORADP = "https://www.joradp.dz/"

ENTRIES = [
    {
        "id": "family_marriage",
        "domains": ["family", "personal status"],
        "titles": {
            "ar": "الزواج وعقد الزواج",
            "fr": "Mariage et acte de mariage",
            "en": "Marriage and the marriage deed",
        },
        "summaries": {
            "ar": "يحكم قانون الأسرة الزواج: يتطلب رضا الزوجين، الأهلية، حضور شاهدين، وتحديد المهر، ويُوثَّق بعقد رسمي ويُسجَّل في الحالة المدنية. زواج القاصر أو المحجور يتطلب إذن القاضي، والزواج في الخارج يحتاج إلى توثيق وترجمة معتمدة.",
            "fr": "Le mariage est régi par le code de la famille : consentement des deux époux, capacité, deux témoins et fixation de la dot, constatés par un acte officiel et inscrits à l'état civil. Le mariage d'un mineur ou d'un majeur protégé exige l'autorisation du juge ; un mariage à l'étranger doit être transcrit.",
            "en": "Marriage is governed by the Family Code: consent of both spouses, capacity, two witnesses and a dowry, recorded in an official deed and registered with civil status. Marriage of a minor or protected adult requires court authorisation; a marriage abroad must be transcribed and translated.",
        },
        "points": {
            "ar": [
                "الرضا الحر شرط أساسي، والإكراه يفتح دعوى بطلان.",
                "احتفظ بشهادة الميلاد، شهادة العزوبة/الطلاق، والشهود قبل الموعد.",
                "سجّل العقد في الحالة المدنية لضمان الآثار القانونية.",
            ],
            "fr": [
                "Le consentement libre est essentiel ; la contrainte peut fonder une nullité.",
                "Préparez actes de naissance, certificats de célibat/divorce et témoins.",
                "Faites transcrire l'acte à l'état civil pour sécuriser les effets juridiques.",
            ],
            "en": [
                "Free consent is essential; coercion can support an annulment claim.",
                "Prepare birth certificates, celibacy/divorce certificates and witnesses.",
                "Transcribe the deed at civil status to secure its legal effects.",
            ],
        },
        "keywords": [
            "mariage", "fiançailles", "dot", "mahr", "témoins", "acte de mariage", "état civil",
            "زواج", "خطوبة", "مهر", "شهود", "عقد الزواج", "الحالة المدنية", "طلاق",
            "marriage", "dowry", "witnesses", "civil status",
        ],
        "source": "Loi n° 84-11 du 9 juin 1984 portant code de la famille",
        "source_ar": "القانون رقم 84-11 المؤرخ في 9 يونيو 1984 المتضمن قانون الأسرة",
    },
    {
        "id": "family_divorce",
        "domains": ["family", "personal status"],
        "titles": {
            "ar": "الطلاق والخلع والحضانة",
            "fr": "Divorce, khul' et garde des enfants",
            "en": "Divorce, khul' and child custody",
        },
        "summaries": {
            "ar": "الطلاق في الجزائر قضائي: يرفع أمام قسم شؤون الأسرة، وقد يكون بالاتفاق أو بطلب الزوج أو بالخلع مقابل تعويض. تترتب عليه آثار العدة والنفقة والسكن والحضانة، وتُقرَّر الحضانة وفق مصلحة الطفل الفضلى.",
            "fr": "Le divorce est judiciaire : il est porté devant la section des affaires familiales, par consentement mutuel, à la demande d'un époux ou par khul' contre compensation. Il produit des effets sur l'idda, la pension, le logement et la garde, décidée selon l'intérêt supérieur de l'enfant.",
            "en": "Divorce is judicial before the family affairs section — by mutual consent, at one spouse's request, or khul' against compensation. It affects the idda period, maintenance, housing and custody, which is decided in the child's best interest.",
        },
        "points": {
            "ar": [
                "حاول الصلح أمام القاضي؛ غالبًا يُطلب ذلك قبل الحكم.",
                "وثّق الدخل والنفقات والسكن والنفقة المطلوبة.",
                "الحضانة ليست تلقائية: تُبنى على مصلحة الطفل وقدرة الحاضن.",
            ],
            "fr": [
                "Une tentative de conciliation est généralement exigée avant le jugement.",
                "Documentez revenus, charges, logement et pension demandée.",
                "La garde n'est pas automatique : elle dépend de l'intérêt de l'enfant et du parent gardien.",
            ],
            "en": [
                "Conciliation is normally attempted before judgment.",
                "Document income, expenses, housing and the maintenance claimed.",
                "Custody is not automatic: it follows the child's interest and the guardian's capacity.",
            ],
        },
        "keywords": [
            "divorce", "répudiation", "khul", "garde", "pension", "nafaqa", "idda",
            "طلاق", "خلع", "حضانة", "نفقة", "عدة", "تفريق", "زواج",
            "custody", "maintenance", "alimony",
        ],
        "source": "Loi n° 84-11 du 9 juin 1984 portant code de la famille",
        "source_ar": "القانون رقم 84-11 المتضمن قانون الأسرة",
    },
    {
        "id": "family_inheritance",
        "domains": ["family", "succession"],
        "titles": {
            "ar": "الميراث والوصية",
            "fr": "Succession et testament",
            "en": "Inheritance and wills",
        },
        "summaries": {
            "ar": "تُفتح التركة بوفاة المورّث وتُقسم على الورثة الشرعيين وفق الأنصبة، مع مراعاة الوصية التي لا يجوز أن تتجاوز ثلث التركة. يُنصح بإحصاء أصول التركة بدقة وبعقد موثق، ويُحسب نصيب كل وارث بعد الديون والوصايا.",
            "fr": "La succession s'ouvre au décès et se partage entre héritiers légaux selon les quotes-parts, la part disponible étant limitée au tiers pour les libéralités. Il est conseillé d'inventorier les biens et de passer par un notaire ; les dettes et legs se déduisent avant le partage.",
            "en": "Succession opens on death and is divided among legal heirs by fixed shares; testamentary dispositions are limited to one third of the estate. Inventory the assets and use a notary; debts and legacies are deducted before distribution.",
        },
        "points": {
            "ar": [
                "اجمع شهادة الوفاة، عقود الملكية، والحسابات البنكية قبل القسمة.",
                "الوصية محدودة بالثلث، وما زاد يتوقف على موافقة الورثة.",
                "استخرج شهادة الوراثة وأشهر العقارات قبل التصرف.",
            ],
            "fr": [
                "Rassemblez acte de décès, titres de propriété et comptes avant le partage.",
                "Les libéralités sont limitées au tiers ; au-delà, accord des héritiers requis.",
                "Obtenez l'attestation d'hérédité et publiez les immeubles avant toute vente.",
            ],
            "en": [
                "Collect the death certificate, title deeds and accounts before distribution.",
                "Testamentary gifts are capped at one third; more needs heirs' consent.",
                "Obtain the heirship certificate and register immovable property before selling.",
            ],
        },
        "keywords": [
            "succession", "héritage", "héritier", "testament", "legs", "partage",
            "ميراث", "تركة", "ورثة", "وصية", "قسمة", "إرث",
            "inheritance", "heirs", "will",
        ],
        "source": "Loi n° 84-11 portant code de la famille (successions)",
        "source_ar": "قانون الأسرة (أحكام الميراث)",
    },
    {
        "id": "civil_contract",
        "domains": ["civil", "contracts"],
        "titles": {
            "ar": "العقود والالتزامات",
            "fr": "Contrats et obligations",
            "en": "Contracts and obligations",
        },
        "summaries": {
            "ar": "العقد في القانون المدني يقوم على الرضا والأهلية والمحل والسبب المشروع، ويُنفَّذ بحسن نية. الإخلال يفتح دعوى التنفيذ أو الفسخ والتعويض، ويُشترط الدليل الكتابي في بعض التصرفات، كما تُطبَّق القوة القاهرة عند استحالة التنفيذ.",
            "fr": "En droit civil, le contrat repose sur le consentement, la capacité, un objet et une cause licites, et s'exécute de bonne foi. L'inexécution ouvre droit à l'exécution forcée, à la résolution et à des dommages-intérêts ; certains actes exigent une preuve écrite, et la force majeure peut exonérer.",
            "en": "Under the Civil Code a contract requires consent, capacity, a lawful object and cause, and must be performed in good faith. Breach supports specific performance, termination and damages; some acts require written proof, and force majeure may excuse performance.",
        },
        "points": {
            "ar": [
                "حدّد بوضوح محل الالتزام والمدة والثمن وآثار الإخلال.",
                "أرسل إعذارًا كتابيًا قبل الفسخ أو المطالبة بالتعويض.",
                "تحقق من الشروط التعسفية وشرط الاختصاص القضائي.",
            ],
            "fr": [
                "Précisez l'objet, la durée, le prix et les conséquences de l'inexécution.",
                "Envoyez une mise en demeure écrite avant résolution ou dommages-intérêts.",
                "Vérifiez les clauses abusives et la clause d'élection de juridiction.",
            ],
            "en": [
                "State the object, duration, price and consequences of breach clearly.",
                "Send a written notice before terminating or claiming damages.",
                "Review unfair terms and the jurisdiction clause.",
            ],
        },
        "keywords": [
            "contrat", "convention", "obligation", "clause", "résolution", "nullité", "mise en demeure",
            "عقد", "التزام", "شرط", "فسخ", "بطلان", "إعذار", "تعويض", "اتفاق",
            "contract", "agreement", "breach", "damages",
        ],
        "source": "Ordonnance n° 75-58 du 26 septembre 1975 portant code civil",
        "source_ar": "الأمر رقم 75-58 المؤرخ في 26 سبتمبر 1975 المتضمن القانون المدني",
    },
    {
        "id": "civil_liability",
        "domains": ["civil", "liability", "insurance"],
        "titles": {
            "ar": "المسؤولية المدنية والتعويض",
            "fr": "Responsabilité civile et indemnisation",
            "en": "Civil liability and compensation",
        },
        "summaries": {
            "ar": "تقع المسؤولية المدنية عند إثبات الخطأ والضرر والعلاقة السببية، سواء كانت تعاقدية أو تقصيرية. يمكن المطالبة بالتعويض عن الضرر المادي والمعنوي، وغالبًا ما يُعتمد على خبرة قضائية لتقدير الضرر، مع دور مهم للتأمين.",
            "fr": "La responsabilité civile suppose une faute, un dommage et un lien de causalité, qu'elle soit contractuelle ou délictuelle. La victime peut demander réparation du préjudice matériel et moral ; une expertise est souvent ordonnée et l'assurance joue un rôle clé.",
            "en": "Civil liability requires fault, damage and causation, whether contractual or tortious. The victim may claim material and moral damages; a court expert is often appointed and insurance usually plays a key role.",
        },
        "points": {
            "ar": [
                "احفظ الأدلة الطبية والصور وتقارير الخبرة.",
                "حدّد المسؤول مباشرة والمؤمّن والعلاقة السببية.",
                "طالب بالتعويض المادي والمعنوي مع الفوائد عند الاقتضاء.",
            ],
            "fr": [
                "Conservez preuves médicales, photos et rapports d'expertise.",
                "Identifiez l'auteur, l'assureur et le lien de causalité.",
                "Chiffrez le préjudice matériel et moral, avec intérêts le cas échéant.",
            ],
            "en": [
                "Keep medical evidence, photographs and expert reports.",
                "Identify the liable party, insurer and causal link.",
                "Quantify material and moral damage, with interest where applicable.",
            ],
        },
        "keywords": [
            "responsabilité", "dommage", "préjudice", "faute", "accident", "assurance",
            "مسؤولية", "ضرر", "خطأ", "تعويض", "حادث", "تأمين",
            "liability", "damage", "negligence", "insurance",
        ],
        "source": "Code civil (Ordonnance n° 75-58), règles de la responsabilité",
        "source_ar": "القانون المدني (الأمر 75-58)، أحكام المسؤولية",
    },
    {
        "id": "labor_contract",
        "domains": ["labor", "employment"],
        "titles": {
            "ar": "علاقات العمل وعقد العمل",
            "fr": "Relations de travail et contrat de travail",
            "en": "Employment relationships",
        },
        "summaries": {
            "ar": "ينظّم قانون علاقات العمل عقد العمل المحدد وغير المحدد المدة، فترة التجربة، الأجر، العطل، العمل الإضافي، والإنهاء. يُشترط عادة عقد مكتوب وتصريح لدى CNAS، ويُعتبر العقد غير المحدد المدة الأصل، مع رقابة مفتشية العمل والمحكمة.",
            "fr": "La loi sur les relations de travail encadre le CDD et le CDI, la période d'essai, le salaire, les congés, les heures supplémentaires et la rupture. Un écrit et une affiliation CNAS sont attendus ; le CDI est la règle, sous le contrôle de l'inspection du travail et du juge.",
            "en": "The labour relations law governs fixed-term and open-ended contracts, probation, wages, leave, overtime and termination. A written contract and CNAS registration are expected; open-ended employment is the default, with labour-inspector and court oversight.",
        },
        "points": {
            "ar": [
                "وثّق الأجر وساعات العمل والمهام في العقد.",
                "تحقق من التصريح لدى CNAS والاشتراك في الضمان الاجتماعي.",
                "احفظ كشوف الأجر والمراسلات قبل أي نزاع.",
            ],
            "fr": [
                "Faites figurer salaire, horaires et fonctions dans le contrat.",
                "Vérifiez l'affiliation CNAS et les cotisations sociales.",
                "Conservez bulletins de paie et échanges avant tout litige.",
            ],
            "en": [
                "Put wages, hours and duties in the contract.",
                "Check CNAS registration and social contributions.",
                "Keep payslips and correspondence before any dispute.",
            ],
        },
        "keywords": [
            "travail", "salarié", "employeur", "salaire", "congé", "heures supplémentaires", "cdd", "cdi",
            "عمل", "عامل", "أجر", "عطلة", "ساعات إضافية", "عقد عمل", "تسريح",
            "employment", "wage", "leave", "overtime",
        ],
        "source": "Loi n° 90-11 du 21 avril 1990 relative aux relations de travail",
        "source_ar": "القانون رقم 90-11 المؤرخ في 21 أفريل 1990 المتعلق بعلاقات العمل",
    },
    {
        "id": "social_security",
        "domains": ["social"],
        "titles": {
            "ar": "الضمان الاجتماعي والتقاعد",
            "fr": "Sécurité sociale et retraite",
            "en": "Social security and pensions",
        },
        "summaries": {
            "ar": "ينظّم قانون التأمينات الاجتماعية والتزامات المؤمَّن لهم آليات التقاعد والمرض والأمومة وحوادث العمل. يتبع الأجراء الصندوق الوطني للتأمينات الاجتماعية للعمال الأجراء (CNAS)، ويتبع غير الأجراء والمهن الحرة الصندوق الوطني للضمان الاجتماعي لغير الأجراء (CASNOS). تُحدَّد شروط السن ومدة الاشتراك وحساب المعاش بموجب القانون والتنظيم، ويُحتسب المعاش على أساس الأجر الخاضع للاشتراك وعدد سنوات التأمين.",
            "fr": "Les assurances sociales organisent la retraite, la maladie, la maternité et les accidents du travail. Les salariés relèvent de la CNAS, les non-salariés et professions libérales de la CASNOS. Les conditions d'âge, de durée d'assurance et le calcul de la pension sont fixés par la loi et les textes d'application ; la pension dépend du salaire soumis à cotisation et des années d'affiliation.",
            "en": "Social insurance law governs retirement, sickness, maternity and work accidents. Salaried employees are covered by CNAS; self-employed and liberal professions by CASNOS. Age conditions, required contribution periods and pension calculation are set by law and implementing texts; the pension depends on the contributory wage and years of affiliation.",
        },
        "points": {
            "ar": [
                "اطلب من الصندوق كشف الاشتراكات والسنوات المعتمدة قبل حساب المعاش.",
                "أودع طلب التقاعد قبل نهاية النشاط واحتفظ بوصل الإيداع.",
                "تحقّق من الأجر المرجعي والاقتطاعات، واعترض على الحساب أمام لجنة الطعن.",
            ],
            "fr": [
                "Demandez à la caisse le relevé des cotisations et des années validées.",
                "Déposez la demande de retraite avant la cessation d'activité et gardez le récépissé.",
                "Vérifiez le salaire de référence et les retenues, puis contestez le calcul devant la commission de recours.",
            ],
            "en": [
                "Ask the fund for the contribution statement and validated years.",
                "File the pension claim before ceasing activity and keep the receipt.",
                "Check the reference wage and deductions, then challenge the calculation before the review commission.",
            ],
        },
        "keywords": [
            "retraite", "pension", "sécurité sociale", "assurance sociale", "cotisation",
            "affiliation", "prestation", "allocation", "maladie", "maternité",
            "accident du travail", "invalidité", "cnas", "casnos",
            "تقاعد", "معاش", "ضمان اجتماعي", "تأمين اجتماعي", "اشتراك", "تصريح",
            "تعويض", "مرض", "أمومة", "حادث عمل", "عجز", "كناس", "كاسنوس",
            "social security", "pension", "contribution", "sickness", "maternity",
        ],
        "source": "Loi n° 83-11 du 2 juillet 1983 relative aux assurances sociales et loi n° 83-14 relative aux obligations des assujettis",
        "source_ar": "القانون 83-11 المؤرخ في 2 يوليو 1983 المتعلق بالتأمينات الاجتماعية والقانون 83-14 المتعلق بالتزامات المؤمَّن لهم",
    },
    {
        "id": "labor_dismissal",
        "domains": ["labor", "employment"],
        "titles": {
            "ar": "التسريح وإنهاء عقد العمل",
            "fr": "Licenciement et rupture du contrat",
            "en": "Dismissal and termination",
        },
        "summaries": {
            "ar": "يجب أن يستند التسريح إلى سبب مشروع وأن يحترم الإجراءات: استشارة مفتشية العمل في بعض الحالات، الإشعار المسبق، والتعويضات. يمكن الطعن أمام لجنة الطعن أو المحكمة، مع مراعاة آجال التقادم، ويُثبت المشغّل سبب التسريح.",
            "fr": "Le licenciement doit reposer sur un motif légitime et respecter la procédure : saisine de l'inspection du travail dans certains cas, préavis et indemnités. Le salarié peut contester devant la commission de recours ou le juge, dans les délais de prescription ; la charge du motif pèse sur l'employeur.",
            "en": "Dismissal must rest on a legitimate reason and follow procedure: labour-inspector involvement in some cases, notice and compensation. The employee may challenge it before the review commission or court within limitation periods; the employer bears the burden of justifying the reason.",
        },
        "points": {
            "ar": [
                "اطلب سبب التسريح كتابيًا واحفظ كل المراسلات.",
                "تحقق من الإشعار والتعويضات والمستحقات غير المدفوعة.",
                "لا توقّع على استقالة أو مخالصة تحت الضغط.",
            ],
            "fr": [
                "Demandez le motif par écrit et conservez tous les échanges.",
                "Vérifiez préavis, indemnités et salaires impayés.",
                "Ne signez pas de démission ou de solde de tout compte sous pression.",
            ],
            "en": [
                "Request the reason in writing and keep all correspondence.",
                "Check notice, compensation and unpaid entitlements.",
                "Do not sign a resignation or settlement under pressure.",
            ],
        },
        "keywords": [
            "licenciement", "faute grave", "préavis", "indemnité", "inspection du travail", "démission",
            "تسريح", "فصل", "خطأ جسيم", "إشعار", "تعويض", "استقالة", "مفتشية العمل",
            "dismissal", "termination", "notice", "severance",
        ],
        "source": "Loi n° 90-11 relative aux relations de travail",
        "source_ar": "القانون 90-11 المتعلق بعلاقات العمل",
    },
    {
        "id": "commercial_company",
        "domains": ["commercial", "corporate"],
        "titles": {
            "ar": "تأسيس الشركات والسجل التجاري",
            "fr": "Sociétés et registre du commerce",
            "en": "Companies and the commercial register",
        },
        "summaries": {
            "ar": "يحدد القانون التجاري أشكال الشركات (SARL، EURL، SPA، SNC…) ورأسمالها ومسؤولية الشركاء وإجراءات التأسيس. يُسجَّل المشروع في السجل التجاري لدى CNRC، وتُودَع القوانين الأساسية، ثم تُستكمل الالتزامات الجبائية والاجتماعية.",
            "fr": "Le code de commerce fixe les formes de sociétés (SARL, EURL, SPA, SNC…), leur capital, la responsabilité des associés et les formalités de constitution. L'immatriculation se fait au CNRC, les statuts sont déposés, puis les obligations fiscales et sociales sont remplies.",
            "en": "The Commercial Code sets company forms (SARL, EURL, SPA, SNC…), capital, partner liability and incorporation formalities. Registration is made with the CNRC, articles are filed, then tax and social obligations are completed.",
        },
        "points": {
            "ar": [
                "اختر الشكل القانوني وفق المسؤولية والتمويل وعدد الشركاء.",
                "أودع القوانين الأساسية واتبع إجراءات CNRC والنشر.",
                "افتح الحساب البنكي وأكمل التصريحات الجبائية والاجتماعية.",
            ],
            "fr": [
                "Choisissez la forme selon la responsabilité, le financement et le nombre d'associés.",
                "Déposez les statuts et suivez les formalités CNRC et de publicité.",
                "Ouvrez le compte bancaire et accomplissez les déclarations fiscales et sociales.",
            ],
            "en": [
                "Choose the form based on liability, funding and number of partners.",
                "File the articles and complete CNRC and publication formalities.",
                "Open the bank account and complete tax and social declarations.",
            ],
        },
        "keywords": [
            "société", "sarl", "eurl", "spa", "snc", "cnrc", "registre de commerce", "statuts", "capital",
            "شركة", "سجل تجاري", "رأسمال", "شركاء", "تأسيس", "قانون أساسي",
            "company", "incorporation", "commercial register",
        ],
        "source": "Ordonnance n° 75-59 du 26 septembre 1975 portant code de commerce",
        "source_ar": "الأمر رقم 75-59 المؤرخ في 26 سبتمبر 1975 المتضمن القانون التجاري",
    },
    {
        "id": "cheque",
        "domains": ["commercial", "payment", "criminal"],
        "titles": {
            "ar": "الشيك والكمبيالة",
            "fr": "Chèque et lettre de change",
            "en": "Cheques and bills of exchange",
        },
        "summaries": {
            "ar": "يجب أن يتضمن الشيك بيانات إلزامية (الساحب، التاريخ، المبلغ، المستفيد، التوقيع) وأن يُقدَّم للدفع في الأجل القانوني. الشيك بدون رصيد يعرّض ساحبه لمسؤولية مدنية وجزائية، مع إمكانية التسوية وفق القانون، ويُحفظ أصل الشيك كدليل.",
            "fr": "Le chèque doit comporter les mentions obligatoires (tireur, date, montant, bénéficiaire, signature) et être présenté dans le délai légal. Un chèque sans provision expose le tireur à une responsabilité civile et pénale, avec possibilité de régularisation ; conservez l'original comme preuve.",
            "en": "A cheque must contain the mandatory particulars (drawer, date, amount, payee, signature) and be presented within the legal period. A bounced cheque exposes the drawer to civil and criminal liability, with possible regularisation; keep the original as evidence.",
        },
        "points": {
            "ar": [
                "قدّم الشيك للبنك فورًا واحتفظ بوصل الإيداع والرفض.",
                "أنذر الساحب كتابيًا قبل أي دعوى.",
                "تحقق من أجل التقادم ومسار التسوية الجزائية.",
            ],
            "fr": [
                "Présentez le chèque rapidement et conservez le bordereau et le refus.",
                "Mettez le tireur en demeure par écrit avant toute action.",
                "Vérifiez la prescription et la procédure de régularisation pénale.",
            ],
            "en": [
                "Present the cheque promptly and keep the deposit slip and dishonour notice.",
                "Send a written demand to the drawer before suing.",
                "Check the limitation period and criminal regularisation route.",
            ],
        },
        "keywords": [
            "chèque", "sans provision", "protêt", "effet", "traite", "impayé",
            "شيك", "بدون رصيد", "كمبيالة", "عدم الدفع", "ساحب", "مستفيد",
            "cheque", "bounced", "bill of exchange",
        ],
        "source": "Code de commerce (Ordonnance n° 75-59) et dispositions pénales sur le chèque",
        "source_ar": "القانون التجاري (الأمر 75-59) والأحكام الجزائية المتعلقة بالشيك",
    },
    {
        "id": "real_estate",
        "domains": ["real estate", "property"],
        "titles": {
            "ar": "العقارات والشهر العقاري",
            "fr": "Immobilier et conservation foncière",
            "en": "Real estate and land registration",
        },
        "summaries": {
            "ar": "تنتقل الملكية العقارية بعقد موثق وتُشهر لدى المحافظة العقارية، ويُعدّ السجل العقاري حجة على الملكية. تحقق من الوضعية القانونية للعقار، الرهون، والحقوق العينية قبل الشراء، وتُعرض النزاعات على الجهة القضائية المختصة.",
            "fr": "La propriété immobilière se transmet par acte notarié et s'inscrit à la conservation foncière, le registre foncier faisant foi. Vérifiez la situation juridique, les hypothèques et droits réels avant l'achat ; les litiges relèvent de la juridiction compétente.",
            "en": "Immovable property passes by notarial deed and is registered with the land registry, which is authoritative. Check the legal status, mortgages and rights in rem before buying; disputes go to the competent court.",
        },
        "points": {
            "ar": [
                "اطلب شهادة الملكية والرهون من المحافظة العقارية.",
                "لا تدفع الثمن قبل توثيق العقد والشهر.",
                "تحقق من رخصة البناء ووضعية العقار التنظيمية.",
            ],
            "fr": [
                "Obtenez le titre de propriété et l'état des hypothèques auprès de la conservation foncière.",
                "Ne payez pas le prix avant l'acte notarié et la publication.",
                "Vérifiez le permis de construire et la situation d'urbanisme.",
            ],
            "en": [
                "Obtain the title deed and mortgage status from the land registry.",
                "Do not pay before the notarial deed and registration.",
                "Check the building permit and planning status.",
            ],
        },
        "keywords": [
            "immobilier", "terrain", "propriété", "notaire", "acte", "conservation foncière", "hypothèque", "vente",
            "عقار", "أرض", "ملكية", "موثق", "شهر عقاري", "رهن", "بيع", "عقد",
            "property", "land", "mortgage", "deed",
        ],
        "source": "Code civil et législation sur la conservation foncière",
        "source_ar": "القانون المدني والتشريع المتعلق بالمحافظة العقارية",
    },
    {
        "id": "lease",
        "domains": ["real estate", "contracts"],
        "titles": {
            "ar": "الإيجارات",
            "fr": "Baux d'habitation et commerciaux",
            "en": "Residential and commercial leases",
        },
        "summaries": {
            "ar": "يُنظَّم الإيجار بعقد مكتوب يحدد المدة والبدل والضمانات والالتزامات. لا يجوز الطرد إلا بحكم قضائي، وتُحدَّد الزيادات والإصلاحات وفق العقد والقانون، مع أحكام خاصة للإيجار التجاري وحق تجديده.",
            "fr": "Le bail est régi par un écrit fixant durée, loyer, garanties et obligations. L'expulsion nécessite une décision de justice ; révisions et réparations suivent le contrat et la loi, avec un régime particulier pour le bail commercial et son renouvellement.",
            "en": "A lease is set by a written contract stating duration, rent, guarantees and obligations. Eviction requires a court decision; rent revisions and repairs follow the contract and the law, with special rules for commercial leases and renewal.",
        },
        "points": {
            "ar": [
                "وثّق حالة المحل بالصور عند التسليم والاستلام.",
                "لا تتوقف عن دفع البدل دون مسوّغ قانوني.",
                "تحقق من مدة الإشعار وآثار عدم التجديد.",
            ],
            "fr": [
                "Documentez l'état des lieux par photos à l'entrée et à la sortie.",
                "Ne suspendez pas le loyer sans motif légal.",
                "Vérifiez le préavis et les effets du non-renouvellement.",
            ],
            "en": [
                "Photograph the premises at handover and return.",
                "Do not withhold rent without a legal ground.",
                "Check the notice period and effects of non-renewal.",
            ],
        },
        "keywords": [
            "bail", "loyer", "locataire", "bailleur", "expulsion", "location", "charges",
            "إيجار", "بدل", "مستأجر", "مؤجر", "إخلاء", "محل تجاري",
            "lease", "rent", "tenant", "eviction",
        ],
        "source": "Code civil et dispositions sur le bail commercial",
        "source_ar": "القانون المدني والأحكام المتعلقة بالإيجار التجاري",
    },
    {
        "id": "civil_procedure",
        "domains": ["procedure", "litigation"],
        "titles": {
            "ar": "الإجراءات المدنية والاستئناف",
            "fr": "Procédure civile et voies de recours",
            "en": "Civil procedure and appeals",
        },
        "summaries": {
            "ar": "تحدد قواعد الاختصاص المحكمة المختصة حسب الموضوع والمبلغ والمكان، وتُرفع الدعوى بعريضة تُبلَّغ للخصم. تمر القضية بمراحل التبادل والتحقيق والخبرة، ثم الحكم القابل للاستئناف أو النقض وفق الآجال القانونية، ويُنفَّذ الحكم بإجراءات التنفيذ.",
            "fr": "Les règles de compétence déterminent le tribunal selon la matière, le montant et le lieu ; l'action est introduite par assignation signifiée à l'adversaire. L'instance suit échanges, mesures d'instruction et expertise, puis jugement susceptible d'appel ou de pourvoi dans les délais légaux, avant exécution.",
            "en": "Jurisdiction rules determine the court by subject, amount and place; a claim is brought by a writ served on the opponent. The case proceeds through exchanges, investigation and expert evidence, then judgment subject to appeal or cassation within statutory deadlines, followed by enforcement.",
        },
        "points": {
            "ar": [
                "تحقق من الاختصاص والدعوى الصحيحة قبل رفع الدعوى.",
                "احفظ الآجال الخاصة بالاستئناف والنقض.",
                "وثّق الأدلة والتقارير الخبرة لتنفيذ الحكم.",
            ],
            "fr": [
                "Vérifiez la compétence et la nature de l'action avant d'agir.",
                "Respectez les délais d'appel et de pourvoi en cassation.",
                "Documentez preuves et expertises pour l'exécution du jugement.",
            ],
            "en": [
                "Check jurisdiction and the correct action before suing.",
                "Respect appeal and cassation deadlines.",
                "Document evidence and expert reports for enforcement.",
            ],
        },
        "keywords": [
            "procédure", "tribunal", "assignation", "appel", "cassation", "compétence", "expertise", "exécution",
            "إجراءات", "دعوى", "محكمة", "استئناف", "نقض", "اختصاص", "خبرة", "تنفيذ",
            "procedure", "court", "appeal", "enforcement",
        ],
        "source": "Loi n° 08-09 du 25 février 2008 portant code de procédure civile et administrative",
        "source_ar": "القانون رقم 08-09 المؤرخ في 25 فبراير 2008 المتضمن قانون الإجراءات المدنية والإدارية",
    },
    {
        "id": "criminal_procedure",
        "domains": ["criminal", "procedure"],
        "titles": {
            "ar": "الإجراءات الجزائية وحقوق المتهم",
            "fr": "Procédure pénale et droits de la défense",
            "en": "Criminal procedure and defence rights",
        },
        "summaries": {
            "ar": "تبدأ الإجراءات بشكوى أو تحقيق تلقائي، وتخضع الحجز للنظارة القضائية ومدد قانونية مع حق الاتصال بالمحامي. للمتهم حق الدفاع والاستعانة بمحامٍ، وللضحية المطالبة بالحق المدني، وتُمارس الطعون وفق قانون الإجراءات الجزائية.",
            "fr": "La procédure débute par une plainte ou une enquête, la garde à vue étant placée sous contrôle judiciaire avec des durées et le droit de joindre un avocat. Le prévenu a droit à la défense et à un avocat, la victime peut se constituer partie civile, et les recours suivent le code de procédure pénale.",
            "en": "Proceedings start with a complaint or an investigation; police custody is under judicial control with statutory limits and the right to contact a lawyer. The accused has defence rights and counsel, the victim may claim civil damages, and appeals follow the criminal procedure code.",
        },
        "points": {
            "ar": [
                "اطلب حضور المحامي فورًا في مرحلة التحقيق.",
                "احفظ محاضر الشرطة والتقارير الطبية.",
                "تحقق من أجل الطعن في الأحكام الجزائية.",
            ],
            "fr": [
                "Demandez la présence de votre avocat dès l'enquête.",
                "Conservez procès-verbaux et certificats médicaux.",
                "Vérifiez les délais de recours contre les décisions pénales.",
            ],
            "en": [
                "Request counsel immediately during investigation.",
                "Keep police reports and medical certificates.",
                "Check the deadlines for appealing criminal decisions.",
            ],
        },
        "keywords": [
            "pénal", "plainte", "garde à vue", "avocat", "instruction", "partie civile", "appel",
            "جريمة", "شكوى", "حجز", "محامي", "تحقيق", "حق مدني", "استئناف",
            "criminal", "complaint", "custody", "lawyer",
        ],
        "source": "Ordonnance n° 66-155 du 8 juin 1966 portant code de procédure pénale",
        "source_ar": "الأمر رقم 66-155 المؤرخ في 8 يونيو 1966 المتضمن قانون الإجراءات الجزائية",
    },
    {
        "id": "tax",
        "domains": ["tax", "business"],
        "titles": {
            "ar": "الضرائب والتصريحات الجبائية",
            "fr": "Fiscalité et déclarations",
            "en": "Tax and declarations",
        },
        "summaries": {
            "ar": "تخضع الأشخاص والشركات للضرائب على الدخل والأرباح والرقم الأعمال (IRG، IBS، TVA) مع تصريحات دورية وآجال محددة. يُنصح بمحاسب معتمد، وإذا نشأ نزاع جبائي فيُسلَّك عبر الاعتراض ثم الجهة القضائية المختصة، مع حفظ الوثائق المحاسبية.",
            "fr": "Les personnes et sociétés sont soumises à l'IRG, l'IBS et la TVA, avec des déclarations périodiques et des délais précis. Un comptable agréé est recommandé ; un litige fiscal passe par la réclamation puis la juridiction compétente, en conservant les pièces comptables.",
            "en": "Individuals and companies are subject to income tax, corporate tax and VAT, with periodic declarations and fixed deadlines. A licensed accountant is recommended; tax disputes go through an objection then the competent court, keeping accounting records.",
        },
        "points": {
            "ar": [
                "احترم آجال التصريح والدفع لتفادي الغرامات.",
                "احفظ الفواتير والسجلات المحاسبية.",
                "استعمل مسار الاعتراض الجبائي قبل التقاضي.",
            ],
            "fr": [
                "Respectez les délais de déclaration et de paiement pour éviter les pénalités.",
                "Conservez factures et livres comptables.",
                "Utilisez la réclamation fiscale préalable avant le contentieux.",
            ],
            "en": [
                "Meet filing and payment deadlines to avoid penalties.",
                "Keep invoices and accounting books.",
                "Use the prior tax objection before litigation.",
            ],
        },
        "keywords": [
            "impôt", "fiscal", "tva", "irg", "ibs", "déclaration", "contentieux fiscal", "comptable",
            "ضريبة", "جباية", "تصريح", "اعتراض", "محاسب", "رسم", "TVA",
            "tax", "vat", "declaration", "accountant",
        ],
        "source": "Code des impôts directs et indirects et procédures fiscales",
        "source_ar": "قانون الضرائب المباشرة وغير المباشرة والإجراءات الجبائية",
    },
    {
        "id": "nationality",
        "domains": ["nationality", "immigration"],
        "titles": {
            "ar": "الجنسية الجزائرية",
            "fr": "Nationalité algérienne",
            "en": "Algerian nationality",
        },
        "summaries": {
            "ar": "يُمنح الأصل الجزائري الجنسية بحكم النسب أو الميلاد في الجزائر وفق الشروط، ويمكن اكتسابها بالتجنس أو الزواج مع إجراءات إدارية. تُقدَّم الطلبات لدى الجهة المختصة مع الوثائق المترجمة والمصدَّقة، ويُطعن في القرارات أمام القضاء الإداري.",
            "fr": "La nationalité est attribuée par filiation ou naissance en Algérie selon les conditions, et peut être acquise par naturalisation ou mariage après procédure administrative. La demande se dépose avec pièces traduites et légalisées ; les refus se contestent devant le juge administratif.",
            "en": "Nationality is attributed by descent or birth in Algeria subject to conditions, and may be acquired by naturalisation or marriage through an administrative procedure. Applications require translated and certified documents; refusals can be challenged before the administrative court.",
        },
        "points": {
            "ar": [
                "تحقق من شرط الإقامة والوثائق المطلوبة قبل الإيداع.",
                "ترجم الوثائق الأجنبية وصدّقها.",
                "احفظ وصل الإيداع لتباع الطلب.",
            ],
            "fr": [
                "Vérifiez la condition de résidence et les pièces avant le dépôt.",
                "Faites traduire et légaliser les documents étrangers.",
                "Conservez le récépissé pour suivre la demande.",
            ],
            "en": [
                "Check the residence condition and documents before filing.",
                "Translate and legalise foreign documents.",
                "Keep the filing receipt to track the application.",
            ],
        },
        "keywords": [
            "nationalité", "naturalisation", "carte de résident", "étranger",
            "جنسية", "تجنس", "إقامة", "أجنبي", "الجنسية الجزائرية",
            "nationality", "naturalisation", "residence",
        ],
        "source": "Ordonnance n° 70-86 du 15 décembre 1970 portant code de la nationalité algérienne",
        "source_ar": "الأمر رقم 70-86 المؤرخ في 15 ديسمبر 1970 المتضمن قانون الجنسية الجزائرية",
    },
    {
        "id": "intellectual_property",
        "domains": ["ip", "business"],
        "titles": {
            "ar": "الملكية الفكرية والعلامات التجارية",
            "fr": "Propriété intellectuelle et marques",
            "en": "Intellectual property and trademarks",
        },
        "summaries": {
            "ar": "تُحمى العلامات التجارية والبراءات وحقوق المؤلف بموجب القانون، وتُسجَّل العلامات والبراءات لدى المعهد الجزائري للملكية الصناعية (INAPI). تمنح الحماية حق الاستئثار والطعن ضد التقليد، مع آجال ورسوم للتجديد.",
            "fr": "Marques, brevets et droits d'auteur sont protégés par la loi ; les marques et brevets s'enregistrent auprès de l'INAPI. La protection confère un droit exclusif et permet d'agir contre la contrefaçon, avec des délais et taxes de renouvellement.",
            "en": "Trademarks, patents and copyright are protected by law; trademarks and patents are registered with INAPI. Protection grants an exclusive right and standing against counterfeiting, with renewal deadlines and fees.",
        },
        "points": {
            "ar": [
                "أجرِ بحثًا مسبقًا عن العلامة قبل التسجيل.",
                "سجّل العلامة في الفئات المناسبة واحفظ وصل الإيداع.",
                "راقب السوق ووثّق أدلة التقليد.",
            ],
            "fr": [
                "Faites une recherche d'antériorité avant le dépôt.",
                "Déposez la marque dans les classes pertinentes et gardez le récépissé.",
                "Surveillez le marché et documentez la contrefaçon.",
            ],
            "en": [
                "Run an availability search before filing.",
                "Register in the relevant classes and keep the receipt.",
                "Monitor the market and document counterfeiting.",
            ],
        },
        "keywords": [
            "marque", "brevet", "droit d'auteur", "inapi", "contrefaçon", "propriété intellectuelle",
            "علامة تجارية", "براءة", "حقوق المؤلف", "تقليد", "ملكية فكرية", "INAPI",
            "trademark", "patent", "copyright", "counterfeit",
        ],
        "source": "Législation algérienne sur la propriété industrielle et le droit d'auteur",
        "source_ar": "التشريع الجزائري المتعلق بالملكية الصناعية وحقوق المؤلف",
    },
    {
        "id": "debt_recovery",
        "domains": ["civil", "commercial", "enforcement"],
        "titles": {
            "ar": "تحصيل الديون والتنفيذ",
            "fr": "Recouvrement de créances et exécution",
            "en": "Debt recovery and enforcement",
        },
        "summaries": {
            "ar": "يمكن تحصيل الدين بالإنذار ثم الدعوى أو أمر الأداء في الحالات التي يقبلها القانون، يليه التنفيذ على الأموال. تُحفظ الأدلة الكتابية (فاتورة، وصل، عقد) ويُراعى أجل التقادم، مع إمكانية الحجز التحفظي بترخيص قضائي.",
            "fr": "Le recouvrement passe par une mise en demeure, puis une action ou une injonction de payer dans les cas admis, suivie de l'exécution sur les biens. Conservez les preuves écrites (facture, reçu, contrat) et surveillez la prescription ; une saisie conservatoire peut être autorisée par le juge.",
            "en": "Recovery starts with a written demand, then a claim or payment order where the law allows, followed by enforcement against assets. Keep written evidence (invoice, receipt, contract) and watch limitation periods; a conservatory seizure may be court-authorised.",
        },
        "points": {
            "ar": [
                "أرسل إنذارًا كتابيًا محددًا بالمبلغ والأجل.",
                "احفظ الفاتورة والعقد وإثبات التسليم.",
                "تحقق من أجل التقادم قبل رفع الدعوى.",
            ],
            "fr": [
                "Envoyez une mise en demeure chiffrée avec délai.",
                "Conservez facture, contrat et preuve de livraison.",
                "Vérifiez la prescription avant d'agir.",
            ],
            "en": [
                "Send a written demand stating the amount and deadline.",
                "Keep the invoice, contract and proof of delivery.",
                "Check the limitation period before suing.",
            ],
        },
        "keywords": [
            "recouvrement", "créance", "dette", "saisie", "injonction de payer", "impayé",
            "استيفاء", "دين", "حجز", "إنذار", "فاتورة", "عدم الدفع",
            "debt", "recovery", "seizure", "unpaid",
        ],
        "source": "Code civil, code de commerce et code de procédure civile",
        "source_ar": "القانون المدني والقانون التجاري وقانون الإجراءات المدنية",
    },
    {
        "id": "legal_aid",
        "domains": ["procedure", "access to justice"],
        "titles": {
            "ar": "المساعدة القضائية والأتعاب",
            "fr": "Aide juridictionnelle et honoraires",
            "en": "Legal aid and fees",
        },
        "summaries": {
            "ar": "يمكن لغير القادرين طلب المساعدة القضائية للإعفاء من الرسوم أو تخفيضها وفق شروط الموارد، كما تقدم نقابات المحامين استشارات مجانية أو مخفضة. اتفاق الأتعاب يُفضَّل أن يكون مكتوبًا ويحدد النطاق والمراحل.",
            "fr": "Les personnes aux ressources insuffisantes peuvent demander l'aide juridictionnelle pour une exonération ou réduction des frais, et les barreaux proposent des consultations gratuites ou réduites. Une convention d'honoraires écrite précisant la mission et les étapes est recommandée.",
            "en": "People with limited means may apply for legal aid to waive or reduce court fees, and bar associations offer free or reduced consultations. A written fee agreement stating the scope and stages is recommended.",
        },
        "points": {
            "ar": [
                "تحقق من شروط الموارد والوثائق المطلوبة.",
                "اطلب اتفاق أتعاب مكتوبًا قبل مباشرة القضية.",
                "اسأل نقابة المحامين عن الاستشارات المجانية.",
            ],
            "fr": [
                "Vérifiez les conditions de ressources et les pièces requises.",
                "Demandez une convention d'honoraires écrite avant la mission.",
                "Renseignez-vous auprès du barreau pour les consultations gratuites.",
            ],
            "en": [
                "Check the means test and required documents.",
                "Request a written fee agreement before work starts.",
                "Ask the bar association about free consultations.",
            ],
        },
        "keywords": [
            "aide juridictionnelle", "honoraires", "avocat", "gratuit", "consultation",
            "مساعدة قضائية", "أتعاب", "محامي", "استشارة مجانية",
            "legal aid", "fees", "free consultation",
        ],
        "source": "Réglementation sur l'aide juridictionnelle et conventions d'honoraires",
        "source_ar": "التنظيم المتعلق بالمساعدة القضائية واتفاقيات الأتعاب",
    },
    {
        "id": "wali_state_representation",
        "domains": ["administration", "decentralisation", "wilaya", "public finance"],
        "titles": {
            "ar": "تمثيل الدولة في الولاية والبرامج القطاعية",
            "fr": "Représentation de l'État dans la wilaya et projets sectoriels",
            "en": "State representation in the wilaya and sectoral projects",
        },
        "summaries": {
            "ar": "بموجب المادة 110 من القانون 12-07 المتعلق بالولاية، «الوالي ممثل الدولة في الولاية، وهو مندوب الحكومة». وتنص المادة 111 على أنه «يُحيي وينسّق ويراقب نشاط المصالح اللامركزية للدولة المعنية بقطاعات النشاط المختلفة في الولاية»، باستثناء: العمل التربوي والتنظيم في التعليم والتكوين والتعليم العالي والبحث العلمي؛ إرساء الضرائب وتحصيلها؛ الرقابة المالية؛ إدارة الجمارك؛ مفتشية العمل؛ مفتشية الوظيفة العمومية؛ والمصالح التي يتجاوز نشاطها، بطبيعتها أو بدورها، إقليم الولاية. ويُحدَّد كيفية تطبيق هذه المادة تنظيميًا. وبموجب المادة 121، الوالي هو الآمر بالصرف على ميزانية تجهيز الدولة المدرجة في تقديراته لصالح تنمية الولاية.",
            "fr": "L'article 110 de la loi n° 12-07 relative à la wilaya dispose : « Le wali est le représentant de l'Etat dans la wilaya. Il est le délégué du Gouvernement. » L'article 111 ajoute qu'il « anime, coordonne et contrôle l'activité des services déconcentrés de l'Etat chargés des différents secteurs d'activités, dans la wilaya », à l'exclusion : de l'action pédagogique et de la réglementation (éducation, formation, enseignement supérieur, recherche scientifique) ; de l'assiette et du recouvrement des impôts ; du contrôle financier ; de l'administration des douanes ; de l'inspection du travail ; de l'inspection de la fonction publique ; et des services dont l'activité excède le territoire de la wilaya. Les modalités d'application sont fixées par voie règlementaire. L'article 121 précise que le wali est ordonnateur du budget d'équipement de l'Etat inscrit à son indicatif pour les programmes de développement de la wilaya.",
            "en": "Under Article 110 of Law No. 12-07 on the wilaya, 'The wali is the representative of the State in the wilaya. He is the Government's delegate.' Article 111 provides that he 'animates, coordinates and controls the activity of the deconcentrated State services in charge of the different sectors of activity in the wilaya', excluding: pedagogical action and regulation in education, training, higher education and scientific research; assessment and collection of taxes; financial control; customs administration; labour inspection; civil service inspection; and services whose activity by nature or vocation extends beyond the wilaya. Implementing rules are set by regulation. Article 121 makes the wali the authorising officer for the State equipment budget entered under his heading for wilaya development programmes.",
        },
        "points": {
            "ar": [
                "المادتان 110 و111 من القانون 12-07 هما الأساس: تمثيل الدولة، ثم التنسيق والرقابة على المصالح اللامركزية.",
                "الاستثناءات السبعة في المادة 111 حصرية: التعليم، الضرائب، الرقابة المالية، الجمارك، مفتشية العمل، مفتشية الوظيفة العمومية، والمصالح التي تتجاوز الولاية.",
                "في المشاريع القطاعية، دوره تنسيقي ورقابي وليس إدارةً مباشرة لكل مصلحة؛ المادة 121 تجعله آمرًا بالصرف على اعتمادات التجهيز المخصصة للولاية.",
                "القانون 90-09 القديم أُلغي بالمادة 180 من القانون 12-07؛ لا تعتمد عليه.",
            ],
            "fr": [
                "Les articles 110 et 111 de la loi 12-07 sont le fondement : représentation de l'Etat, puis animation, coordination et contrôle des services déconcentrés.",
                "Les sept exclusions de l'article 111 sont limitatives : enseignement, impôts, contrôle financier, douanes, inspection du travail, inspection de la fonction publique, services dépassant le territoire de la wilaya.",
                "Pour un projet sectoriel, son rôle est de coordination et de contrôle, non de gestion directe de chaque service ; l'article 121 le rend ordonnateur des crédits d'équipement de l'Etat inscrits pour la wilaya.",
                "L'ancienne loi 90-09 est abrogée par l'article 180 de la loi 12-07 : ne plus s'y référer.",
            ],
            "en": [
                "Articles 110 and 111 of Law 12-07 are the basis: representation of the State, then animation, coordination and control of deconcentrated services.",
                "The seven exclusions in Article 111 are exhaustive: education, taxes, financial control, customs, labour inspection, civil service inspection, and services extending beyond the wilaya.",
                "For a sectoral project his role is coordination and control, not day-to-day management of each service; Article 121 makes him authorising officer for State equipment funds allocated to the wilaya.",
                "The old Law 90-09 was repealed by Article 180 of Law 12-07; do not rely on it.",
            ],
        },
        "keywords": [
            "wali", "wilaya", "secteur", "secteurs", "sectoriel", "sectoriels", "sectorial",
            "projets sectoriels", "projets de l'Etat", "programmes de developpement",
            "services deconcentres", "representation de l'Etat", "delegue du gouvernement",
            "loi 12-07", "article 110", "article 111", "ordonnateur", "budget d'equipement",
            "الوالي", "الولاية", "قطاعي", "البرامج القطاعية", "المصالح اللامركزية",
            "ممثل الدولة", "مندوب الحكومة", "قانون 12-07", "المادة 110", "المادة 111",
            "sectoral projects", "state representative", "deconcentrated services",
        ],
        "source": "Loi n° 12-07 du 21 février 2012 relative à la wilaya, art. 110, 111, 121 et 180 (JORADP n° 12 du 29 février 2012)",
        "source_ar": "القانون رقم 12-07 المؤرخ في 21 فيفري 2012 المتعلق بالولاية، المواد 110 و111 و121 و180 (الجريدة الرسمية عدد 12)",
    },
]
