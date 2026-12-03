'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  AlertTriangle,
  ArrowRight,
  BookMarked,
  BookOpen,
  CalendarPlus,
  Camera,
  CheckCircle2,
  Download,
  ExternalLink,
  FileText,
  Gauge,
  Globe2,
  Languages,
  Loader2,
  Lock,
  Mic,
  MicOff,
  Paperclip,
  Plus,
  RefreshCw,
  Scale,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react'
import { ApiError, api, downloadFile, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'

const VOICE_LOCALES = { ar: 'ar-DZ', fr: 'fr-FR', en: 'en-US' }

// Voice activity detection. The microphone is hands-free, so the turn only
// ends after a real pause (not a short breath) and only once enough speech
// has been captured. The noise gate adapts to the room instead of using one
// fixed energy threshold, which used to trigger or cut off on quiet mics.
const VAD_MIN_LEVEL = 0.008
const VAD_MIN_SPEECH_MS = 650
const VAD_SILENCE_MS = 2400
const VAD_MAX_TURN_MS = 45000
const VAD_IDLE_RESTART_MS = 14000

const COPY = {
  en: {
    badge: 'Ostade · Algerian law',
    tagline: 'Ostade',
    subtitle:
      'Ask about Algerian law or anything else, in Arabic, French or English. Ostade reads your documents, names the source, and prepares actions you confirm yourself.',
    talkToOstade: 'Talk to Ostade',
    voiceMode: 'Voice mode',
    grounded: 'Grounded in Algerian legislation',
    sources: 'Official Journal',
    askPlaceholder: 'Ask anything — or paste source links or text here.',
    send: 'Send',
    upload: 'Analyze a document',
    uploadHint: 'PDF, DOCX, TXT or a photo',
    camera: 'Camera',
    takePhoto: 'Take a photo',
    drop: 'Drop a file here to analyze it',
    analyzing: 'Reading the document…',
    thinking: 'Ostade is checking the sources…',
    attach: 'Attach a file',
    samples: 'Try a question',
    knowledge: 'Coverage',
    covered: [
      'Family & inheritance',
      'Employment',
      'Contracts & liability',
      'Commercial & cheques',
      'Property & leases',
      'Civil & criminal procedure',
      'Tax',
      'Nationality & residence',
      'Intellectual property',
      'Debt recovery',
    ],
    about:
      'Ostade answers from a curated Algerian-law base and always names its source. Other questions use trusted public sources, clearly labelled. For any legal matter, verify the consolidated text with counsel.',
    disclaimer: 'General orientation, not legal advice. Verify the consolidated text in the Official Journal.',
    trial: 'Pro trial',
    daysLeft: 'days left',
    plans: 'Plans',
    understood: 'Understood',
    confidence: 'Match',
    followUps: 'You may also ask',
    citation: 'Source',
    actions: 'Prepared action',
    confirm: 'Confirm',
    cancel: 'Cancel',
    addSchedule: 'Add to schedule',
    open: 'Open',
    added: 'Added to your schedule.',
    openSchedule: 'Open schedule',
    title: 'Title',
    date: 'Date',
    time: 'Time',
    needDateTime: 'Choose a date and time first.',
    actionDone: 'Done',
    actionError: 'Could not complete this action.',
    guestSchedule: 'Adding to the schedule is reserved for lawyer accounts.',
    fileMessage: 'Analyze this document: {name}',
    uploadError: 'Could not analyze this file.',
    tooLarge: 'This file is larger than the analysis limit.',
    voiceUnsupported: 'Speech input is not available here. Type your question instead.',
    voiceUnavailable:
      'The natural voice could not be prepared. Connect to the internet once so Ostade can download the Arabic voice, or turn the sound on in the answer.',
    micDenied: 'Microphone permission was denied. Allow it in the system settings or type instead.',
    noSpeech: 'I did not hear anything. Try again closer to the microphone.',
    micError: 'Could not process the recording. Try again or type instead.',
    starting: 'Opening the microphone…',
    listening: 'Listening… speak naturally.',
    listenHint: 'Speak naturally — I answer when you pause. Stop is optional.',
    transcribing: 'Transcribing your question…',
    reviewTitle: 'Did I understand you correctly?',
    reviewHint: 'Edit the transcript if needed, then ask.',
    ask: 'Ask Ostade',
    again: 'Speak again',
    stop: 'Stop',
    clear: 'Clear',
    thinkingShort: 'Understanding and checking sources…',
    speaking: 'Ostade is answering',
    ready: 'Tap the microphone to speak',
    muted: 'Sound off',
    unmute: 'Sound on',
    typeInstead: 'Type instead…',
    close: 'Close',
    language: 'Language',
    cameraTitle: 'Capture a document',
    cameraHint: 'Place the page in the frame; keep it flat and well lit.',
    capture: 'Capture',
    cameraStarting: 'Starting camera…',
    cameraError: 'Camera unavailable. Check permissions or upload a photo instead.',
    analysis: 'Document analysis',
    detected: 'Detected subject',
    parties: 'Parties',
    dates: 'Dates',
    amounts: 'Amounts',
    articles: 'Articles cited',
    caseNumbers: 'Case numbers',
    risks: 'Watch points',
    nextChecks: 'Recommended checks',
    excerpt: 'Extracted text',
    chars: 'characters',
    noText: 'No readable text found.',
    voiceIntro: 'Just talk to Ostade — he answers the moment you pause. No buttons needed.',
    speakNow: 'Speak',
    resumeListening: 'Resume listening',
    autoHint: 'Hands-free conversation — the microphone reopens after each answer.',
    normal: 'Normal',
    complex: 'Complex',
    normalHint: 'A fast, focused answer.',
    complexHint: 'Gathers every source on the subject and explains it in depth.',
    deepThinking: 'Deep research — gathering the sources…',
    newQuestion: 'New question',
    backToChat: 'Back to chat',
    engineBuiltin: 'Algerian law base',
    engineModel: 'Ostade AI',
    engineWeb: 'Web source',
    engineDeep: 'Deep dossier',
    fastMode: 'Fast',
    aiMode: 'AI on',
    onlineMode: 'Online AI',
    providerPrivacy:
      'Online mode sends your question, necessary follow-up context, and relevant source excerpts to this provider. Review its privacy terms before sending confidential client information.',
    modelFallback: 'No AI-generated answer; this response uses the available sources only:',
    fastModeHint:
      'Fast mode: answers from the law base and web in seconds, with no AI model in memory. Click to turn on local AI (slower, more detailed).',
    aiModeHint:
      'Local AI is on: it uses 2-3 GB of RAM and CPU time. Click to switch back to fast mode.',
    listen: 'Listen',
    lockedTitle: 'Your Pro trial has ended',
    lockedBody: 'Ostade is included in Pro (2,000 DZD/month) and Enterprise (5,000 DZD/month).',
    aiProvider: 'AI provider',
    aiProviderHint: 'Use your own key. It is saved to your account only.',
    provider: 'Provider',
    providerModel: 'Model',
    providerBaseUrl: 'Base URL',
    providerAdvanced: 'optional',
    providerKey: 'API key',
    providerKeyPlaceholder: 'Paste the key…',
    providerKeySaved: 'A key is saved for this provider. Leave the field empty to keep it.',
    providerServerKey: 'The server already has a key for this provider.',
    providerGetKey: 'Get an API key',
    providerSave: 'Save',
    providerSaved: 'Provider saved.',
    providerReset: 'Use the server default',
    providerResetDone: 'Reset to the server default.',
    providerRequired: 'Choose a model first.',
    providerCustomRequired: 'A custom endpoint needs a base URL and a model name.',
    providerReady: 'Ready',
    providerNotReady: 'Needs a key',
    providerLocalGroup: 'On this computer',
    providerCloudGroup: 'Cloud services',
    detectModels: 'Detect models',
    detectingModels: 'Detecting…',
    modelsFound: 'models found',
    detectFailed: 'No model server answered. Start it first, then try again.',
    localPresets: 'Local software',
    show: 'Show',
    hide: 'Hide',
    upgrade: 'See plans',
    research: {
      title: 'Deep research',
      subtitle:
        'Ostade searches the official Algerian legal sites and also reads the links or text you paste, then writes a sourced dossier.',
      question: 'Your research question',
      placeholder:
        'e.g. Conditions and deadlines for appealing a labour-court decision (you can also paste source links)',
      run: 'Research',
      running: 'Researching…',
      stop: 'Stop',
      again: 'New research',
      sourceList: 'Official sources',
      sourceHint: 'These sites are searched first and marked whenever they appear in a dossier.',
      steps: {
        planning: 'Planning the research…',
        searching: 'Searching the official sites…',
        fetching: 'Downloading sources…',
        analyzing: 'Reading and analysing every document…',
        writing: 'Writing the dossier…',
      },
      found: 'results',
      downloaded: 'documents read',
      noText: 'No usable text yet. The dossier will use the law base.',
      answer: 'Research dossier',
      keyPoints: 'Key points',
      sources: 'Sources and evidence',
      files: 'Downloaded documents',
      download: 'Download',
      library: 'Saved dossiers',
      emptyLibrary: 'No saved dossier yet. Your research is kept on this device.',
      open: 'Open',
      delete: 'Delete',
      deleted: 'Dossier deleted.',
      error: 'The research could not finish. Check the connection and try again.',
      official: 'Official',
      reference: 'Reference',
      searched: 'search results',
      docs: 'documents',
      officialCount: 'official documents',
      verify: 'Verify the consolidated text in the Official Journal before relying on it.',
      offlineNote: 'Saved on this device. Nothing in the dossier leaves your computer except the searches and downloads.',
      guest: 'Sign in to run deep research and keep your dossiers.',
      retry: 'Try again',
      openLink: 'Open',
    },
  },
  fr: {
    badge: 'Ostade · Droit algérien',
    tagline: 'Ostade',
    subtitle:
      'Posez une question de droit algérien ou toute autre question, en arabe, en français ou en anglais. Ostade lit vos documents, cite la source et prépare des actions que vous confirmez vous-même.',
    talkToOstade: 'Parler à Ostade',
    voiceMode: 'Mode vocal',
    grounded: 'Fondé sur la législation algérienne',
    sources: 'Journal officiel',
    askPlaceholder: 'Posez votre question — ou collez ici des liens ou le texte de vos sources.',
    send: 'Envoyer',
    upload: 'Analyser un document',
    uploadHint: 'PDF, DOCX, TXT ou photo',
    camera: 'Caméra',
    takePhoto: 'Prendre une photo',
    drop: 'Déposez un fichier ici pour l’analyser',
    analyzing: 'Lecture du document…',
    thinking: 'Ostade vérifie les sources…',
    attach: 'Joindre un fichier',
    samples: 'Essayez une question',
    knowledge: 'Couverture',
    covered: [
      'Famille et successions',
      'Travail',
      'Contrats et responsabilité',
      'Commercial et chèques',
      'Immobilier et baux',
      'Procédures civile et pénale',
      'Fiscalité',
      'Nationalité et séjour',
      'Propriété intellectuelle',
      'Recouvrement de créances',
    ],
    about:
      'Ostade répond à partir d’une base de droit algérien sélectionnée et cite toujours sa source. Les autres questions s’appuient sur des sources publiques fiables, clairement indiquées. Pour tout point juridique, vérifiez le texte consolidé avec un conseil.',
    disclaimer: 'Orientation générale, pas une consultation juridique. Vérifiez le texte consolidé au Journal officiel.',
    trial: 'Essai Pro',
    daysLeft: 'jours restants',
    plans: 'Offres',
    understood: 'Compris',
    confidence: 'Correspondance',
    followUps: 'Vous pouvez aussi demander',
    citation: 'Source',
    actions: 'Action préparée',
    confirm: 'Confirmer',
    cancel: 'Annuler',
    addSchedule: 'Ajouter au planning',
    open: 'Ouvrir',
    added: 'Ajouté à votre planning.',
    openSchedule: 'Ouvrir le planning',
    title: 'Titre',
    date: 'Date',
    time: 'Heure',
    needDateTime: 'Choisissez d’abord une date et une heure.',
    actionDone: 'Terminé',
    actionError: 'Impossible de terminer cette action.',
    guestSchedule: "L’ajout au planning est réservé aux comptes avocats.",
    fileMessage: 'Analyser ce document : {name}',
    uploadError: 'Impossible d’analyser ce fichier.',
    tooLarge: 'Ce fichier dépasse la limite d’analyse.',
    voiceUnsupported: 'L’entrée vocale n’est pas disponible ici. Saisissez votre question.',
    voiceUnavailable:
      'La voix naturelle n’a pas pu être préparée. Connectez-vous une fois à internet pour télécharger la voix arabe, ou activez le son dans la réponse.',
    micDenied: 'Accès au microphone refusé. Autorisez-le dans les réglages ou saisissez votre question.',
    noSpeech: 'Je n’ai rien entendu. Réessayez plus près du microphone.',
    micError: 'Impossible de traiter l’enregistrement. Réessayez ou saisissez votre question.',
    starting: 'Ouverture du microphone…',
    listening: 'J’écoute… parlez naturellement.',
    listenHint: 'Parlez naturellement — je réponds dès que vous marquez une pause.',
    transcribing: 'Transcription de votre question…',
    reviewTitle: 'Ai-je bien compris ?',
    reviewHint: 'Corrigez la transcription si besoin, puis demandez.',
    ask: 'Demander à Ostade',
    again: 'Reparler',
    stop: 'Arrêter',
    clear: 'Effacer',
    thinkingShort: 'Je comprends et vérifie les sources…',
    speaking: 'Ostade répond',
    ready: 'Touchez le micro pour parler',
    muted: 'Son coupé',
    unmute: 'Activer le son',
    typeInstead: 'Saisir plutôt…',
    close: 'Fermer',
    language: 'Langue',
    cameraTitle: 'Photographier un document',
    cameraHint: 'Cadrez la page, à plat et bien éclairée.',
    capture: 'Capturer',
    cameraStarting: 'Démarrage de la caméra…',
    cameraError: 'Caméra indisponible. Vérifiez les autorisations ou déposez une photo.',
    analysis: 'Analyse du document',
    detected: 'Sujet détecté',
    parties: 'Parties',
    dates: 'Dates',
    amounts: 'Montants',
    articles: 'Articles cités',
    caseNumbers: 'Numéros de dossier',
    risks: 'Points d’attention',
    nextChecks: 'Vérifications recommandées',
    excerpt: 'Texte extrait',
    chars: 'caractères',
    noText: 'Aucun texte lisible.',
    voiceIntro: 'Parlez simplement à Ostade — il répond dès que vous faites une pause. Aucun bouton.',
    speakNow: 'Parler',
    resumeListening: 'Reprendre l’écoute',
    autoHint: 'Conversation mains libres — le micro se rouvre après chaque réponse.',
    normal: 'Normal',
    complex: 'Complexe',
    normalHint: 'Une réponse rapide et ciblée.',
    complexHint: 'Rassemble toutes les sources sur le sujet et explique en profondeur.',
    deepThinking: 'Recherche approfondie — collecte des sources…',
    newQuestion: 'Nouvelle question',
    backToChat: 'Retour au chat',
    engineBuiltin: 'Algerian law base',
    engineModel: 'Ostade IA',
    engineWeb: 'Source web',
    engineDeep: 'Dossier approfondi',
    fastMode: 'Rapide',
    aiMode: 'IA active',
    onlineMode: 'IA en ligne',
    providerPrivacy:
      'Le mode en ligne envoie votre question, le contexte nécessaire aux suivis et les extraits pertinents à ce fournisseur. Consultez ses règles de confidentialité avant d’envoyer des informations confidentielles sur un client.',
    modelFallback: 'Aucune réponse générée par l’IA ; cette réponse s’appuie uniquement sur les sources disponibles :',
    fastModeHint:
      "Mode rapide : réponses en quelques secondes depuis la base juridique et le web, sans modèle IA en mémoire. Cliquez pour activer l'IA locale (plus lente, plus détaillée).",
    aiModeHint:
      "L'IA locale est active : elle utilise 2-3 Go de RAM et le processeur. Cliquez pour revenir au mode rapide.",
    listen: 'Écouter',
    lockedTitle: 'Votre essai Pro est terminé',
    lockedBody: 'Ostade est inclus dans Pro (2 000 DZD/mois) et Enterprise (5 000 DZD/mois).',
    aiProvider: 'Fournisseur IA',
    aiProviderHint: 'Utilisez votre propre clé. Elle reste enregistrée sur votre compte.',
    provider: 'Fournisseur',
    providerModel: 'Modèle',
    providerBaseUrl: 'URL de base',
    providerAdvanced: 'facultatif',
    providerKey: 'Clé API',
    providerKeyPlaceholder: 'Collez la clé…',
    providerKeySaved: 'Une clé est enregistrée pour ce fournisseur. Laissez vide pour la conserver.',
    providerServerKey: 'Le serveur dispose déjà d’une clé pour ce fournisseur.',
    providerGetKey: 'Obtenir une clé API',
    providerSave: 'Enregistrer',
    providerSaved: 'Fournisseur enregistré.',
    providerReset: 'Utiliser la configuration du serveur',
    providerResetDone: 'Retour à la configuration du serveur.',
    providerRequired: 'Choisissez d’abord un modèle.',
    providerCustomRequired: 'Un point de terminaison personnalisé exige une URL de base et un modèle.',
    providerReady: 'Prêt',
    providerNotReady: 'Clé requise',
    providerLocalGroup: 'Sur cet ordinateur',
    providerCloudGroup: 'Services cloud',
    detectModels: 'Détecter les modèles',
    detectingModels: 'Détection…',
    modelsFound: 'modèles trouvés',
    detectFailed: 'Aucun serveur de modèles ne répond. Démarrez-le puis réessayez.',
    localPresets: 'Logiciels locaux',
    show: 'Afficher',
    hide: 'Masquer',
    upgrade: 'Voir les offres',
    research: {
      title: 'Recherche approfondie',
      subtitle:
        'Ostade interroge les sites juridiques algériens officiels et lit aussi les liens ou le texte que vous collez, puis rédige un dossier sourcé.',
      question: 'Votre question de recherche',
      placeholder:
        'ex. Conditions et délais d’appel d’un jugement prud’homal (vous pouvez aussi coller des liens)',
      run: 'Rechercher',
      running: 'Recherche en cours…',
      stop: 'Arrêter',
      again: 'Nouvelle recherche',
      sourceList: 'Sources officielles',
      sourceHint: 'Ces sites sont interrogés en priorité et signalés lorsqu’ils figurent dans un dossier.',
      steps: {
        planning: 'Préparation de la recherche…',
        searching: 'Recherche sur les sites officiels…',
        fetching: 'Téléchargement des sources…',
        analyzing: 'Lecture et analyse de chaque document…',
        writing: 'Rédaction du dossier…',
      },
      found: 'résultats',
      downloaded: 'documents lus',
      noText: 'Aucun texte exploitable pour l’instant. Le dossier s’appuiera sur la base juridique.',
      answer: 'Dossier de recherche',
      keyPoints: 'Points clés',
      sources: 'Sources et preuves',
      files: 'Documents téléchargés',
      download: 'Télécharger',
      library: 'Dossiers enregistrés',
      emptyLibrary: 'Aucun dossier enregistré. Vos recherches restent sur cet appareil.',
      open: 'Ouvrir',
      delete: 'Supprimer',
      deleted: 'Dossier supprimé.',
      error: 'La recherche n’a pas pu aboutir. Vérifiez la connexion puis réessayez.',
      official: 'Officiel',
      reference: 'Référence',
      searched: 'résultats de recherche',
      docs: 'documents',
      officialCount: 'documents officiels',
      verify: 'Vérifiez le texte consolidé au Journal officiel avant de vous en servir.',
      offlineNote:
        'Enregistré sur cet appareil. Seules les recherches et les téléchargements sortent de votre ordinateur.',
      guest: 'Connectez-vous pour lancer une recherche approfondie et conserver vos dossiers.',
      retry: 'Réessayer',
      openLink: 'Ouvrir',
    },
  },
  ar: {
    badge: 'أستاذ · القانون الجزائري',
    tagline: 'أستاذ',
    subtitle:
      'اسأل عن القانون الجزائري أو عن أي موضوع آخر، بالعربية أو الفرنسية أو الإنجليزية. يقرأ أستاذ وثائقك، ويذكر المرجع، ويجهّز إجراءات تؤكدها بنفسك.',
    talkToOstade: 'تحدّث مع أستاذ',
    voiceMode: 'الوضع الصوتي',
    grounded: 'مبني على التشريع الجزائري',
    sources: 'الجريدة الرسمية',
    askPlaceholder: 'اسأل عن أي شيء — أو ألصق هنا روابط المصادر أو نصوصها.',
    send: 'إرسال',
    upload: 'تحليل وثيقة',
    uploadHint: 'PDF أو DOCX أو TXT أو صورة',
    camera: 'الكاميرا',
    takePhoto: 'التقط صورة',
    drop: 'أفلت ملفًا هنا لتحليله',
    analyzing: 'جارٍ قراءة الوثيقة…',
    thinking: 'يتحقق أستاذ من المصادر…',
    attach: 'إرفاق ملف',
    samples: 'جرّب سؤالًا',
    knowledge: 'المجالات',
    covered: [
      'الأسرة والميراث',
      'العمل',
      'العقود والمسؤولية',
      'التجارة والشيكات',
      'العقار والإيجار',
      'الإجراءات المدنية والجزائية',
      'الضرائب',
      'الجنسية والإقامة',
      'الملكية الفكرية',
      'استيفاء الديون',
    ],
    about:
      'يجيب أستاذ من قاعدة قانون جزائري منتقاة ويذكر مرجعه دائمًا. أما الأسئلة الأخرى فيستعين بمصادر عامة موثوقة ومعلنة بوضوح. وفي كل مسألة قانونية، تحقّق من النص المحدَّث مع محامٍ مختص.',
    disclaimer: 'إحاطة عامة وليست استشارة قانونية. تحقّق من النص المحدَّث في الجريدة الرسمية.',
    trial: 'تجربة Pro',
    daysLeft: 'أيام متبقية',
    plans: 'الخطط',
    understood: 'فهمت',
    confidence: 'مطابقة',
    followUps: 'يمكنك أن تسأل أيضًا',
    citation: 'المرجع',
    actions: 'إجراء جاهز',
    confirm: 'تأكيد',
    cancel: 'إلغاء',
    addSchedule: 'إضافة إلى الرزنامة',
    open: 'فتح',
    added: 'أُضيف إلى رزنامتك.',
    openSchedule: 'فتح الرزنامة',
    title: 'العنوان',
    date: 'التاريخ',
    time: 'الساعة',
    needDateTime: 'اختر التاريخ والساعة أولًا.',
    actionDone: 'تم',
    actionError: 'تعذّر إتمام هذا الإجراء.',
    guestSchedule: 'إضافة المواعيد إلى الرزنامة مخصصة لحسابات المحامين.',
    fileMessage: 'تحليل هذه الوثيقة: {name}',
    uploadError: 'تعذّر تحليل هذا الملف.',
    tooLarge: 'هذا الملف يتجاوز حد التحليل.',
    voiceUnsupported: 'الإدخال الصوتي غير متاح هنا. اكتب سؤالك أدناه.',
    voiceUnavailable:
      'تعذّر تجهيز الصوت الطبيعي. اتصل بالإنترنت مرة واحدة لتنزيل الصوت العربي، أو فعّل الصوت من الإجابة.',
    micDenied: 'تم رفض إذن الميكروفون. اسمح به في إعدادات الجهاز أو اكتب سؤالك.',
    noSpeech: 'لم أسمع شيئًا. أعد المحاولة أقرب إلى الميكروفون.',
    micError: 'تعذّرت معالجة التسجيل. أعد المحاولة أو اكتب سؤالك.',
    starting: 'جارٍ تشغيل الميكروفون…',
    listening: 'أسمعك… تكلّم بشكل طبيعي.',
    listenHint: 'تكلّم بشكل طبيعي — أُجيب فور توقّفك عن الكلام.',
    transcribing: 'جارٍ تفريغ سؤالك…',
    reviewTitle: 'هل فهمتك بشكل صحيح؟',
    reviewHint: 'عدّل النص إن لزم ثم اسأل.',
    ask: 'اسأل أستاذ',
    again: 'تكلّم مجددًا',
    stop: 'إيقاف',
    clear: 'مسح',
    thinkingShort: 'أفهم وأتحقق من المصادر…',
    speaking: 'أستاذ يجيب',
    ready: 'اضغط الميكروفون للتحدّث',
    muted: 'الصوت مغلق',
    unmute: 'تفعيل الصوت',
    typeInstead: 'اكتب بدلًا من ذلك…',
    close: 'إغلاق',
    language: 'اللغة',
    cameraTitle: 'تصوير وثيقة',
    cameraHint: 'ضع الصفحة داخل الإطار، مستوية ومضاءة جيدًا.',
    capture: 'التقاط',
    cameraStarting: 'جارٍ تشغيل الكاميرا…',
    cameraError: 'الكاميرا غير متاحة. تحقّق من الأذونات أو ارفع صورة بدلًا منها.',
    analysis: 'تحليل الوثيقة',
    detected: 'الموضوع المكتشف',
    parties: 'الأطراف',
    dates: 'التواريخ',
    amounts: 'المبالغ',
    articles: 'المواد المذكورة',
    caseNumbers: 'أرقام الملفات',
    risks: 'نقاط انتباه',
    nextChecks: 'تحققات موصى بها',
    excerpt: 'النص المستخرج',
    chars: 'حرفًا',
    noText: 'لا يوجد نص مقروء.',
    voiceIntro: 'تكلّم مع أستاذ مباشرة — يُجيب فور توقّفك، دون أي أزرار.',
    speakNow: 'تكلّم',
    resumeListening: 'استئناف الاستماع',
    autoHint: 'محادثة بدون أزرار — يعيد الميكروفون فتحه بعد كل إجابة.',
    normal: 'عادي',
    complex: 'معمّق',
    normalHint: 'إجابة سريعة ومركّزة.',
    complexHint: 'يجمع كل المعلومات المتوفرة عن الموضوع ثم يشرحها بالتفصيل.',
    deepThinking: 'بحث معمّق — أجمع المصادر…',
    newQuestion: 'سؤال جديد',
    backToChat: 'العودة إلى المحادثة',
    engineBuiltin: 'قاعدة القانون الجزائري',
    engineModel: 'Ostade AI',
    engineWeb: 'مصدر ويب',
    engineDeep: 'ملف معمّق',
    fastMode: 'سريع',
    aiMode: 'الذكاء مفعّل',
    onlineMode: 'ذكاء اصطناعي عبر الإنترنت',
    providerPrivacy:
      'يرسل الوضع المتصل سؤالك والسياق الضروري للمتابعة والمقتطفات ذات الصلة إلى هذا المزوّد. راجع سياسة الخصوصية لديه قبل إرسال معلومات سرية عن العملاء.',
    modelFallback: 'لم تُنشأ إجابة بالذكاء الاصطناعي؛ تعتمد هذه الإجابة على المصادر المتاحة فقط:',
    fastModeHint:
      'الوضع السريع: إجابات خلال ثوانٍ من قاعدة القانون والمصادر الإلكترونية دون تحميل نموذج الذكاء في الذاكرة. اضغط لتفعيل الذكاء المحلي (أبطأ وأكثر تفصيلًا).',
    aiModeHint:
      'الذكاء المحلي مفعّل: يستخدم 2-3 غيغابايت من الذاكرة والمعالج. اضغط للعودة إلى الوضع السريع.',
    listen: 'استمع',
    lockedTitle: 'انتهت تجربة Pro',
    lockedBody: 'أستاذ متاح في خطة Pro (2,000 د.ج شهريًا) وخطة Enterprise (5,000 د.ج شهريًا).',
    aiProvider: 'مزوّد الذكاء الاصطناعي',
    aiProviderHint: 'استخدم مفتاحك الخاص. يُحفظ في حسابك فقط.',
    provider: 'المزوّد',
    providerModel: 'النموذج',
    providerBaseUrl: 'عنوان الخدمة',
    providerAdvanced: 'اختياري',
    providerKey: 'مفتاح API',
    providerKeyPlaceholder: 'ألصق المفتاح…',
    providerKeySaved: 'يوجد مفتاح محفوظ لهذا المزوّد. اتركه فارغًا للاحتفاظ به.',
    providerServerKey: 'الخادم يملك مفتاحًا لهذا المزوّد بالفعل.',
    providerGetKey: 'احصل على مفتاح API',
    providerSave: 'حفظ',
    providerSaved: 'تم حفظ المزوّد.',
    providerReset: 'استخدام إعداد الخادم',
    providerResetDone: 'تمت العودة إلى إعداد الخادم.',
    providerRequired: 'اختر نموذجًا أولًا.',
    providerCustomRequired: 'الخدمة المخصّصة تحتاج إلى عنوان ونموذج.',
    providerReady: 'جاهز',
    providerNotReady: 'يحتاج مفتاحًا',
    providerLocalGroup: 'على هذا الجهاز',
    providerCloudGroup: 'خدمات سحابية',
    detectModels: 'اكتشاف النماذج',
    detectingModels: 'جارٍ الاكتشاف…',
    modelsFound: 'نموذجًا موجودًا',
    detectFailed: 'لم يستجب أي خادم نماذج. شغّله أولًا ثم أعد المحاولة.',
    localPresets: 'برامج محلية',
    show: 'إظهار',
    hide: 'إخفاء',
    upgrade: 'عرض الخطط',
    research: {
      title: 'بحث معمّق',
      subtitle:
        'يبحث أستاذ في المواقع القانونية الجزائرية الرسمية ويقرأ أيضًا الروابط أو النصوص التي تلصقها، ثم يكتب ملفًا موثّقًا بالمصادر.',
      question: 'سؤال البحث',
      placeholder: 'مثال: شروط وآجال الطعن في قرار محكمة العمل (يمكنك أيضًا لصق روابط المصادر)',
      run: 'ابحث',
      running: 'جارٍ البحث…',
      stop: 'إيقاف',
      again: 'بحث جديد',
      sourceList: 'المصادر الرسمية',
      sourceHint: 'تُبحث هذه المواقع أولًا وتُوسم كلما وردت في ملف.',
      steps: {
        planning: 'تخطيط البحث…',
        searching: 'البحث في المواقع الرسمية…',
        fetching: 'تنزيل المصادر…',
        analyzing: 'قراءة وتحليل كل وثيقة…',
        writing: 'كتابة الملف…',
      },
      found: 'نتيجة',
      downloaded: 'وثيقة مقروءة',
      noText: 'لا يوجد نص صالح بعد. سيعتمد الملف على قاعدة القانون.',
      answer: 'ملف البحث',
      keyPoints: 'النقاط الأساسية',
      sources: 'المصادر والأدلة',
      files: 'الوثائق المنزّلة',
      download: 'تنزيل',
      library: 'الملفات المحفوظة',
      emptyLibrary: 'لا يوجد ملف محفوظ بعد. تبقى أبحاثك على هذا الجهاز.',
      open: 'فتح',
      delete: 'حذف',
      deleted: 'تم حذف الملف.',
      error: 'لم يكتمل البحث. تحقّق من الاتصال ثم أعد المحاولة.',
      official: 'رسمي',
      reference: 'مرجع',
      searched: 'نتيجة بحث',
      docs: 'وثيقة',
      officialCount: 'وثيقة رسمية',
      verify: 'تحقّق من النص الموحّد في الجريدة الرسمية قبل الاعتماد عليه.',
      offlineNote: 'يُحفظ على هذا الجهاز. لا يغادر ملفك الحاسوب سوى البحث والتنزيل.',
      guest: 'سجّل الدخول لتشغيل البحث المعمّق وحفظ ملفاتك.',
      retry: 'أعد المحاولة',
      openLink: 'فتح',
    },
  },
}

const SAMPLE_FALLBACK = {
  ar: ['ما هي إجراءات الطلاق في الجزائر؟', 'طردوني من العمل دون إشعار، ما حقوقي؟', 'لدي شيك بدون رصيد، ما الخطوات؟'],
  fr: ['Quelle est la procédure de divorce en Algérie ?', 'J’ai été licencié sans préavis, quels sont mes droits ?', 'J’ai reçu un chèque sans provision, que faire ?'],
  en: ['What is the divorce procedure in Algeria?', 'I was fired without notice, what are my rights?', 'I received a bounced cheque, what should I do?'],
}

const isArabic = (lang) => lang === 'ar'

// Provider-settings strings added after the original copy blocks. Keeping them
// here avoids touching every language object for small, test-related labels.
const PROVIDER_EXTRA_COPY = {
  en: {
    providerKeyMissing: 'Paste the key or save this provider with one first.',
    testProvider: 'Test connection',
    testingProvider: 'Testing...',
    providerTested: 'Connection works.',
    testFailed: 'Connection failed.',
    providerKeyPrefix: 'Keys for this provider usually start with',
  },
  fr: {
    providerKeyMissing: "Collez la clé ou enregistrez-en une pour ce fournisseur d'abord.",
    testProvider: 'Tester la connexion',
    testingProvider: 'Test en cours...',
    providerTested: 'La connexion fonctionne.',
    testFailed: 'Échec de la connexion.',
    providerKeyPrefix: 'Les clés de ce fournisseur commencent souvent par',
  },
  ar: {
    providerKeyMissing: 'ألصق المفتاح أو احفظ مفتاحاً لهذا المزود أولاً.',
    testProvider: 'اختبار الاتصال',
    testingProvider: 'جارٍ الاختبار...',
    providerTested: 'الاتصال يعمل.',
    testFailed: 'فشل الاتصال.',
    providerKeyPrefix: 'عادةً تبدأ مفاتيح هذا المزود بـ',
  },
}

function copyFor(lang) {
  return {
    ...(COPY[lang] || COPY.en),
    ...(PROVIDER_EXTRA_COPY[lang] || PROVIDER_EXTRA_COPY.en),
  }
}

function historyFromMessages(messages) {
  const turns = []
  for (const message of messages || []) {
    if (message.role === 'user' && message.text && !message.file) {
      turns.push({ role: 'user', content: String(message.text).slice(0, 6000) })
    } else if (message.role === 'assistant' && message.result?.answer) {
      turns.push({ role: 'assistant', content: String(message.result.answer).slice(0, 2400) })
    }
  }
  return turns.slice(-8)
}

function inline(text) {
  return String(text)
    .split(/(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`)/g)
    .filter(Boolean)
    .map((part, index) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={index} className="font-semibold text-primary-900">
            {part.slice(2, -2)}
          </strong>
        )
      }
      if (part.startsWith('__') && part.endsWith('__')) {
        return (
          <strong key={index} className="font-semibold text-primary-900">
            {part.slice(2, -2)}
          </strong>
        )
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code key={index} className="px-1 py-0.5 rounded bg-primary-50 text-[0.9em]">
            {part.slice(1, -1)}
          </code>
        )
      }
      return <span key={index}>{part.replace(/(^|\s)\*(\S)/g, '$1$2')}</span>
    })
}

function RichText({ text, lang, className = '' }) {
  const direction = isArabic(lang) ? 'rtl' : 'ltr'
  const lines = String(text || '').split('\n')
  return (
    <div
      dir={direction}
      data-no-translate
      className={`space-y-2 text-sm leading-relaxed ${isArabic(lang) ? 'text-right' : 'text-left'} ${className}`}
    >
      {lines.map((line, index) => {
        const value = line.trim()
        if (!value) return null
        const bullet = value.match(/^(?:[-*+•·▪◦–—])\s+(.*)$/)
        if (bullet) {
          return (
            <div key={index} className="flex gap-2">
              <span className="mt-[7px] w-1.5 h-1.5 rounded-full bg-accent-500 shrink-0" />
              <p className="flex-1">{inline(bullet[1])}</p>
            </div>
          )
        }
        const numbered = value.match(/^(?:\(?\d{1,2}[.)\]]|[٠-٩]{1,2}[.)\]])\s*(.*)$/)
        if (numbered) {
          return (
            <div key={index} className="flex gap-2">
              <span className="mt-[1px] text-[11px] font-bold text-accent-700 shrink-0 w-4">
                {value.match(/^\(?\d{1,2}/)?.[0] || '•'}
              </span>
              <p className="flex-1">{inline(numbered[1])}</p>
            </div>
          )
        }
        const heading = value.match(/^#{1,6}\s*(.*)$/)
        if (heading) {
          return (
            <p key={index} className="font-semibold text-primary-900 pt-1">
              {inline(heading[1])}
            </p>
          )
        }
        if (/^\*\*.+\*\*$/.test(value)) {
          return (
            <p key={index} className="font-semibold text-primary-900 pt-1">
              {inline(value.slice(2, -2))}
            </p>
          )
        }
        if (/^(?:---+|___+|\*\*\*+)$/.test(value)) {
          return <hr key={index} className="border-primary-100" />
        }
        return <p key={index}>{inline(value)}</p>
      })}
    </div>
  )
}

// Fast mode is the default: the bundled 2-3 GB model is never started unless
// the member turns local AI on explicitly. Without it Ostade answers from the
// curated law base plus saved web sources in a few seconds.
const LOCAL_AI_PREF = 'mizan:ostade:local-ai'

function localAiPreferred() {
  if (typeof window === 'undefined') return false
  try {
    return window.localStorage.getItem(LOCAL_AI_PREF) === '1'
  } catch {
    return false
  }
}

function setLocalAiPreferred(enabled) {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(LOCAL_AI_PREF, enabled ? '1' : '0')
  } catch {}
}

/**
 * Ask the desktop shell to load the on-device model. It is a no-op in the web
 * build, for members who use their own provider, and while fast mode is on.
 */
async function ensureLocalModel() {
  if (!localAiPreferred()) return
  const bridge = typeof window !== 'undefined' ? window.mizan : null
  if (!bridge?.ensureLlm) return
  try {
    await bridge.ensureLlm()
  } catch {}
}

async function unloadLocalModel() {
  const bridge = typeof window !== 'undefined' ? window.mizan : null
  if (!bridge?.stopLlm) return
  try {
    await bridge.stopLlm()
  } catch {}
}

/**
 * Stream an answer from the local pipeline. Falls back to the regular JSON
 * endpoint when an older backend without /chat/stream is installed.
 *
 * ``local`` is false when the member uses a hosted provider; in that case the
 * bundled model is not loaded at all.
 */
async function streamAgentChat({ message, language, mode, history, onToken, local = true, fast = false }) {
  if (local) await ensureLocalModel()
  const token = getToken()
  // ``fast`` is the voice path: the backend skips a slow live lookup and uses
  // saved results so the first spoken sentence arrives immediately.
  const body = { message, language, mode, history, fast }
  let res
  try {
    res = await fetch('/api/agent/chat/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Cannot reach the Ostade engine. Is it running?', 0)
  }
  if (res.status === 404 || res.status === 405) {
    return api('/api/agent/chat', { method: 'POST', body })
  }
  if (res.status === 401) {
    throw new ApiError('Your session expired. Please sign in again.', 401)
  }
  if (!res.ok || !res.body) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch {}
    throw new ApiError(detail, res.status)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let final = null
  let streamed = ''
  const handleChunk = (chunk) => {
    for (const line of chunk.split('\n')) {
      if (!line.startsWith('data:')) continue
      const raw = line.slice(5).trim()
      if (!raw) continue
      let event
      try {
        event = JSON.parse(raw)
      } catch {
        continue
      }
      if (event.type === 'token' && typeof event.text === 'string') {
        streamed += event.text
        onToken?.(streamed, event.text)
      } else if (event.type === 'final' && event.result) {
        final = event.result
      } else if (event.type === 'error') {
        throw new ApiError(event.detail || 'The answer stream failed.', 500)
      }
    }
  }
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let index
    while ((index = buffer.indexOf('\n\n')) >= 0) {
      const chunk = buffer.slice(0, index)
      buffer = buffer.slice(index + 2)
      handleChunk(chunk)
    }
  }
  if (buffer.trim()) handleChunk(buffer)
  if (!final) throw new ApiError('The answer stream ended unexpectedly.', 0)
  return final
}

/* ------------------------------------------------------------------ */
/* Natural voice                                                        */
/* ------------------------------------------------------------------ */

function speechText(text, limit = 1600, lang = '') {
  let value = String(text || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/https?:\/\/\S+/g, ' ')
    .replace(/[【][^】]*[】]/g, ' ')
    .replace(/\[\d{1,3}\]/g, ' ')
    // A source block belongs on screen, not in the voice.
    .replace(/\n\s*(?:المصادر|المراجع|الروابط|sources?|references?|citations?|links?)\s*[:：][\s\S]*$/i, ' ')
    .replace(/^\s{0,3}#{1,6}\s*/gm, '')
    .replace(/^\s*(?:[-*+•·▪◦–—]|\(?\d{1,2}[.)\]]|[٠-٩]{1,2}[.)\]]|[A-Za-z][.)])\s+/gm, '')
    .replace(/\*\*|__|~~|`/g, '')
    .replace(/(^|\s)[*_](\S[^*_\n]*?)[*_](?=\s|$)/g, '$1$2')
    .replace(/^\s*>\s?/gm, '')
    .replace(/\|/g, ', ')
    .replace(/[*#]/g, ' ')
    .replace(/[ \t]+/g, ' ')
    .replace(/\s*\n\s*/g, '\n')
    .replace(/\n{2,}/g, '\n')
    .trim()
  const comma = lang === 'ar' ? '،' : ','
  value = value
    .split('\n')
    .map((line) => line.replace(/[\s,.;:،؛]+$/g, '').trim())
    .filter(Boolean)
    .join(`${comma} `)
    .replace(/\s*[,;]\s*/g, comma + ' ')
    .replace(new RegExp(`\\s*${comma}\\s*${comma}+`, 'g'), comma)
    .replace(/\s+([.!?%])/g, '$1')
    .replace(/([.!?])\1+/g, '$1')
    .replace(/\s+/g, ' ')
    .trim()
  if (value.length > limit) {
    const clipped = value.slice(0, limit)
    // Prefer stopping on a sentence boundary so the voice never ends in the
    // middle of an idea. Fall back to the last whole word.
    const stop = Math.max(
      clipped.lastIndexOf('. '),
      clipped.lastIndexOf('? '),
      clipped.lastIndexOf('؟ '),
      clipped.lastIndexOf('! '),
      clipped.lastIndexOf('، '),
      clipped.lastIndexOf('。')
    )
    value = stop >= limit * 0.45 ? clipped.slice(0, stop + 1) : clipped.replace(/\s+\S*$/, '') + '.'
  }
  return value
}

/**
 * One shared voice channel for the whole app. Every neural sentence, every
 * replay button and the browser fallback go through this bus, so starting a new
 * sentence always stops the previous one and voices never overlap.
 */
const voiceBus = {
  audio: null,
  url: '',
  token: 0,
  listeners: new Set(),
}

// Sentence-level speech streaming. The old flow waited for the whole answer,
// then for one long MP3, before the first sound. Now the first complete
// sentence is synthesised while the model is still writing, and the next one
// is fetched while the current one plays.
const speechCache = new Map()
const speechStream = {
  token: 0,
  lang: 'fr',
  buffer: '',
  consumed: 0,
  queue: [],
  playing: false,
  done: false,
  chunks: 0,
  limit: 2600,
  onEnd: null,
  onMissing: null,
}

function resetSpeechStream() {
  speechStream.buffer = ''
  speechStream.consumed = 0
  speechStream.queue = []
  speechStream.done = false
  speechStream.chunks = 0
  speechStream.onEnd = null
  speechStream.onMissing = null
}

/**
 * Split streamed Markdown into speakable sentence chunks. Complete sentences
 * are returned immediately; the unfinished tail stays buffered until the next
 * token or the final flush, so a sentence is never cut in half.
 */
function takeSpeechChunks(text, flush = false) {
  const chunks = []
  let buffer = String(text || '')
  const boundary = /[.!?؟۔](?:["'»”’)\]]*)\s+|\n+/g
  let start = 0
  let match
  while ((match = boundary.exec(buffer)) !== null) {
    const end = match.index + match[0].length
    const piece = buffer.slice(start, end).trim()
    if (piece) chunks.push(piece)
    start = end
  }
  buffer = buffer.slice(start)
  if (flush) {
    if (buffer.trim()) chunks.push(buffer.trim())
    buffer = ''
  } else if (buffer.length > 280) {
    // A long clause with no full stop yet: cut at the last natural separator
    // so the voice starts earlier instead of waiting for the end of a paragraph.
    const cut = Math.max(
      buffer.lastIndexOf('، '),
      buffer.lastIndexOf(', '),
      buffer.lastIndexOf('; '),
      buffer.lastIndexOf(' ')
    )
    if (cut > 120) {
      chunks.push(buffer.slice(0, cut + 1).trim())
      buffer = buffer.slice(cut + 1)
    }
  }
  return { chunks, buffer }
}

function speechCacheKey(lang, text) {
  return `${lang}|${text}`
}

function fetchSpeechBlob(text, lang) {
  const key = speechCacheKey(lang, text)
  if (speechCache.has(key)) return speechCache.get(key)
  const promise = (async () => {
    const controller = new AbortController()
    // A short sentence is quick; keep a generous ceiling for a slow link
    // without blocking the next chunk for the old 22 seconds.
    const timer = setTimeout(() => controller.abort(), 12000)
    try {
      const response = await api('/api/agent/speech', {
        method: 'POST',
        body: { text, language: lang },
        signal: controller.signal,
      })
      if (!response || typeof response.blob !== 'function') return null
      const blob = await response.blob()
      return blob && blob.size > 500 ? blob : null
    } catch {
      return null
    } finally {
      clearTimeout(timer)
    }
  })()
  speechCache.set(key, promise)
  if (speechCache.size > 80) {
    const oldest = speechCache.keys().next().value
    if (oldest) speechCache.delete(oldest)
  }
  return promise
}

function playSpeechBlob(blob, token) {
  return new Promise((resolve) => {
    let settled = false
    const done = () => {
      if (settled) return
      settled = true
      resolve()
    }
    let url = ''
    try {
      url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      voiceBus.audio = audio
      voiceBus.url = url
      audio.onended = done
      audio.onerror = () => {
        if (token !== voiceBus.token) {
          done()
          return
        }
        voiceBus.audio = null
        try {
          URL.revokeObjectURL(url)
        } catch {}
        if (voiceBus.url === url) voiceBus.url = ''
        done()
      }
      // Stopping from another control pauses the element; treat that as the
      // end of this chunk so the pump can exit instead of hanging.
      audio.onpause = done
      audio.play().catch(() => {
        if (token !== voiceBus.token) {
          done()
          return
        }
        voiceBus.audio = null
        try {
          URL.revokeObjectURL(url)
        } catch {}
        if (voiceBus.url === url) voiceBus.url = ''
        done()
      })
    } catch {
      done()
    }
  })
}

function pumpSpeech(token) {
  if (speechStream.playing) return
  speechStream.playing = true
  ;(async () => {
    while (token === voiceBus.token) {
      const item = speechStream.queue.shift()
      if (!item) break
      // Start the next download before waiting for this one to play: the
      // overlap hides the network round-trip almost completely.
      if (speechStream.queue.length) {
        fetchSpeechBlob(speechStream.queue[0].text, speechStream.queue[0].lang)
      }
      const blob = await fetchSpeechBlob(item.text, item.lang)
      if (token !== voiceBus.token) break
      if (blob) {
        speechStream.chunks += 1
        await playSpeechBlob(blob, token)
      } else if (speechStream.onMissing) {
        try {
          speechStream.onMissing()
        } catch {}
      }
    }
    speechStream.playing = false
    if (token !== voiceBus.token) return
    if (speechStream.done && !speechStream.queue.length) {
      const callback = speechStream.onEnd
      speechStream.onEnd = null
      voiceEmit(false)
      try {
        callback?.()
      } catch {}
    }
  })()
}

function voiceEmit(active) {
  voiceBus.listeners.forEach((listener) => {
    try {
      listener(active)
    } catch {}
  })
}

function stopEveryVoice() {
  voiceBus.token += 1
  resetSpeechStream()
  try {
    window.speechSynthesis?.cancel()
  } catch {}
  const audio = voiceBus.audio
  if (audio) {
    audio.onended = null
    audio.onerror = null
    try {
      audio.pause()
    } catch {}
    try {
      audio.src = ''
    } catch {}
  }
  voiceBus.audio = null
  if (voiceBus.url) {
    try {
      URL.revokeObjectURL(voiceBus.url)
    } catch {}
    voiceBus.url = ''
  }
  voiceEmit(false)
}

/**
 * Plays Ostade answers with the bundled neural male voices
 * (`POST /api/agent/speech`). If the network voice is unavailable it falls
 * back to the system speech synthesis, preferring a male voice.
 */
function useNeuralVoice(language) {
  const [speaking, setSpeaking] = useState(false)
  const [voiceMissing, setVoiceMissing] = useState(false)

  useEffect(() => {
    const listener = (active) => setSpeaking(active)
    voiceBus.listeners.add(listener)
    return () => {
      voiceBus.listeners.delete(listener)
    }
  }, [])

  const stop = useCallback(() => {
    stopEveryVoice()
  }, [])

  const finish = useCallback((token, onEnd) => {
    if (token !== voiceBus.token) return
    voiceBus.token += 1
    voiceBus.audio = null
    if (voiceBus.url) {
      try {
        URL.revokeObjectURL(voiceBus.url)
      } catch {}
      voiceBus.url = ''
    }
    voiceEmit(false)
    try {
      onEnd?.()
    } catch {}
  }, [])

  const browserSpeak = useCallback(
    (plain, speechLang, token, onEnd) => {
      if (typeof window === 'undefined' || !window.speechSynthesis) {
        finish(token, onEnd)
        return
      }
      try {
        const utterance = new SpeechSynthesisUtterance(plain)
        const locale = VOICE_LOCALES[speechLang] || 'en-US'
        utterance.lang = locale
        utterance.rate = 1
        utterance.pitch = 0.92
        const voices = window.speechSynthesis.getVoices() || []
        const male =
          /(male|thomas|guy|andrew|henri|ismael|hamed|shakir|claude|remy|youssef|karim|naayf|sami|david|mark)/i
        const sameLang = voices.filter((voice) => (voice.lang || '').toLowerCase().startsWith(speechLang))
        const chosen =
          sameLang.find((voice) => male.test(voice.name)) ||
          sameLang.find((voice) => (voice.lang || '').toLowerCase() === locale.toLowerCase()) ||
          sameLang[0]
        if (chosen) utterance.voice = chosen
        // There is no Arabic system voice on many Windows installs, so the
        // browser fallback would stay silent. Surface that instead of leaving
        // the member waiting.
        if (!sameLang.length) setVoiceMissing(true)
        utterance.onstart = () => {
          if (token === voiceBus.token) voiceEmit(true)
        }
        utterance.onend = () => finish(token, onEnd)
        utterance.onerror = () => finish(token, onEnd)
        window.speechSynthesis.speak(utterance)
      } catch {
        finish(token, onEnd)
      }
    },
    [finish]
  )

  const speak = useCallback(
    async (text, overrideLanguage, options = {}) => {
      const speechLang = overrideLanguage || language
      const plain = speechText(text, options.limit || 1600, speechLang)
      if (!plain) {
        try {
          options.onEnd?.()
        } catch {}
        return
      }
      stopEveryVoice()
      const token = voiceBus.token
      voiceEmit(true)

      const response = await (async () => {
        const controller = new AbortController()
        // Neural audio generation can take a few seconds on a slow link and
        // the backend tries more than one Arabic voice before giving up.
        const timer = setTimeout(() => controller.abort(), 22000)
        try {
          return await api('/api/agent/speech', {
            method: 'POST',
            body: { text: plain, language: speechLang },
            signal: controller.signal,
          })
        } catch {
          return null
        } finally {
          clearTimeout(timer)
        }
      })()

      if (token !== voiceBus.token) return
      if (response && typeof response.blob === 'function') {
        try {
          const blob = await response.blob()
          if (token !== voiceBus.token) return
          if (blob && blob.size > 800) {
            setVoiceMissing(false)
            const url = URL.createObjectURL(blob)
            const audio = new Audio(url)
            voiceBus.audio = audio
            voiceBus.url = url
            audio.onended = () => finish(token, options.onEnd)
            audio.onerror = () => {
              if (token !== voiceBus.token) return
              voiceBus.audio = null
              try {
                URL.revokeObjectURL(url)
              } catch {}
              if (voiceBus.url === url) voiceBus.url = ''
              browserSpeak(plain, speechLang, token, options.onEnd)
            }
            try {
              await audio.play()
              return
            } catch {
              voiceBus.audio = null
              try {
                URL.revokeObjectURL(url)
              } catch {}
              if (voiceBus.url === url) voiceBus.url = ''
            }
          }
        } catch {}
      }
      if (token === voiceBus.token) {
        browserSpeak(plain, speechLang, token, options.onEnd)
      }
    },
    [language, browserSpeak, finish]
  )

  /**
   * Start a streamed answer. Push the growing text as tokens arrive; each
   * completed sentence is spoken immediately, with the next one prefetched.
   * This is what makes Ostade answer aloud within about a second instead of
   * after the whole answer has been written and converted to audio.
   */
  const startStream = useCallback(
    (speechLang, onEnd, maxChars = 2600) => {
      stopEveryVoice()
      const token = voiceBus.token
      speechStream.token = token
      speechStream.lang = speechLang
      speechStream.limit = Math.max(400, maxChars)
      speechStream.onEnd = onEnd || null
      speechStream.onMissing = () => setVoiceMissing(true)
      let spoken = 0
      voiceEmit(true)

      const enqueue = (pieces) => {
        for (const piece of pieces) {
          if (spoken >= speechStream.limit) break
          const clean = speechText(piece, 600, speechLang)
          if (!clean) continue
          const room = speechStream.limit - spoken
          const text = clean.length > room ? clean.slice(0, room) : clean
          spoken += text.length
          speechStream.queue.push({ text, lang: speechLang })
        }
        pumpSpeech(token)
      }

      return {
        push(fullText) {
          if (token !== voiceBus.token) return
          const total = String(fullText || '')
          if (total.length <= speechStream.consumed) return
          const delta = total.slice(speechStream.consumed)
          speechStream.consumed = total.length
          const { chunks, buffer } = takeSpeechChunks(speechStream.buffer + delta)
          speechStream.buffer = buffer
          enqueue(chunks)
        },
        finish(finalText) {
          if (token !== voiceBus.token) return
          const tail = speechStream.buffer
          speechStream.buffer = ''
          enqueue(takeSpeechChunks(tail, true).chunks)
          speechStream.done = true
          if (
            !speechStream.chunks &&
            !speechStream.queue.length &&
            !speechStream.playing
          ) {
            // No audio at all (offline voice): fall back once for the whole
            // answer so the browser voice or the warning still works.
            speechStream.onEnd = null
            stopEveryVoice()
            if (finalText) {
              speak(finalText, speechLang, { limit: maxChars, onEnd })
            } else {
              voiceEmit(false)
              try {
                onEnd?.()
              } catch {}
            }
            return
          }
          pumpSpeech(token)
        },
        stop: stopEveryVoice,
      }
    },
    [speak]
  )

  useEffect(() => () => stopEveryVoice(), [])

  return { speak, startStream, stop, speaking, voiceMissing }
}

function ConfidencePill({ result, c }) {
  if (result?.confidence == null) return null
  const level = result.confidence_level || 'medium'
  const tone =
    level === 'high'
      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
      : level === 'low'
        ? 'bg-rose-50 text-rose-700 border-rose-200'
        : 'bg-amber-50 text-amber-700 border-amber-200'
  return (
    <span className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${tone}`}>
      {c.confidence} {Math.round(result.confidence * 100)}%
    </span>
  )
}

function CitationList({ citations, c }) {
  if (!citations?.length) return null
  return (
    <div className="mt-3 pt-3 border-t border-primary-100 space-y-1.5">
      <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.citation}</p>
      {citations.map((citation, index) => (
        <a
          key={`${citation.id || index}`}
          href={citation.url || 'https://www.joradp.dz/'}
          target="_blank"
          rel="noreferrer"
          data-no-translate
          className="flex items-start gap-2 text-[11px] text-primary-600 hover:text-primary-900 transition-colors"
        >
          <BookOpen className="w-3.5 h-3.5 mt-0.5 shrink-0 text-accent-600" />
          <span>
            <span className="font-semibold">{citation.title}</span>
            {citation.source ? <span className="text-primary-400"> — {citation.source}</span> : null}
          </span>
          <ExternalLink className="w-3 h-3 mt-0.5 shrink-0 opacity-60" />
        </a>
      ))}
    </div>
  )
}

function ActionCard({ action, lang, c, onNotify, guest }) {
  const router = useRouter()
  const schedule = action.type === 'schedule.add'
  const draft = action.draft || {}
  const [title, setTitle] = useState(draft.title || '')
  const [date, setDate] = useState(draft.date || '')
  const [time, setTime] = useState(draft.time || '')
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')

  if (!schedule) {
    return (
      <div className="mt-3 rounded-xl border border-primary-100 bg-primary-50/60 p-3">
        <p className="text-[11px] uppercase tracking-wide font-semibold text-primary-400">{c.actions}</p>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-primary-800" data-no-translate>{action.label}</p>
          <button
            type="button"
            onClick={() => router.push(action.path)}
            className="inline-flex items-center gap-1.5 text-xs font-semibold bg-primary-800 text-white px-3 py-1.5 rounded-lg hover:bg-primary-700 transition-colors"
          >
            {c.open} <ArrowRight className="w-3.5 h-3.5 rtl:rotate-180" />
          </button>
        </div>
      </div>
    )
  }

  if (guest) {
    return (
      <div className="mt-3 rounded-xl border border-primary-200 bg-primary-50/60 p-3">
        <div className="flex items-start gap-2">
          <Lock className="w-4 h-4 text-primary-500 mt-0.5 shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="text-[11px] uppercase tracking-wide font-semibold text-primary-400">{c.actions}</p>
            <p className="text-sm font-medium text-primary-900 mt-0.5" data-no-translate>{action.label}</p>
            <p className="mt-1.5 text-xs text-primary-500">{c.guestSchedule}</p>
          </div>
        </div>
      </div>
    )
  }

  const submit = async () => {
    setError('')
    if (!title.trim() || !date || !time) {
      setError(c.needDateTime)
      return
    }
    const start = new Date(`${date}T${time}:00`)
    if (Number.isNaN(start.getTime())) {
      setError(c.needDateTime)
      return
    }
    setSaving(true)
    try {
      await api('/api/schedule/events', {
        method: 'POST',
        body: {
          title: title.trim(),
          case_number: '',
          category: draft.category || 'civil',
          event_type: draft.event_type || 'hearing',
          court: '',
          room: '',
          client_name: '',
          location: '',
          starts_at: start.toISOString(),
          duration_minutes: Number(draft.duration_minutes) || 60,
          status: 'scheduled',
          priority: 'normal',
          reminder_minutes: 60,
          notes: draft.notes || '',
          outcome: '',
        },
      })
      setDone(true)
      onNotify?.(c.added)
    } catch (err) {
      setError(err.message || c.actionError)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mt-3 rounded-xl border border-accent-200 bg-accent-50/60 p-3">
      <div className="flex items-start gap-2">
        <CalendarPlus className="w-4 h-4 text-accent-700 mt-0.5 shrink-0" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-wide font-semibold text-accent-700">{c.actions}</p>
          <p className="text-sm font-medium text-primary-900 mt-0.5" data-no-translate>{action.label}</p>
        </div>
      </div>

      {done ? (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
            <CheckCircle2 className="w-4 h-4" /> {c.added}
          </span>
          <Link href="/schedule" className="text-xs font-semibold text-primary-700 hover:text-primary-900 underline underline-offset-2">
            {c.openSchedule}
          </Link>
        </div>
      ) : (
        <>
          <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
            <label className="sm:col-span-2 block">
              <span className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.title}</span>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                data-no-translate
                className="mt-1 w-full rounded-lg border border-primary-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-300"
              />
            </label>
            <label className="block">
              <span className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.date}</span>
              <input
                type="date"
                value={date}
                onChange={(event) => setDate(event.target.value)}
                className="mt-1 w-full rounded-lg border border-primary-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-300"
              />
            </label>
            <label className="block">
              <span className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.time}</span>
              <input
                type="time"
                value={time}
                onChange={(event) => setTime(event.target.value)}
                className="mt-1 w-full rounded-lg border border-primary-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-300"
              />
            </label>
          </div>
          {error ? <p className="mt-2 text-xs text-rose-600">{error}</p> : null}
          <button
            type="button"
            onClick={submit}
            disabled={saving}
            className="mt-3 inline-flex items-center gap-1.5 bg-primary-800 text-white text-xs font-semibold px-3 py-2 rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-60"
          >
            {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
            {c.confirm}
          </button>
        </>
      )}
    </div>
  )
}

function AnalysisCard({ analysis, c }) {
  if (!analysis) return null
  const lang = analysis.language || 'en'
  const lists = [
    [c.parties, analysis.parties],
    [c.dates, analysis.dates],
    [c.amounts, analysis.amounts],
    [c.articles, analysis.references],
    [c.caseNumbers, analysis.case_numbers],
  ].filter(([, values]) => Array.isArray(values) && values.length)

  return (
    <div className="mt-3 rounded-2xl border border-primary-100 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="w-8 h-8 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center shrink-0">
            <FileText className="w-4 h-4" />
          </span>
          <div className="min-w-0">
            <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.analysis}</p>
            <p className="text-sm font-semibold text-primary-900 truncate" data-no-translate>{analysis.filename}</p>
          </div>
        </div>
        <span className="text-[10px] text-primary-400" data-no-translate>
          {analysis.characters?.toLocaleString?.() || analysis.characters} {c.chars}
        </span>
      </div>

      <div className="mt-3">
        <RichText text={analysis.overview} lang={lang} />
      </div>

      {analysis.detected_type ? (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.detected}</span>
          <span className="text-[11px] font-semibold bg-primary-50 text-primary-800 px-2 py-0.5 rounded-full" data-no-translate>
            {analysis.detected_type.title}
          </span>
        </div>
      ) : null}

      {lists.length ? (
        <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3">
          {lists.map(([label, values]) => (
            <div key={label}>
              <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{label}</p>
              <div className="mt-1 flex flex-wrap gap-1">
                {values.slice(0, 8).map((value, index) => (
                  <span key={`${label}-${index}`} data-no-translate className="text-[11px] bg-surface-100 text-primary-700 px-2 py-0.5 rounded-full">
                    {value}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {analysis.risks?.length ? (
        <div className="mt-3 rounded-xl bg-amber-50 border border-amber-200 p-3">
          <p className="flex items-center gap-1.5 text-[11px] font-semibold text-amber-800">
            <AlertTriangle className="w-3.5 h-3.5" /> {c.risks}
          </p>
          <ul className="mt-1.5 space-y-1">
            {analysis.risks.map((risk, index) => (
              <li key={index} data-no-translate className="text-[11px] text-amber-900 leading-relaxed">• {risk}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {analysis.recommendations?.length ? (
        <div className="mt-3">
          <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.nextChecks}</p>
          <ul className="mt-1 space-y-1">
            {analysis.recommendations.map((item, index) => (
              <li key={index} data-no-translate className="text-[11px] text-primary-600 leading-relaxed">• {item}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <CitationList citations={analysis.citations} c={c} />
    </div>
  )
}

function AssistantMessage({ result, c, lang, onAsk, onNotify, onSpeak, guest }) {
  const engineLabel =
    result.engine === 'deep'
      ? c.engineDeep
      : result.engine === 'llm'
        ? c.engineModel
        : result.engine === 'web'
          ? c.engineWeb
          : c.engineBuiltin
  return (
    <div className="flex items-start gap-3">
      <span className="w-9 h-9 rounded-xl bg-primary-900 text-accent-300 flex items-center justify-center shrink-0 shadow-sm">
        <Scale className="w-4 h-4" />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-serif font-bold text-primary-900">Ostade</span>
          <span
            className="text-[9px] uppercase tracking-wide bg-accent-100 text-accent-800 px-1.5 py-0.5 rounded-full"
            title={result.model || undefined}
          >
            {result.engine === 'llm' ? result.provider_label || engineLabel : engineLabel}
          </span>
          <ConfidencePill result={result} c={c} />
          <button
            type="button"
            onClick={() =>
              onSpeak?.(result.speech || result.answer, result.speech_language || result.language || lang)
            }
            className="ms-auto inline-flex items-center gap-1 text-[10px] font-semibold text-primary-400 hover:text-primary-700 px-1.5 py-0.5 rounded-md hover:bg-primary-50 transition-colors"
            title={c.listen}
          >
            <Volume2 className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{c.listen}</span>
          </button>
        </div>
        {result.understanding ? (
          <p data-no-translate className={`mt-1 text-[11px] text-primary-400 ${isArabic(result.language) ? 'text-right' : ''}`} dir={isArabic(result.language) ? 'rtl' : 'ltr'}>
            {result.understanding}
          </p>
        ) : null}
        <div className="mt-2 rounded-2xl bg-white border border-primary-100 p-4 shadow-sm">
          {result.model_error ? (
            <p className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] leading-relaxed text-amber-900">
              <span className="font-semibold">{c.modelFallback}</span> {result.model_error}
            </p>
          ) : null}
          <RichText text={result.answer} lang={result.language || lang} />
          <CitationList citations={result.citations} c={c} />
          {result.actions?.length ? (
            <div className="space-y-2">
              {result.actions.map((action, index) => (
                <ActionCard key={`${action.type}-${index}`} action={action} lang={lang} c={c} onNotify={onNotify} guest={guest} />
              ))}
            </div>
          ) : null}
          {result.follow_ups?.length ? (
            <div className="mt-3 pt-3 border-t border-primary-100">
              <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.followUps}</p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {result.follow_ups.slice(0, 3).map((question, index) => (
                  <button
                    key={index}
                    type="button"
                    data-no-translate
                    onClick={() => onAsk(question)}
                    className="text-[11px] text-primary-600 bg-primary-50 hover:bg-primary-100 px-2.5 py-1 rounded-full transition-colors"
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>
          ) : null}
        </div>
        <p className="mt-1.5 text-[10px] text-primary-300" data-no-translate>{result.disclaimer}</p>
      </div>
    </div>
  )
}

function CameraModal({ open, onClose, onCapture, c }) {
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(true)

  useEffect(() => {
    if (!open) return undefined
    let cancelled = false
    setError('')
    setStarting(true)
    const start = async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('unsupported')
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false })
        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop())
          return
        }
        streamRef.current = stream
        if (videoRef.current) {
          videoRef.current.srcObject = stream
          await videoRef.current.play().catch(() => {})
        }
        setStarting(false)
      } catch (err) {
        setError(c.cameraError)
        setStarting(false)
      }
    }
    start()
    return () => {
      cancelled = true
      streamRef.current?.getTracks?.().forEach((track) => track.stop())
      streamRef.current = null
    }
  }, [open, c])

  const capture = () => {
    const video = videoRef.current
    if (!video || !video.videoWidth) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const context = canvas.getContext('2d')
    context.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(
      (blob) => {
        if (!blob) return
        const file = new File([blob], `camera-${Date.now()}.jpg`, { type: 'image/jpeg' })
        onCapture(file)
        onClose()
      },
      'image/jpeg',
      0.92
    )
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 z-[170] bg-primary-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-white rounded-2xl shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-primary-100">
          <div className="flex items-center gap-2">
            <Camera className="w-4 h-4 text-primary-600" />
            <h2 className="text-sm font-semibold text-primary-900">{c.cameraTitle}</h2>
          </div>
          <button type="button" onClick={onClose} className="p-1.5 rounded-lg hover:bg-primary-50 text-primary-400" aria-label={c.close}>
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="relative bg-primary-950 aspect-[4/3]">
          <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-contain" />
          {starting ? (
            <div className="absolute inset-0 flex items-center justify-center text-white/80 text-sm gap-2">
              <Loader2 className="w-4 h-4 animate-spin" /> {c.cameraStarting}
            </div>
          ) : null}
          {error ? (
            <div className="absolute inset-0 flex items-center justify-center p-6 text-center text-white/80 text-sm">{error}</div>
          ) : null}
        </div>
        <div className="px-4 py-3 bg-primary-50/60">
          <p className="text-[11px] text-primary-500">{c.cameraHint}</p>
          <div className="mt-2 flex justify-end gap-2">
            <button type="button" onClick={onClose} className="text-xs font-medium text-primary-600 px-3 py-2 rounded-lg hover:bg-white">
              {c.cancel}
            </button>
            <button
              type="button"
              onClick={capture}
              disabled={!!error || starting}
              className="inline-flex items-center gap-1.5 bg-primary-800 text-white text-xs font-semibold px-3 py-2 rounded-lg hover:bg-primary-700 disabled:opacity-50"
            >
              <Camera className="w-3.5 h-3.5" /> {c.capture}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Speech recording (local Whisper, with browser fallback)              */
/* ------------------------------------------------------------------ */

// Chromium's MediaRecorder blob cannot be decoded reliably inside Electron
// (decodeAudioData crashes the renderer on Windows), so the microphone is
// captured as raw PCM through an AudioWorklet and encoded to WAV by hand.
const PCM_WORKLET_SOURCE = `
class OstadePcmRecorder extends AudioWorkletProcessor {
  constructor() {
    super()
    this.parts = []
    this.count = 0
  }
  process(inputs) {
    const channel = inputs[0] && inputs[0][0]
    if (!channel) return true
    this.parts.push(new Float32Array(channel))
    this.count += channel.length
    if (this.count >= 2048) {
      const merged = new Float32Array(this.count)
      let offset = 0
      for (const part of this.parts) {
        merged.set(part, offset)
        offset += part.length
      }
      this.parts = []
      this.count = 0
      this.port.postMessage(merged, [merged.buffer])
    }
    return true
  }
}
registerProcessor('mizan-pcm-recorder', OstadePcmRecorder)
`

async function startPcmCapture(stream, onLevel) {
  const AudioCtx = typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext)
  if (!AudioCtx || typeof window.AudioWorkletNode === 'undefined') throw new Error('audio-unsupported')
  const context = new AudioCtx()
  if (!context.audioWorklet) throw new Error('audio-unsupported')
  const workletUrl = URL.createObjectURL(new Blob([PCM_WORKLET_SOURCE], { type: 'application/javascript' }))
  try {
    await context.audioWorklet.addModule(workletUrl)
  } catch (err) {
    URL.revokeObjectURL(workletUrl)
    try {
      await context.close()
    } catch {}
    throw err
  }
  const source = context.createMediaStreamSource(stream)
  const node = new AudioWorkletNode(context, 'mizan-pcm-recorder')
  const sink = context.createGain()
  sink.gain.value = 0
  const chunks = []
  node.port.onmessage = (event) => {
    if (event.data && event.data.length) {
      chunks.push(event.data)
      if (onLevel) {
        let sum = 0
        const data = event.data
        for (let i = 0; i < data.length; i += 1) sum += data[i] * data[i]
        onLevel(Math.sqrt(sum / data.length))
      }
    }
  }
  source.connect(node)
  node.connect(sink)
  sink.connect(context.destination)
  return { context, source, node, sink, chunks, rate: context.sampleRate, workletUrl }
}

async function releasePcmCapture(capture) {
  if (!capture) return { samples: new Float32Array(0), rate: 16000 }
  try {
    capture.node.port.onmessage = null
  } catch {}
  try {
    capture.source.disconnect()
  } catch {}
  try {
    capture.node.disconnect()
  } catch {}
  try {
    capture.sink.disconnect()
  } catch {}
  try {
    await capture.context.close()
  } catch {}
  try {
    URL.revokeObjectURL(capture.workletUrl)
  } catch {}
  let total = 0
  for (const part of capture.chunks) total += part.length
  const samples = new Float32Array(total)
  let offset = 0
  for (const part of capture.chunks) {
    samples.set(part, offset)
    offset += part.length
  }
  return { samples, rate: capture.rate }
}

function wavBlobFromSamples(samples, sampleRate) {
  const target = 16000
  const ratio = sampleRate > target ? sampleRate / target : 1
  const length = Math.max(1, Math.round(samples.length / ratio))
  const output = new Float32Array(length)
  for (let index = 0; index < length; index += 1) {
    const position = index * ratio
    const low = Math.floor(position)
    const fraction = position - low
    const first = samples[low] || 0
    const second = samples[low + 1] !== undefined ? samples[low + 1] : first
    output[index] = first + (second - first) * fraction
  }
  const buffer = new ArrayBuffer(44 + output.length * 2)
  const view = new DataView(buffer)
  const writeString = (offset, value) => {
    for (let index = 0; index < value.length; index += 1) view.setUint8(offset + index, value.charCodeAt(index))
  }
  writeString(0, 'RIFF')
  view.setUint32(4, 36 + output.length * 2, true)
  writeString(8, 'WAVE')
  writeString(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, target, true)
  view.setUint32(28, target * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  writeString(36, 'data')
  view.setUint32(40, output.length * 2, true)
  let offset = 44
  for (let index = 0; index < output.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, output[index]))
    view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true)
    offset += 2
  }
  return new Blob([view], { type: 'audio/wav' })
}

function OstadeOverlay({ open, onClose, initialLang, guest, local = true, providerLabel = '', onOpenProvider }) {
  const [voiceLang, setVoiceLang] = useState(initialLang)
  const [mode, setMode] = useState('normal')
  const [stage, setStage] = useState('idle')
  const [transcript, setTranscript] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [muted, setMuted] = useState(false)
  const [live, setLive] = useState('')
  const [typed, setTyped] = useState('')
  const [supported, setSupported] = useState(true)
  const [seconds, setSeconds] = useState(0)
  const captureRef = useRef(null)
  const streamRef = useRef(null)
  const timerRef = useRef(null)
  const tickRef = useRef(0)
  const recognitionRef = useRef(null)
  const spokenRef = useRef(null)
  const historyRef = useRef([])
  const startRef = useRef(null)
  const askRef = useRef(null)
  const langRef = useRef(initialLang)
  const modeRef = useRef('normal')
  const stageRef = useRef(stage)
  const openRef = useRef(open)
  const prevLangRef = useRef(initialLang)
  const startingRef = useRef(false)
  const startTokenRef = useRef(0)
  const spokeRef = useRef(false)
  const firstVoiceRef = useRef(0)
  const lastVoiceRef = useRef(0)
  const emptyStreakRef = useRef(0)
  const noiseFloorRef = useRef(0.0025)
  const speechMsRef = useRef(0)
  const lastFrameAtRef = useRef(0)

  const c = copyFor(voiceLang)
  const { speak, startStream, stop: stopSpeech, voiceMissing } = useNeuralVoice(voiceLang)

  langRef.current = voiceLang
  modeRef.current = mode
  stageRef.current = stage
  openRef.current = open

  const stopTracks = useCallback(() => {
    streamRef.current?.getTracks?.().forEach((track) => track.stop())
    streamRef.current = null
  }, [])

  const clearTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
  }, [])

  const stopRecorder = useCallback(() => {
    startTokenRef.current += 1
    clearTimer()
    try {
      recognitionRef.current?.stop()
    } catch {}
    recognitionRef.current = null
    const capture = captureRef.current
    captureRef.current = null
    if (capture) releasePcmCapture(capture)
    stopTracks()
  }, [clearTimer, stopTracks])

  const ask = async (text) => {
    const question = String(text || '').trim()
    if (!question) return
    stopRecorder()
    stopSpeech()
    setStage('thinking')
    setError('')
    setTranscript(question)
    setResult(null)
    setLive('')
    const speechLang = langRef.current
    // Voice-first pipeline: speak from the streamed model tokens instead of
    // waiting for the finished answer and a single long audio file.
    let stream = null
    if (!muted) {
      stream = startStream(speechLang, () => {
        if (!openRef.current) return
        setTimeout(() => {
          if (openRef.current && stageRef.current === 'answered') {
            startRef.current?.({ keep: true })
          }
        }, 420)
      })
    }
    const history = historyRef.current.slice(-12)
    try {
      const data = await streamAgentChat({
        message: question,
        language: speechLang,
        mode: modeRef.current,
        history,
        fast: true,
        onToken: (full) => {
          if (!openRef.current) return
          setLive(full)
          stream?.push(full)
        },
        local,
      })
      if (!openRef.current) {
        stream?.stop()
        return
      }
      const answer = String(data?.answer || '').slice(0, 4000)
      historyRef.current = [
        ...historyRef.current,
        { role: 'user', content: question },
        { role: 'assistant', content: answer },
      ].slice(-16)
      // The stream has already spoken (or is speaking) this answer; mark it so
      // the answered effect below does not read it a second time.
      if (stream) spokenRef.current = data
      setResult(data)
      setLive('')
      setStage('answered')
      stream?.finish(answer)
    } catch (err) {
      stream?.stop()
      if (!openRef.current) return
      setError(err.status === 402 ? c.lockedBody : err.message || c.micError)
      setLive('')
      setStage('error')
    }
  }
  askRef.current = ask

  const transcribe = async (wav) => {
    const attempt = async (language) => {
      const formData = new FormData()
      formData.append('file', wav, 'question.wav')
      if (language) formData.append('language', language)
      return api('/api/agent/transcribe', { method: 'POST', formData })
    }
    const first = await attempt(langRef.current)
    if ((first?.text || '').trim()) return first
    return attempt('')
  }

  const startBrowserRecognition = () => {
    const Recognition = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)
    if (!Recognition) {
      setSupported(false)
      setError(c.voiceUnsupported)
      setStage('idle')
      return
    }
    try {
      const recognition = new Recognition()
      recognition.lang = VOICE_LOCALES[langRef.current]
      recognition.interimResults = true
      recognition.continuous = false
      recognition.maxAlternatives = 1
      let collected = ''
      let interim = ''
      recognition.onresult = (event) => {
        let finalText = ''
        let interimText = ''
        for (let index = event.resultIndex; index < event.results.length; index += 1) {
          const piece = event.results[index][0]?.transcript || ''
          if (event.results[index].isFinal) finalText += `${piece} `
          else interimText += `${piece} `
        }
        if (finalText.trim()) {
          collected = `${collected} ${finalText}`.trim()
          interim = ''
          setTranscript(collected)
        } else if (interimText.trim()) {
          interim = `${collected} ${interimText}`.trim()
          setTranscript(interim)
        }
      }
      recognition.onerror = (event) => {
        const message =
          event.error === 'not-allowed' || event.error === 'service-not-allowed'
            ? c.micDenied
            : event.error === 'no-speech'
              ? c.noSpeech
              : c.micError
        setError(message)
        setStage('idle')
      }
      recognition.onend = () => {
        recognitionRef.current = null
        const finalText = (collected || interim).trim()
        if (finalText) {
          // Give the browser engine a moment to settle its last words before
          // sending the turn, so the end of the sentence is not lost.
          setTranscript(finalText)
          setTimeout(() => {
            if (openRef.current) askRef.current?.(finalText)
          }, 350)
        } else {
          setStage('idle')
          setError(c.noSpeech)
        }
      }
      recognitionRef.current = recognition
      recognition.start()
      setStage('listening')
    } catch (err) {
      setError(c.micError)
      setStage('idle')
    }
  }

  const finishListening = async () => {
    clearTimer()
    const capture = captureRef.current
    captureRef.current = null
    stopTracks()
    if (!capture) return
    setStage('transcribing')
    const restartIfHandsFree = () => {
      // Hands-free: a silent or untranslatable clip just restarts the mic.
      // After two in a row, give up and show the resume button instead of
      // looping on a dead microphone.
      emptyStreakRef.current += 1
      setStage('idle')
      if (openRef.current && emptyStreakRef.current < 2) {
        startRef.current?.({ keep: true })
      } else {
        setError(c.noSpeech)
      }
    }
    try {
      const { samples, rate } = await releasePcmCapture(capture)
      if (!openRef.current) return
      if (samples.length < (rate || 16000) * 0.4) {
        restartIfHandsFree()
        return
      }
      const wav = wavBlobFromSamples(samples, rate || 16000)
      const data = await transcribe(wav)
      if (!openRef.current) return
      const text = (data?.text || '').trim()
      if (text) {
        emptyStreakRef.current = 0
        // The backend can detect Arabic even when the interface is French.
        // Follow the spoken language so the answer and the voice match.
        const detected = data?.language
        if (['ar', 'fr', 'en'].includes(detected) && detected !== langRef.current) {
          langRef.current = detected
          prevLangRef.current = detected
          setVoiceLang(detected)
        }
        setTranscript(text)
        ask(text)
      } else {
        restartIfHandsFree()
      }
    } catch (err) {
      if (!openRef.current) return
      if (err?.status === 503) {
        // Build without the offline model: fall back to the browser engine.
        setStage('idle')
        startBrowserRecognition()
      } else {
        setStage('idle')
        setError(err?.message || c.micError)
      }
    }
  }

  const startListening = async (options = {}) => {
    if (!openRef.current || startingRef.current) return
    if (!navigator.mediaDevices?.getUserMedia) {
      setSupported(false)
      setError(c.voiceUnsupported)
      return
    }
    startingRef.current = true
    stopSpeech()
    stopRecorder()
    const token = startTokenRef.current
    setError('')
    setTranscript('')
    setLive('')
    if (!options.keep) setResult(null)
    setSeconds(0)
    tickRef.current = 0
    setStage('starting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      if (!openRef.current || token !== startTokenRef.current) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }
      streamRef.current = stream
      spokeRef.current = false
      firstVoiceRef.current = 0
      lastVoiceRef.current = 0
      speechMsRef.current = 0
      noiseFloorRef.current = 0.0025
      lastFrameAtRef.current = 0
      const capture = await startPcmCapture(stream, (level) => {
        // Adaptive energy VAD: learn the room tone while silent, then treat
        // anything clearly above it as speech. This keeps the turn open for
        // soft speakers and ignores steady background noise.
        const now = Date.now()
        const gap = lastFrameAtRef.current ? Math.min(300, now - lastFrameAtRef.current) : 0
        lastFrameAtRef.current = now
        const floor = noiseFloorRef.current
        const threshold = Math.max(VAD_MIN_LEVEL, floor * 2.2 + 0.003)
        if (level >= threshold) {
          if (!spokeRef.current) {
            spokeRef.current = true
            firstVoiceRef.current = now
          }
          lastVoiceRef.current = now
          if (gap) speechMsRef.current += gap
        } else if (!spokeRef.current) {
          noiseFloorRef.current = floor * 0.9 + level * 0.1
        }
      })
      if (!openRef.current || token !== startTokenRef.current) {
        releasePcmCapture(capture)
        stopTracks()
        return
      }
      captureRef.current = capture
      setStage('listening')
      timerRef.current = setInterval(() => {
        tickRef.current += 0.25
        setSeconds(Math.floor(tickRef.current))
        const now = Date.now()
        // If nobody has said anything for a while, silently reopen the mic
        // instead of recording and transcribing a long silent clip.
        if (!spokeRef.current && tickRef.current >= VAD_IDLE_RESTART_MS / 1000) {
          startRef.current?.({ keep: true })
          return
        }
        if (spokeRef.current && firstVoiceRef.current && now - firstVoiceRef.current >= VAD_MAX_TURN_MS) {
          finishListening()
          return
        }
        // End the turn only after enough speech and a genuinely natural pause.
        // Continuing to talk simply pushes the silence timer forward.
        if (
          spokeRef.current &&
          speechMsRef.current >= VAD_MIN_SPEECH_MS &&
          now - lastVoiceRef.current >= VAD_SILENCE_MS
        ) {
          finishListening()
        }
      }, 250)
    } catch (err) {
      if (token !== startTokenRef.current) return
      stopTracks()
      setStage('idle')
      setError(err?.name === 'NotAllowedError' || err?.name === 'SecurityError' ? c.micDenied : c.micError)
    } finally {
      startingRef.current = false
    }
  }
  startRef.current = startListening

  const stopListening = () => {
    finishListening()
  }

  const abortListening = () => {
    startTokenRef.current += 1
    clearTimer()
    const capture = captureRef.current
    captureRef.current = null
    if (capture) releasePcmCapture(capture)
    stopTracks()
    if (stageRef.current === 'listening' || stageRef.current === 'starting') {
      setStage('idle')
    }
  }

  const changeLang = (code) => {
    if (code === voiceLang) return
    stopRecorder()
    stopSpeech()
    langRef.current = code
    prevLangRef.current = code
    setVoiceLang(code)
    setStage('idle')
    setTranscript('')
    setResult(null)
    setError('')
    setLive('')
    spokenRef.current = null
    setTimeout(() => {
      if (openRef.current && stageRef.current === 'idle') startRef.current?.({ reset: true })
    }, 240)
  }

  const changeMode = (next) => {
    modeRef.current = next
    setMode(next)
    setError('')
  }

  useEffect(() => {
    if (!open) {
      stopRecorder()
      stopSpeech()
      return undefined
    }
    setVoiceLang(initialLang)
    langRef.current = initialLang
    prevLangRef.current = initialLang
    setStage('idle')
    setTranscript('')
    setResult(null)
    setError('')
    setLive('')
    setTyped('')
    setSeconds(0)
    spokenRef.current = null
    setSupported(typeof navigator !== 'undefined' && Boolean(navigator.mediaDevices?.getUserMedia))
    const timer = setTimeout(() => {
      if (openRef.current) startRef.current?.({ reset: true })
    }, 450)
    return () => clearTimeout(timer)
  }, [open, stopRecorder, stopSpeech])

  useEffect(() => {
    if (!open || prevLangRef.current === initialLang) return undefined
    prevLangRef.current = initialLang
    langRef.current = initialLang
    setVoiceLang(initialLang)
    stopSpeech()
    setError('')
    spokenRef.current = null
    if (stageRef.current === 'listening' || stageRef.current === 'starting') {
      setStage('idle')
      stopRecorder()
    }
    const timer = setTimeout(() => {
      if (openRef.current && stageRef.current === 'idle') startRef.current?.({ keep: true })
    }, 350)
    return () => clearTimeout(timer)
  }, [initialLang, open, stopRecorder, stopSpeech])

  useEffect(() => {
    if (stage !== 'answered' || !result) return undefined
    if (spokenRef.current === result) return undefined
    spokenRef.current = result
    if (muted) {
      const timer = setTimeout(() => {
        if (openRef.current && stageRef.current === 'answered') startRef.current?.({ keep: true })
      }, 2600)
      return () => clearTimeout(timer)
    }
    speak(result.speech || result.answer, result.speech_language || result.language || langRef.current, {
      limit: result.engine === 'deep' ? 2000 : 1600,
      onEnd: () => {
        if (!openRef.current) return
        setTimeout(() => {
          if (openRef.current && stageRef.current === 'answered') {
            startRef.current?.({ keep: true })
          }
        }, 420)
      },
    })
    return undefined
  }, [stage, result, muted, speak])

  if (!open) return null

  const listening = stage === 'listening'
  const status =
    stage === 'starting'
      ? c.starting
      : stage === 'listening'
        ? c.listening
        : stage === 'transcribing'
          ? c.transcribing
          : stage === 'thinking'
            ? mode === 'complex'
              ? c.deepThinking
              : c.thinkingShort
            : stage === 'answered'
              ? c.speaking
              : c.ready

  return (
    <div className="fixed inset-0 z-[165] bg-primary-950 text-white overflow-hidden" data-no-translate>
      <div className="absolute -top-32 -end-24 w-[28rem] h-[28rem] rounded-full bg-accent-500/10 blur-[110px] pointer-events-none" />
      <div className="absolute -bottom-40 -start-20 w-[30rem] h-[30rem] rounded-full bg-primary-500/20 blur-[120px] pointer-events-none" />
      <div className="relative h-full max-w-3xl mx-auto flex flex-col px-4 py-4 sm:py-6">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="w-10 h-10 rounded-xl bg-white/10 border border-white/10 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-accent-300" />
            </span>
            <div>
              <p className="text-[10px] uppercase tracking-[0.24em] text-accent-300/80">Ostade</p>
              <h2 className="text-lg font-serif font-bold">{c.voiceMode}</h2>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="hidden sm:flex items-center gap-1 bg-white/5 border border-white/10 rounded-full p-1">
              {['ar', 'fr', 'en'].map((code) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => changeLang(code)}
                  className={`px-2.5 py-1 rounded-full text-[10px] font-semibold uppercase tracking-wide transition-colors ${
                    voiceLang === code ? 'bg-accent-400 text-primary-950' : 'text-white/60 hover:text-white'
                  }`}
                >
                  {code === 'ar' ? 'AR' : code === 'fr' ? 'FR' : 'EN'}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() => {
                stopRecorder()
                stopSpeech()
                onOpenProvider?.()
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-white/5 border border-white/10 px-2.5 py-2 text-white/70 hover:text-white"
              title={c.aiProvider}
            >
              <Plus className="w-4 h-4" />
              <span className="hidden max-w-[130px] truncate text-[10px] font-semibold sm:inline">
                {providerLabel || c.aiProvider}
              </span>
            </button>
            <button
              type="button"
              onClick={() => {
                if (!muted) stopSpeech()
                setMuted((value) => !value)
              }}
              className="p-2 rounded-lg bg-white/5 border border-white/10 text-white/70 hover:text-white"
              title={muted ? c.unmute : c.muted}
            >
              {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={() => {
                stopRecorder()
                stopSpeech()
                onClose?.()
              }}
              className="p-2 rounded-lg bg-white/5 border border-white/10 text-white/70 hover:text-white"
              aria-label={c.close}
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="mt-3 flex flex-col items-center gap-1">
          <div className="inline-flex items-center rounded-full bg-white/5 border border-white/10 p-1">
            {[
              ['normal', c.normal],
              ['complex', c.complex],
            ].map(([value, label]) => (
              <button
                key={value}
                type="button"
                onClick={() => changeMode(value)}
                disabled={stage === 'thinking' || stage === 'transcribing'}
                className={`px-4 py-1.5 rounded-full text-[11px] font-semibold transition-colors disabled:opacity-50 ${
                  mode === value ? 'bg-accent-400 text-primary-950' : 'text-white/60 hover:text-white'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <p className="text-[10px] text-white/40">{mode === 'complex' ? c.complexHint : c.normalHint}</p>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto mt-2">
          <div className="flex flex-col items-center text-center">
            <div className={`relative my-3 ${listening ? 'scale-105' : ''} transition-transform`}>
              <span className="ostade-halo" />
              <span className="ostade-halo ostade-halo-delay" />
              <div className={`ostade-orb ${listening ? 'ostade-orb-listening' : ''}`}>
                <div className="absolute inset-0 flex items-center justify-center">
                  {listening ? (
                    <div className="ostade-bars text-accent-200">
                      <span /><span /><span /><span /><span />
                    </div>
                  ) : (
                    <Scale className="w-8 h-8 text-white/80" />
                  )}
                </div>
              </div>
            </div>
            <p className="text-sm text-white/70">
              {status}
              {listening ? <span className="ms-2 text-white/40 tabular-nums">{seconds}s</span> : null}
            </p>
            <p className="mt-1 text-[11px] text-white/40 max-w-md">
              {listening ? c.listenHint : stage === 'answered' ? c.autoHint : c.voiceIntro}
            </p>

            {error ? <p className="mt-3 text-xs text-rose-300 bg-rose-500/10 border border-rose-400/20 rounded-lg px-3 py-2">{error}</p> : null}
            {voiceMissing && !muted ? (
              <p className="mt-3 text-[11px] text-amber-200/90 bg-amber-400/10 border border-amber-300/20 rounded-lg px-3 py-2 max-w-md">
                {c.voiceUnavailable}
              </p>
            ) : null}

            {listening || stage === 'starting' ? (
              <button
                type="button"
                onClick={stopListening}
                disabled={stage === 'starting'}
                className="mt-5 inline-flex items-center gap-2 rounded-full bg-accent-400 text-primary-950 px-7 py-3 text-sm font-bold shadow-xl shadow-accent-500/20 hover:bg-accent-300 disabled:opacity-40"
              >
                <MicOff className="w-4 h-4" /> {c.stop}
              </button>
            ) : null}

            {stage === 'idle' || stage === 'error' || stage === 'answered' ? (
              <button
                type="button"
                onClick={() => startListening({ keep: true })}
                disabled={!supported}
                className="mt-5 inline-flex items-center gap-2 rounded-full bg-white/10 border border-white/15 px-5 py-2.5 text-xs font-semibold hover:bg-white/15 disabled:opacity-40"
              >
                <Mic className="w-4 h-4" /> {c.resumeListening}
              </button>
            ) : null}

            {stage === 'transcribing' ? (
              <div className="mt-5 inline-flex items-center gap-2 text-sm text-accent-200">
                <Loader2 className="w-4 h-4 animate-spin" /> {c.transcribing}
              </div>
            ) : null}

            {stage === 'thinking' && !live ? (
              <div className="mt-6 inline-flex items-center gap-2 text-sm text-accent-200">
                <Loader2 className="w-4 h-4 animate-spin" /> {mode === 'complex' ? c.deepThinking : c.thinkingShort}
              </div>
            ) : null}

            {live && stage === 'thinking' ? (
              <div className="mt-5 w-full max-w-2xl text-start">
                <div className="rounded-2xl bg-white/5 border border-white/10 p-4">
                  <div className="text-white/90" dir={isArabic(voiceLang) ? 'rtl' : 'ltr'}>
                    <RichText text={live} lang={voiceLang} />
                    <span className="inline-block w-2 h-4 -mb-0.5 ms-0.5 bg-accent-300/80 animate-pulse" />
                  </div>
                </div>
              </div>
            ) : null}

            {result && stage !== 'thinking' && stage !== 'transcribing' ? (
              <div className="mt-5 w-full max-w-2xl text-start">
                <div className="rounded-2xl bg-white/5 border border-white/10 p-4">
                  {result.understanding ? (
                    <p className="text-[11px] text-accent-200/80" dir={isArabic(result.language) ? 'rtl' : 'ltr'}>{result.understanding}</p>
                  ) : null}
                  <div className="mt-2 text-white/90">
                    <RichText text={result.answer} lang={result.language || voiceLang} />
                  </div>
                  <CitationList citations={result.citations} c={c} />
                  {result.actions?.length ? (
                    <div className="mt-2 space-y-2 bg-white rounded-xl p-1">
                      {result.actions.map((action, index) => (
                        <ActionCard key={index} action={action} lang={voiceLang} c={c} onNotify={() => {}} guest={guest} />
                      ))}
                    </div>
                  ) : null}
                </div>
                <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      speak(result.speech || result.answer, result.speech_language || result.language || langRef.current, {
                        limit: result.engine === 'deep' ? 2000 : 1600,
                      })
                    }
                    className="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-4 py-2 text-xs font-semibold hover:bg-white/15"
                  >
                    <Volume2 className="w-3.5 h-3.5" /> {c.listen}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      abortListening()
                      stopSpeech()
                      onClose?.()
                    }}
                    className="rounded-full px-4 py-2 text-xs font-medium text-white/60 hover:text-white"
                  >
                    {c.backToChat}
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>

        <div className="mt-3 flex items-center gap-2">
          <input
            value={typed}
            onChange={(event) => setTyped(event.target.value)}
            onFocus={() => {
              if (stageRef.current === 'listening' || stageRef.current === 'starting') abortListening()
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                const value = typed.trim()
                if (value) {
                  setTyped('')
                  ask(value)
                }
              }
            }}
            dir={isArabic(voiceLang) ? 'rtl' : 'ltr'}
            placeholder={c.typeInstead}
            className="flex-1 rounded-xl bg-white/10 border border-white/15 px-3 py-2.5 text-sm text-white placeholder:text-white/30 focus:outline-none focus:ring-2 focus:ring-accent-400/50"
          />
          <button
            type="button"
            onClick={() => {
              const value = typed.trim()
              if (value) {
                setTyped('')
                ask(value)
              }
            }}
            disabled={!typed.trim()}
            className="p-2.5 rounded-xl bg-accent-400 text-primary-950 disabled:opacity-40"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}

function ResearchSourceChip({ item, c, onOpen }) {
  return (
    <button
      type="button"
      onClick={() => onOpen?.(item.url)}
      className="w-full text-start rounded-xl border border-slate-200 bg-white px-2.5 py-2 hover:border-primary-300 hover:bg-primary-50/40 transition-colors"
      title={item.note || item.domain}
    >
      <div className="flex items-center gap-1.5">
        {item.official ? (
          <span className="shrink-0 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide">
            {c.research.official}
          </span>
        ) : null}
        <span className="text-[11px] font-semibold text-slate-700 truncate">{item.name}</span>
      </div>
      <div className="mt-0.5 flex items-center gap-1 text-[10px] text-slate-400">
        <Globe2 className="w-2.5 h-2.5" />
        <span className="truncate">{item.domain}</span>
      </div>
    </button>
  )
}

function ResearchModal({ open, onClose, c, lang, guest }) {
  const r = c.research
  const [question, setQuestion] = useState('')
  const [phase, setPhase] = useState('idle')
  const [step, setStep] = useState('planning')
  const [searchCount, setSearchCount] = useState(0)
  const [docCount, setDocCount] = useState(0)
  const [live, setLive] = useState('')
  const [dossier, setDossier] = useState(null)
  const [error, setError] = useState('')
  const [library, setLibrary] = useState([])
  const [catalog, setCatalog] = useState([])
  const [showSources, setShowSources] = useState(false)
  const [busyId, setBusyId] = useState('')
  const abortRef = useRef(null)
  const liveBoxRef = useRef(null)

  useEffect(() => {
    if (liveBoxRef.current) liveBoxRef.current.scrollTop = liveBoxRef.current.scrollHeight
  }, [live])

  useEffect(() => {
    if (!open) return undefined
    setError('')
    const controller = new AbortController()
    ;(async () => {
      try {
        const [data, saved] = await Promise.all([
          api(`/api/agent/sources?lang=${encodeURIComponent(lang)}`, { signal: controller.signal }),
          api('/api/agent/research?limit=30', { signal: controller.signal }).catch(() => null),
        ])
        if (!controller.signal.aborted) {
          setCatalog(data?.sources || [])
          if (saved?.items) setLibrary(saved.items)
        }
      } catch {}
    })()
    return () => controller.abort()
  }, [open, lang])

  useEffect(
    () => () => {
      try {
        abortRef.current?.abort()
      } catch {}
    },
    []
  )

  const loadLibrary = async () => {
    try {
      const saved = await api('/api/agent/research?limit=30')
      setLibrary(saved?.items || [])
    } catch {}
  }

  const stop = () => {
    try {
      abortRef.current?.abort()
    } catch {}
    abortRef.current = null
    setPhase('idle')
  }

  const run = async () => {
    const text = question.trim()
    if (!text || phase === 'running') return
    if (guest) {
      setError(r.guest)
      return
    }
    setError('')
    setDossier(null)
    setLive('')
    setSearchCount(0)
    setDocCount(0)
    setStep('planning')
    setPhase('running')
    const controller = new AbortController()
    abortRef.current = controller
    const token = getToken()
    let final = null
    try {
      const res = await fetch('/api/agent/research/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ question: text, language: lang }),
        signal: controller.signal,
      })
      if (res.status === 401) throw new ApiError(c.lockedBody, 401)
      if (!res.ok || !res.body) {
        let detail = r.error
        try {
          const data = await res.json()
          if (typeof data?.detail === 'string') detail = data.detail
        } catch {}
        throw new ApiError(detail, res.status)
      }
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let streamed = ''
      const handle = (chunk) => {
        for (const line of chunk.split('\n')) {
          if (!line.startsWith('data:')) continue
          const raw = line.slice(5).trim()
          if (!raw) continue
          let event
          try {
            event = JSON.parse(raw)
          } catch {
            continue
          }
          if (event.type === 'status') {
            if (event.step) setStep(event.step)
            if (event.count) setDocCount((value) => Math.max(value, event.count))
          } else if (event.type === 'search') {
            setSearchCount(event.count || 0)
          } else if (event.type === 'source') {
            setDocCount((value) => Math.max(value, event.index || 0))
          } else if (event.type === 'token' && typeof event.text === 'string') {
            streamed += event.text
            setLive(streamed)
          } else if (event.type === 'final' && event.result) {
            final = event.result
          } else if (event.type === 'error') {
            throw new ApiError(event.detail || r.error, 500)
          }
        }
      }
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        let index
        while ((index = buffer.indexOf('\n\n')) >= 0) {
          const chunk = buffer.slice(0, index)
          buffer = buffer.slice(index + 2)
          handle(chunk)
        }
      }
      if (buffer.trim()) handle(buffer)
      if (!final) throw new ApiError(r.error, 0)
      setDossier(final)
      setLive('')
      setPhase('done')
      loadLibrary()
    } catch (err) {
      if (err?.name === 'AbortError') return
      setError(err?.message || r.error)
      setPhase('error')
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
  }

  const openDossier = async (id) => {
    setBusyId(id)
    setError('')
    try {
      const data = await api(`/api/agent/research/${encodeURIComponent(id)}`)
      setDossier(data)
      setPhase('done')
      setQuestion(data?.question || '')
    } catch (err) {
      setError(err?.message || r.error)
    } finally {
      setBusyId('')
    }
  }

  const removeDossier = async (id) => {
    setBusyId(id)
    try {
      await api(`/api/agent/research/${encodeURIComponent(id)}`, { method: 'DELETE' })
      setLibrary((items) => items.filter((item) => item.id !== id))
      if (dossier?.id === id) {
        setDossier(null)
        setPhase('idle')
      }
    } catch (err) {
      setError(err?.message || r.error)
    } finally {
      setBusyId('')
    }
  }

  if (!open) return null

  const running = phase === 'running'
  const steps = ['searching', 'fetching', 'analyzing', 'writing']
  const activeIndex = Math.max(0, steps.indexOf(step === 'planning' ? 'searching' : step))
  const rtl = isArabic(lang)

  return (
    <div className="fixed inset-0 z-[170] bg-primary-950/70 backdrop-blur-sm overflow-y-auto" data-no-translate>
      <div className="min-h-full flex items-start justify-center p-3 sm:p-6">
        <div
          dir={rtl ? 'rtl' : 'ltr'}
          className="w-full max-w-5xl rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden"
        >
          <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-4 sm:px-6 py-4 bg-gradient-to-r from-primary-50/80 to-white">
            <div className="flex items-start gap-3">
              <span className="w-10 h-10 rounded-xl bg-primary-900 text-white flex items-center justify-center shrink-0">
                <BookMarked className="w-5 h-5" />
              </span>
              <div>
                <h2 className="text-lg font-serif font-bold text-primary-950">{r.title}</h2>
                <p className="mt-0.5 text-[11px] text-slate-500 max-w-xl leading-snug">{r.subtitle}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                stop()
                onClose?.()
              }}
              className="p-2 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              aria-label={c.close}
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_300px]">
            <div className="p-4 sm:p-6 space-y-4">
              <div>
                <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{r.question}</label>
                <textarea
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  placeholder={r.placeholder}
                  rows={3}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-800 outline-none focus:border-primary-400 focus:ring-2 focus:ring-primary-100 resize-y"
                  maxLength={30000}
                />
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  {running ? (
                    <button
                      type="button"
                      onClick={stop}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 text-white px-3 py-2 text-xs font-semibold hover:bg-slate-900"
                    >
                      <X className="w-3.5 h-3.5" /> {r.stop}
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={run}
                      disabled={!question.trim()}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-primary-900 text-white px-4 py-2 text-xs font-semibold hover:bg-primary-800 disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      <Search className="w-3.5 h-3.5" /> {dossier || phase === 'done' ? r.again : r.run}
                    </button>
                  )}
                  {running ? (
                    <span className="inline-flex items-center gap-1.5 text-[11px] text-primary-700">
                      <Loader2 className="w-3.5 h-3.5 animate-spin" /> {r.running}
                    </span>
                  ) : null}
                  {searchCount || docCount ? (
                    <span className="text-[11px] text-slate-400">
                      {searchCount} {r.found} · {docCount} {r.downloaded}
                    </span>
                  ) : null}
                </div>
              </div>

              {running || phase === 'done' ? (
                <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5">
                    {steps.map((name, index) => {
                      const complete = phase === 'done' || index < activeIndex
                      const active = running && index === activeIndex
                      return (
                        <div
                          key={name}
                          className={`rounded-lg px-2 py-1.5 text-[10px] font-semibold border ${
                            active
                              ? 'bg-primary-900 text-white border-primary-900'
                              : complete
                                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                : 'bg-white text-slate-400 border-slate-200'
                          }`}
                        >
                          {active ? <Loader2 className="inline w-3 h-3 me-1 animate-spin" /> : null}
                          {r.steps[name]}
                        </div>
                      )
                    })}
                  </div>
                </div>
              ) : null}

              {error ? (
                <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
                  <div className="flex-1">
                    {error}
                    {phase === 'error' ? (
                      <button type="button" onClick={run} className="ms-2 underline font-semibold">
                        {r.retry}
                      </button>
                    ) : null}
                  </div>
                </div>
              ) : null}

              {running && live ? (
                <div ref={liveBoxRef} className="rounded-xl border border-primary-100 bg-white p-4 max-h-80 overflow-y-auto">
                  <div className="flex items-center gap-2 text-[10px] uppercase tracking-wide text-primary-500 font-semibold mb-2">
                    <Sparkles className="w-3 h-3" /> {r.answer}
                  </div>
                  <div className="text-sm text-slate-800">
                    <RichText text={live} lang={lang} />
                  </div>
                </div>
              ) : null}

              {running && !live && docCount ? (
                <p className="text-[11px] text-slate-400">{r.noText}</p>
              ) : null}

              {dossier && !running ? (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center gap-1.5 text-[10px]">
                    <span className="rounded-full bg-primary-50 text-primary-700 border border-primary-200 px-2 py-0.5 font-semibold">
                      {dossier.stats?.searched || 0} {r.searched}
                    </span>
                    <span className="rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-0.5 font-semibold">
                      {dossier.stats?.downloaded || 0} {r.docs}
                    </span>
                    <span className="rounded-full bg-amber-50 text-amber-700 border border-amber-200 px-2 py-0.5 font-semibold">
                      {dossier.stats?.official || 0} {r.officialCount}
                    </span>
                    {dossier.provider ? (
                      <span className="rounded-full bg-slate-100 text-slate-600 border border-slate-200 px-2 py-0.5 font-semibold">
                        {dossier.provider}
                      </span>
                    ) : null}
                  </div>

                  <div className="rounded-2xl border border-slate-200 bg-white p-4">
                    <div className="flex items-center gap-2 text-[10px] uppercase tracking-wide text-primary-500 font-semibold">
                      <BookOpen className="w-3.5 h-3.5" /> {r.answer}
                    </div>
                    {dossier.model_error ? (
                      <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] leading-relaxed text-amber-900">
                        <span className="font-semibold">{c.modelFallback}</span> {dossier.model_error}
                      </p>
                    ) : null}
                    <div className="mt-2 text-sm text-slate-800">
                      <RichText text={dossier.answer} lang={dossier.language || lang} />
                    </div>
                  </div>

                  {dossier.key_points?.length ? (
                    <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4">
                      <p className="text-[10px] uppercase tracking-wide text-slate-500 font-semibold">{r.keyPoints}</p>
                      <ul className="mt-2 space-y-1.5">
                        {dossier.key_points.map((point, index) => (
                          <li key={index} className="text-xs text-slate-700 flex gap-2">
                            <span className="mt-1 w-1.5 h-1.5 rounded-full bg-primary-400 shrink-0" />
                            <span>{point}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  {dossier.citations?.length ? (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4">
                      <p className="text-[10px] uppercase tracking-wide text-slate-500 font-semibold">{r.sources}</p>
                      <div className="mt-2 space-y-1.5">
                        {dossier.citations.map((citation, index) => (
                          <a
                            key={citation.id || index}
                            href={citation.url}
                            target="_blank"
                            rel="noreferrer"
                            className="flex items-start gap-2 rounded-lg px-2 py-1.5 hover:bg-slate-50 border border-transparent hover:border-slate-200"
                          >
                            <span className="mt-0.5 text-[10px] font-bold text-slate-400 tabular-nums">[{index + 1}]</span>
                            <span className="flex-1 min-w-0">
                              <span className="block text-[11px] font-semibold text-slate-700 truncate">
                                {citation.title}
                              </span>
                              <span className="block text-[10px] text-slate-400 truncate">
                                {citation.source}
                                {citation.official ? ` · ${r.official}` : ''}
                              </span>
                            </span>
                            <ExternalLink className="w-3 h-3 text-slate-300 mt-1 shrink-0" />
                          </a>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {dossier.files?.length ? (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4">
                      <p className="text-[10px] uppercase tracking-wide text-slate-500 font-semibold">{r.files}</p>
                      <div className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                        {dossier.files.map((file) => (
                          <button
                            key={file.url}
                            type="button"
                            onClick={() => downloadFile(file.url, file.name).catch((err) => setError(err.message))}
                            className="flex items-center gap-2 rounded-lg border border-slate-200 px-2 py-1.5 text-start hover:border-primary-300 hover:bg-primary-50/40"
                          >
                            <FileText className="w-3.5 h-3.5 text-primary-500 shrink-0" />
                            <span className="flex-1 min-w-0">
                              <span className="block text-[10px] font-semibold text-slate-700 truncate">{file.name}</span>
                              <span className="block text-[9px] text-slate-400 truncate">{file.source}</span>
                            </span>
                            <Download className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                          </button>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  <p className="text-[10px] text-slate-400 flex items-start gap-1.5">
                    <ShieldCheck className="w-3 h-3 mt-0.5 shrink-0" />
                    <span>
                      {r.verify} {r.offlineNote}
                    </span>
                  </p>
                </div>
              ) : null}
            </div>

            <aside className="border-t lg:border-t-0 lg:border-s border-slate-100 bg-slate-50/50 p-4 sm:p-5 space-y-5">
              <div>
                <button
                  type="button"
                  onClick={() => setShowSources((value) => !value)}
                  className="w-full flex items-center justify-between gap-2 text-[10px] uppercase tracking-wide text-slate-500 font-semibold"
                >
                  <span className="inline-flex items-center gap-1.5">
                    <Globe2 className="w-3.5 h-3.5" /> {r.sourceList}
                  </span>
                  <span className="text-slate-400">{showSources ? '−' : '+'}</span>
                </button>
                {showSources ? (
                  <div className="mt-2 space-y-1.5 max-h-72 overflow-y-auto pe-1">
                    {catalog.map((item) => (
                      <ResearchSourceChip
                        key={item.id}
                        item={item}
                        c={c}
                        onOpen={(url) => window.open(url, '_blank', 'noreferrer')}
                      />
                    ))}
                  </div>
                ) : (
                  <p className="mt-1.5 text-[10px] text-slate-400 leading-snug">{r.sourceHint}</p>
                )}
              </div>

              <div>
                <p className="text-[10px] uppercase tracking-wide text-slate-500 font-semibold inline-flex items-center gap-1.5">
                  <BookMarked className="w-3.5 h-3.5" /> {r.library}
                </p>
                <div className="mt-2 space-y-1.5 max-h-80 overflow-y-auto pe-1">
                  {library.length ? (
                    library.map((item) => (
                      <div
                        key={item.id}
                        className={`rounded-lg border px-2 py-1.5 ${
                          dossier?.id === item.id
                            ? 'border-primary-300 bg-primary-50/60'
                            : 'border-slate-200 bg-white'
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => openDossier(item.id)}
                          disabled={busyId === item.id}
                          className="w-full text-start"
                        >
                          <span className="block text-[11px] font-semibold text-slate-700 line-clamp-2">
                            {item.question}
                          </span>
                          <span className="mt-0.5 block text-[9px] text-slate-400">
                            {String(item.created_at || '').slice(0, 10)} · {item.stats?.downloaded || item.source_count || 0}{' '}
                            {r.docs}
                          </span>
                        </button>
                        <div className="mt-1 flex items-center justify-end gap-1">
                          <button
                            type="button"
                            onClick={() => openDossier(item.id)}
                            disabled={busyId === item.id}
                            className="rounded px-1.5 py-0.5 text-[9px] font-semibold text-primary-600 hover:bg-primary-50"
                          >
                            {r.open}
                          </button>
                          <button
                            type="button"
                            onClick={() => removeDossier(item.id)}
                            disabled={busyId === item.id}
                            className="rounded p-0.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                            title={r.delete}
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-[10px] text-slate-400 leading-snug">{r.emptyLibrary}</p>
                  )}
                </div>
              </div>
            </aside>
          </div>
        </div>
      </div>
    </div>
  )
}

const LOCAL_PRESETS = [
  ['ollama', 'Ollama'],
  ['lmstudio', 'LM Studio'],
  ['llamacpp', 'llama.cpp'],
  ['vllm', 'vLLM'],
  ['jan', 'Jan'],
  ['koboldcpp', 'KoboldCpp'],
]

function ProviderModal({ open, onClose, providers, settings, onSaved, c }) {
  const [provider, setProvider] = useState('local')
  const [model, setModel] = useState('')
  const [baseUrl, setBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [detected, setDetected] = useState([])
  const [detecting, setDetecting] = useState(false)
  const [detectError, setDetectError] = useState('')
  const [testing, setTesting] = useState(false)
  const [keyDrafts, setKeyDrafts] = useState({})

  useEffect(() => {
    if (!open) return
    setProvider(settings?.provider || 'local')
    setModel(settings?.model || '')
    setBaseUrl(settings?.base_url || '')
    setApiKey('')
    setShowKey(false)
    setError('')
    setNotice('')
    setDetected([])
    setDetectError('')
    setTesting(false)
    setKeyDrafts({})
    // Only reset when the dialog opens; saving must not wipe the success note.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  if (!open) return null

  const meta = (providers || []).find((item) => item.id === provider) || null
  const current = settings?.provider === provider
  const savedKeyProviders = Array.isArray(settings?.saved_key_providers)
    ? settings.saved_key_providers
    : []
  const hasSavedKey =
    savedKeyProviders.includes(provider) ||
    (current && Boolean(settings?.saved_key)) ||
    (current && Boolean(settings?.using_server_key))
  // Every provider can list models: OpenAI-compatible vendors through
  // /models, Claude and Gemini through their native model APIs.
  const canDetect = Boolean(meta && provider !== 'local')
  const modelOptions = Array.from(new Set([...(meta?.models || []), ...detected]))

  const choose = (id) => {
    const next = (providers || []).find((item) => item.id === id) || null
    // Keep a pasted key per provider while the member compares services.
    setKeyDrafts((drafts) => ({ ...drafts, [provider]: apiKey }))
    setProvider(id)
    setModel(next?.default_model || '')
    setBaseUrl(next?.default_base_url || '')
    setApiKey(keyDrafts[id] || '')
    setError('')
    setNotice('')
    setDetected([])
    setDetectError('')
  }

  const detectModels = async () => {
    const target = (baseUrl || meta?.default_base_url || '').trim()
    if (!target) {
      setDetectError(c.providerRequired)
      return
    }
    setDetecting(true)
    setDetectError('')
    setDetected([])
    try {
      const body = { provider, base_url: target, model: model.trim() }
      if (apiKey.trim()) body.api_key = apiKey.trim()
      const data = await api('/api/agent/models', { method: 'POST', body })
      const models = Array.isArray(data?.models) ? data.models : []
      setDetected(models)
      if (models.length && (!model.trim() || !models.includes(model.trim()))) {
        setModel(models[0])
      }
      if (!models.length) {
        setDetectError(c.detectFailed)
      }
    } catch (err) {
      setDetectError(err?.message || c.detectFailed)
    } finally {
      setDetecting(false)
    }
  }

  const testConnection = async () => {
    if (!model.trim()) {
      setError(c.providerRequired)
      return
    }
    if (meta?.requires_key && !apiKey.trim() && !hasSavedKey) {
      setError(c.providerKeyMissing)
      return
    }
    setTesting(true)
    setError('')
    setNotice('')
    try {
      const body = { provider, model: model.trim(), base_url: baseUrl.trim() }
      if (apiKey.trim()) body.api_key = apiKey.trim()
      const data = await api('/api/agent/test', { method: 'POST', body })
      if (data?.ok) {
        setNotice(data.message || c.providerTested)
      } else {
        setError(data?.error || c.testFailed)
      }
    } catch (err) {
      setError(err.message || c.testFailed)
    } finally {
      setTesting(false)
    }
  }

  const save = async () => {
    if (!model.trim()) {
      setError(c.providerRequired)
      return
    }
    if (provider === 'custom' && (!baseUrl.trim() || !model.trim())) {
      setError(c.providerCustomRequired)
      return
    }
    if (meta?.requires_key && !apiKey.trim() && !hasSavedKey) {
      setError(c.providerKeyMissing)
      return
    }
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const body = { provider, model: model.trim(), base_url: baseUrl.trim() }
      if (apiKey.trim()) body.api_key = apiKey.trim()
      const data = await api('/api/agent/settings', { method: 'PUT', body })
      onSaved(data)
      setApiKey('')
      setKeyDrafts((drafts) => ({ ...drafts, [provider]: '' }))
      setNotice(c.providerSaved)
    } catch (err) {
      setError(err.message || c.actionError)
    } finally {
      setSaving(false)
    }
  }

  const reset = async () => {
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const data = await api('/api/agent/settings', { method: 'DELETE' })
      onSaved(data)
      setProvider(data.provider)
      setModel(data.model)
      setBaseUrl(data.base_url)
      setApiKey('')
      setKeyDrafts({})
      setNotice(c.providerResetDone)
    } catch (err) {
      setError(err.message || c.actionError)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[170] flex items-end sm:items-center justify-center bg-primary-950/60 backdrop-blur-sm p-0 sm:p-4"
      onClick={onClose}
    >
      <div
        className="w-full sm:max-w-lg max-h-[92dvh] overflow-y-auto rounded-t-2xl sm:rounded-2xl bg-white shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-primary-100 px-4 py-3">
          <div className="flex items-center gap-2">
            <span className="w-8 h-8 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center">
              <Plus className="w-4 h-4" />
            </span>
            <div>
              <h2 className="text-sm font-serif font-bold text-primary-900">{c.aiProvider}</h2>
              <p className="text-[10px] text-primary-400">{c.aiProviderHint}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="p-1.5 rounded-lg text-primary-400 hover:bg-primary-50" title={c.close}>
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-4 space-y-3">
          {meta?.group === 'cloud' ? (
            <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] leading-relaxed text-amber-900">
              {c.providerPrivacy}
            </p>
          ) : null}
          <label className="block">
            <span className="text-[11px] font-semibold text-primary-700">{c.provider}</span>
            <select
              value={provider}
              onChange={(event) => choose(event.target.value)}
              className="mt-1 w-full rounded-xl border border-primary-200 bg-surface-50 px-3 py-2.5 text-sm text-primary-900 focus:outline-none focus:ring-2 focus:ring-primary-300"
            >
              {[
                ['device', c.providerLocalGroup],
                ['cloud', c.providerCloudGroup],
              ].map(([groupId, label]) => {
                const items = (providers || []).filter(
                  (item) => (item.group || (item.local ? 'device' : 'cloud')) === groupId
                )
                if (!items.length) return null
                return (
                  <optgroup key={groupId} label={label}>
                    {items.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.display_model || item.label}
                      </option>
                    ))}
                  </optgroup>
                )
              })}
            </select>
          </label>

          <div>
            <p className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">{c.localPresets}</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {LOCAL_PRESETS.map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => choose(id)}
                  className={`rounded-full border px-2.5 py-1 text-[10px] font-semibold transition-colors ${
                    provider === id
                      ? 'border-primary-800 bg-primary-800 text-white'
                      : 'border-primary-200 bg-white text-primary-600 hover:border-primary-400'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {meta?.hint ? <p className="text-[10px] leading-relaxed text-primary-400">{meta.hint}</p> : null}

          <label className="block">
            <span className="text-[11px] font-semibold text-primary-700">{c.providerModel}</span>
            <div className="mt-1 flex gap-2">
              <input
                list={`ostade-models-${provider}`}
                value={model}
                onChange={(event) => setModel(event.target.value)}
                className="flex-1 min-w-0 rounded-xl border border-primary-200 bg-surface-50 px-3 py-2.5 text-sm text-primary-900 focus:outline-none focus:ring-2 focus:ring-primary-300"
                placeholder={meta?.default_model || ''}
                dir="ltr"
              />
              {canDetect ? (
                <button
                  type="button"
                  onClick={detectModels}
                  disabled={detecting}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-primary-200 px-3 text-[10px] font-semibold text-primary-600 hover:bg-primary-50 disabled:opacity-50 whitespace-nowrap"
                >
                  {detecting ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                  {detecting ? c.detectingModels : c.detectModels}
                </button>
              ) : null}
            </div>
            <datalist id={`ostade-models-${provider}`}>
              {modelOptions.map((name) => (
                <option key={name} value={name} />
              ))}
            </datalist>
            {detected.length ? (
              <p className="mt-1 text-[10px] font-semibold text-emerald-600">
                {detected.length} {c.modelsFound}
              </p>
            ) : null}
            {detectError ? <p className="mt-1 text-[10px] text-rose-600">{detectError}</p> : null}
          </label>

          {meta && (meta.requires_key || provider !== 'local') ? (
            <label className="block">
              <span className="text-[11px] font-semibold text-primary-700">
                {c.providerKey}{' '}
                {!meta.requires_key ? (
                  <span className="font-normal text-primary-300">({c.providerAdvanced})</span>
                ) : null}
              </span>
              <div className="mt-1 flex gap-2">
                <input
                  type={showKey ? 'text' : 'password'}
                  value={apiKey}
                  onChange={(event) => setApiKey(event.target.value)}
                  autoComplete="off"
                  spellCheck={false}
                  className="flex-1 rounded-xl border border-primary-200 bg-surface-50 px-3 py-2.5 text-sm text-primary-900 focus:outline-none focus:ring-2 focus:ring-primary-300"
                  placeholder={current && settings?.saved_key ? settings.key_hint : c.providerKeyPlaceholder}
                  dir="ltr"
                />
                <button
                  type="button"
                  onClick={() => setShowKey((value) => !value)}
                  className="px-3 rounded-xl border border-primary-200 text-primary-500 text-[11px] font-semibold hover:bg-primary-50"
                >
                  {showKey ? c.hide : c.show}
                </button>
              </div>
              {current && settings?.saved_key ? (
                <p className="mt-1 text-[10px] text-primary-400">{c.providerKeySaved}</p>
              ) : null}
              {current && settings?.using_server_key ? (
                <p className="mt-1 text-[10px] text-emerald-600">{c.providerServerKey}</p>
              ) : null}
              {meta?.key_prefixes?.length ? (
                <p className="mt-1 text-[10px] text-primary-400">
                  {c.providerKeyPrefix} <span dir="ltr">{meta.key_prefixes.join(', ')}</span>
                </p>
              ) : null}
            </label>
          ) : null}

          <label className="block">
            <span className="text-[11px] font-semibold text-primary-700">
              {c.providerBaseUrl} <span className="font-normal text-primary-300">({c.providerAdvanced})</span>
            </span>
            <input
              value={baseUrl}
              onChange={(event) => setBaseUrl(event.target.value)}
              className="mt-1 w-full rounded-xl border border-primary-200 bg-surface-50 px-3 py-2.5 text-sm text-primary-900 focus:outline-none focus:ring-2 focus:ring-primary-300"
              placeholder={meta?.default_base_url || ''}
              dir="ltr"
            />
          </label>

          {meta?.docs ? (
            <a
              href={meta.docs}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-accent-700 underline underline-offset-2"
            >
              {c.providerGetKey} <ExternalLink className="w-3 h-3" />
            </a>
          ) : null}

          {notice ? <p className="text-[11px] font-semibold text-emerald-600">{notice}</p> : null}
          {error ? <p className="text-[11px] font-semibold text-rose-600">{error}</p> : null}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={testConnection}
                disabled={saving || testing}
                className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-accent-700 hover:text-accent-900 disabled:opacity-50"
              >
                {testing ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                {testing ? c.testingProvider : c.testProvider}
              </button>
              <button
                type="button"
                onClick={reset}
                disabled={saving || testing}
                className="text-[11px] font-semibold text-primary-500 hover:text-primary-800 disabled:opacity-50"
              >
                {c.providerReset}
              </button>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl border border-primary-200 px-3.5 py-2 text-xs font-semibold text-primary-600 hover:bg-primary-50"
              >
                {c.cancel}
              </button>
              <button
                type="button"
                onClick={save}
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-xl bg-primary-800 px-4 py-2 text-xs font-semibold text-white hover:bg-primary-700 disabled:opacity-50"
              >
                {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null} {c.providerSave}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default function OstadePage() {
  const router = useRouter()
  const { lang } = useI18n()
  const c = copyFor(lang)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [info, setInfo] = useState(null)
  const [billing, setBilling] = useState(null)
  const [voiceOpen, setVoiceOpen] = useState(false)
  const [researchOpen, setResearchOpen] = useState(false)
  const [cameraOpen, setCameraOpen] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const [toast, setToast] = useState('')
  const [expired, setExpired] = useState(false)
  const [guest, setGuest] = useState(false)
  const [providerOpen, setProviderOpen] = useState(false)
  const [providers, setProviders] = useState([])
  const [agentSettings, setAgentSettings] = useState(null)
  const [localAi, setLocalAi] = useState(false)
  const fileRef = useRef(null)
  const listRef = useRef(null)
  const toastTimer = useRef(null)
  const { speak, stop: stopSpeech } = useNeuralVoice(lang)

  useEffect(() => {
    stopSpeech()
  }, [lang, stopSpeech])

  useEffect(() => {
    setLocalAi(localAiPreferred())
  }, [])

  const samples = info?.sample_questions?.[lang] || SAMPLE_FALLBACK[lang] || SAMPLE_FALLBACK.en
  const locked = expired || info?.locked === true
  // The member's saved override wins over the server default, matching the
  // backend's resolve_provider() order.
  const localProvider = (agentSettings?.provider || info?.provider || 'local') === 'local'

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    setGuest(getStoredUser()?.role === 'guest')
    let active = true
    api('/api/agent/info')
      .then((data) => {
        if (active) setInfo(data)
        // Only local members pay the cost of loading the 2-3 GB model; members
        // with their own hosted provider never start it.
        if (active && data?.provider === 'local' && localAiPreferred()) ensureLocalModel()
      })
      .catch(() => {})
    api('/api/billing/me')
      .then((data) => {
        if (active) setBilling(data)
      })
      .catch(() => {})
    api('/api/agent/providers')
      .then((data) => {
        if (active) setProviders(data?.providers || [])
      })
      .catch(() => {})
    api('/api/agent/settings')
      .then((data) => {
        if (active) setAgentSettings(data)
        if (active && data?.provider === 'local' && localAiPreferred()) ensureLocalModel()
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [router])

  useEffect(() => {
    const list = listRef.current
    if (list) list.scrollTop = list.scrollHeight
  }, [messages, sending, uploading])

  useEffect(() => {
    return () => {
      if (toastTimer.current) clearTimeout(toastTimer.current)
    }
  }, [])

  useEffect(() => {
    if (!locked) return
    setVoiceOpen(false)
    setCameraOpen(false)
  }, [locked])

  const notify = (text) => {
    setToast(text)
    if (toastTimer.current) clearTimeout(toastTimer.current)
    toastTimer.current = setTimeout(() => setToast(''), 4200)
  }

  const toggleLocalAi = () => {
    const next = !localAi
    setLocalAi(next)
    setLocalAiPreferred(next)
    if (next) {
      notify(c.aiModeHint)
      ensureLocalModel()
    } else {
      notify(c.fastModeHint)
      unloadLocalModel()
    }
  }

  const onProviderSaved = (snapshot) => {
    if (!snapshot) return
    setAgentSettings(snapshot)
    if (snapshot.provider === 'local') ensureLocalModel()
    setInfo((current) =>
      current
        ? {
            ...current,
            provider: snapshot.provider,
            provider_label: snapshot.label,
            local_model: snapshot.local,
            llm: {
              enabled: snapshot.ready,
              model: snapshot.model,
              model_label: snapshot.display_model,
              provider: snapshot.provider,
              kind: snapshot.kind,
            },
          }
        : current
    )
  }

  const send = async (text) => {
    const message = String(text || '').trim()
    if (!message || sending) return
    if (locked) {
      notify(c.lockedBody)
      return
    }
    const history = historyFromMessages(messages)
    setInput('')
    setSending(true)
    setMessages((current) => [...current, { id: `user-${Date.now()}`, role: 'user', text: message }])
    const assistantId = `assistant-${Date.now()}`
    let painted = false
    const paint = (full) => {
      if (!painted) {
        painted = true
        setMessages((current) => [
          ...current,
          {
            id: assistantId,
            role: 'assistant',
            result: { answer: full, language: lang, engine: 'llm', citations: [], follow_ups: [], actions: [] },
          },
        ])
        return
      }
      setMessages((current) =>
        current.map((item) =>
          item.id === assistantId ? { ...item, result: { ...item.result, answer: full } } : item
        )
      )
    }
    try {
      const data = await streamAgentChat({
        message,
        language: lang,
        mode: 'normal',
        history,
        onToken: (full) => paint(full),
        local: localProvider,
      })
      setMessages((current) => {
        if (current.some((item) => item.id === assistantId)) {
          return current.map((item) => (item.id === assistantId ? { ...item, result: data } : item))
        }
        return [...current, { id: assistantId, role: 'assistant', result: data }]
      })
    } catch (err) {
      if (err.status === 402) setExpired(true)
      setMessages((current) => [
        ...current.filter((item) => item.id !== assistantId),
        { id: `error-${Date.now()}`, role: 'assistant', error: err.status === 402 ? c.lockedBody : err.message || c.actionError },
      ])
    } finally {
      setSending(false)
    }
  }

  const analyzeFile = async (file) => {
    if (!file || uploading) return
    if (locked) {
      notify(c.lockedBody)
      return
    }
    const limitMb = info?.limits?.max_analysis_mb || 60
    if (file.size > limitMb * 1024 * 1024) {
      setMessages((current) => [
        ...current,
        { id: `error-${Date.now()}`, role: 'assistant', error: c.tooLarge },
      ])
      return
    }
    setUploading(true)
    setMessages((current) => [
      ...current,
      { id: `file-${Date.now()}`, role: 'user', text: c.fileMessage.replace('{name}', file.name), file: true },
    ])
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('language', lang === 'ar' || lang === 'fr' ? lang : '')
      const data = await api('/api/agent/analyze', { method: 'POST', formData })
      setMessages((current) => [...current, { id: `analysis-${Date.now()}`, role: 'assistant', analysis: data }])
    } catch (err) {
      if (err.status === 402) setExpired(true)
      setMessages((current) => [
        ...current,
        { id: `error-${Date.now()}`, role: 'assistant', error: err.status === 402 ? c.lockedBody : err.message || c.uploadError },
      ])
    } finally {
      setUploading(false)
    }
  }

  const onPickFile = (event) => {
    const file = event.target.files?.[0]
    if (file) analyzeFile(file)
    event.target.value = ''
  }

  const trialChip =
    billing?.trial_active && billing?.trial_days_left != null ? (
      <Link
        href="/billing"
        className="inline-flex items-center gap-1.5 text-[10px] font-semibold bg-accent-100 text-accent-900 border border-accent-300/60 px-2.5 py-1 rounded-full hover:bg-accent-200 transition-colors"
      >
        <Sparkles className="w-3.5 h-3.5" />
        {c.trial} · {billing.trial_days_left} {c.daysLeft}
      </Link>
    ) : null

  return (
    <div className="h-[calc(100dvh-4rem)] overflow-hidden bg-surface-50" data-no-translate>
      <div className="container mx-auto px-3 sm:px-4 py-3 sm:py-4 max-w-6xl h-full flex flex-col gap-3">
        {/* compact identity bar */}
        <section className="relative overflow-hidden rounded-2xl bg-primary-950 text-white px-4 py-3 sm:px-6 sm:py-3.5 shadow-lg shadow-primary-950/15 shrink-0">
          <div className="absolute -top-24 -end-10 w-[20rem] h-[20rem] rounded-full bg-accent-500/15 blur-[90px] pointer-events-none" />
          <div className="absolute -bottom-28 -start-16 w-[22rem] h-[22rem] rounded-full bg-primary-500/20 blur-[100px] pointer-events-none" />
          <div className="relative flex flex-wrap items-center gap-x-4 gap-y-2">
            <span className="w-10 h-10 rounded-xl bg-white/10 border border-white/10 flex items-center justify-center shrink-0">
              <Scale className="w-5 h-5 text-accent-300" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
                <h1 className="text-xl sm:text-2xl font-serif font-bold tracking-tight leading-none">{c.tagline}</h1>
                <span className="text-[9px] uppercase tracking-[0.22em] text-accent-300/80">{c.badge}</span>
                {trialChip}
              </div>
              <p className="mt-1 text-[11px] sm:text-xs text-white/60 leading-snug line-clamp-2">{c.subtitle}</p>
              <div className="mt-1.5 hidden sm:flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] text-white/45">
                <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-3 h-3 text-accent-300" /> {c.grounded}</span>
                <span className="inline-flex items-center gap-1.5"><Languages className="w-3 h-3 text-accent-300" /> AR · FR · EN</span>
                <a href="https://www.joradp.dz/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 hover:text-white/80">
                  <BookOpen className="w-3 h-3 text-accent-300" /> {c.sources}
                </a>
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {localProvider ? (
                <button
                  type="button"
                  onClick={toggleLocalAi}
                  title={localAi ? c.aiModeHint : c.fastModeHint}
                  className={`inline-flex items-center justify-center gap-1.5 rounded-xl px-2.5 sm:px-3 py-2.5 text-[11px] font-bold border transition-colors ${
                    localAi
                      ? 'bg-accent-400 text-primary-950 border-accent-400 hover:bg-accent-300'
                      : 'bg-white/10 text-white border-white/15 hover:bg-white/15'
                  }`}
                >
                  {localAi ? <Sparkles className="w-3.5 h-3.5" /> : <Gauge className="w-3.5 h-3.5" />}
                  <span className="hidden sm:inline">{localAi ? c.aiMode : c.fastMode}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setProviderOpen(true)}
                  title={c.providerPrivacy}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-accent-300/50 bg-accent-300/15 px-2.5 sm:px-3 py-2.5 text-[11px] font-bold text-accent-100"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>{agentSettings?.label || info?.provider_label || c.onlineMode}</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => (locked ? notify(c.lockedBody) : setVoiceOpen(true))}
                disabled={locked}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-accent-400 text-primary-950 px-3.5 sm:px-5 py-2.5 text-xs sm:text-sm font-bold shadow-lg shadow-accent-500/20 hover:bg-accent-300 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <Mic className="w-4 h-4" /> <span className="hidden sm:inline">{c.talkToOstade}</span>
              </button>
              <button
                type="button"
                onClick={() => (locked ? notify(c.lockedBody) : fileRef.current?.click())}
                disabled={locked}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-white/10 border border-white/15 text-white px-3 sm:px-4 py-2.5 text-xs sm:text-sm font-semibold hover:bg-white/15 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                title={c.upload}
              >
                <Paperclip className="w-4 h-4" /> <span className="hidden sm:inline">{c.upload}</span>
              </button>
              <button
                type="button"
                onClick={() => (locked ? notify(c.lockedBody) : setCameraOpen(true))}
                disabled={locked}
                className="hidden sm:inline-flex items-center justify-center gap-2 rounded-xl bg-white/5 border border-white/10 text-white/80 px-4 py-2.5 text-sm font-medium hover:bg-white/10 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                title={c.takePhoto}
              >
                <Camera className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setProviderOpen(true)}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-white/5 border border-white/10 text-white/80 px-2.5 sm:px-3 py-2.5 hover:bg-white/10 transition-colors"
                title={`${c.aiProvider}: ${agentSettings?.label || info?.provider_label || c.provider}`}
              >
                <Plus className="w-4 h-4" />
                <span className="hidden max-w-[110px] truncate text-[11px] font-semibold md:inline">
                  {agentSettings?.label || info?.provider_label || c.aiProvider}
                </span>
              </button>
            </div>
          </div>
        </section>

        {locked ? (
          <div className="flex shrink-0 flex-col gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-3 sm:flex-row sm:items-center sm:justify-between sm:p-4">
            <div className="flex items-start gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-700">
                <Lock className="h-4 w-4" />
              </span>
              <div>
                <p className="text-sm font-semibold text-amber-900">{c.lockedTitle}</p>
                <p className="mt-0.5 text-[12px] leading-relaxed text-amber-800/80">{c.lockedBody}</p>
              </div>
            </div>
            <Link
              href="/billing"
              className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-primary-900 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-primary-800"
            >
              {c.upgrade} <ArrowRight className="h-3.5 w-3.5 rtl:rotate-180" />
            </Link>
          </div>
        ) : null}

        <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_280px] gap-3 lg:gap-4">
          <section
            className={`bg-white rounded-2xl border ${dragActive ? 'border-accent-400 ring-2 ring-accent-200' : 'border-primary-100'} shadow-sm flex flex-col min-h-0 h-full relative overflow-hidden`}
            onDragOver={(event) => {
              event.preventDefault()
              if (!locked) setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(event) => {
              event.preventDefault()
              setDragActive(false)
              if (locked) {
                notify(c.lockedBody)
                return
              }
              const file = event.dataTransfer.files?.[0]
              if (file) analyzeFile(file)
            }}
          >
            <div className="flex items-center justify-between px-4 py-2.5 border-b border-primary-100 shrink-0">
              <div className="flex items-center gap-2 min-w-0">
                <span className="w-8 h-8 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center shrink-0">
                  <Scale className="w-4 h-4" />
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-serif font-bold text-primary-900 leading-tight">Ostade</p>
                  <p className="text-[10px] text-primary-400 truncate">{c.grounded}</p>
                </div>
              </div>
              <div className="flex items-center gap-1 shrink-0">
                <button
                  type="button"
                  onClick={() => setProviderOpen(true)}
                  className="inline-flex items-center gap-1 rounded-lg border border-primary-100 bg-primary-50/70 px-2 py-1.5 text-[11px] font-semibold text-primary-600 hover:border-primary-300 hover:text-primary-900"
                  title={`${c.aiProvider}: ${agentSettings?.label || info?.provider_label || c.provider}`}
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span className="hidden max-w-[110px] truncate sm:inline">
                    {agentSettings?.label || info?.provider_label || c.aiProvider}
                  </span>
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : setResearchOpen(true))} disabled={locked} className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary-600 hover:text-primary-900 px-2 py-1.5 rounded-lg hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed" title={c.research.title}>
                  <BookMarked className="w-3.5 h-3.5" /> <span className="hidden md:inline">{c.research.title}</span>
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : setVoiceOpen(true))} disabled={locked} className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary-600 hover:text-primary-900 px-2 py-1.5 rounded-lg hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed">
                  <Mic className="w-3.5 h-3.5" /> <span className="hidden sm:inline">{c.voiceMode}</span>
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : fileRef.current?.click())} disabled={locked} className="p-1.5 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed" title={c.attach}>
                  <Paperclip className="w-4 h-4" />
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : setCameraOpen(true))} disabled={locked} className="p-1.5 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed" title={c.camera}>
                  <Camera className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div ref={listRef} className="flex-1 min-h-0 overflow-y-auto px-3 sm:px-5 py-4 space-y-5">
              {messages.map((message) => {
                if (message.role === 'user') {
                  return (
                    <div key={message.id} className="flex justify-end">
                      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-primary-800 text-white px-4 py-3 text-sm shadow-sm">
                        {message.file ? <FileText className="w-3.5 h-3.5 inline me-1.5 text-accent-300" /> : null}
                        <span data-no-translate>{message.text}</span>
                      </div>
                    </div>
                  )
                }
                if (message.analysis) {
                  return <AnalysisCard key={message.id} analysis={message.analysis} c={c} />
                }
                if (message.error) {
                  return (
                    <div key={message.id} className="flex items-start gap-2 text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-xl px-3 py-2">
                      <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
                      <span>{message.error}</span>
                    </div>
                  )
                }
                return (
                  <AssistantMessage
                    key={message.id}
                    result={message.result}
                    c={c}
                    lang={lang}
                    onAsk={(question) => send(question)}
                    onNotify={notify}
                    onSpeak={speak}
                    guest={guest}
                  />
                )
              })}

              {uploading || (sending && messages[messages.length - 1]?.role !== 'assistant') ? (
                <div className="flex items-center gap-2 text-xs text-primary-400 ps-12">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  {uploading ? c.analyzing : c.thinking}
                </div>
              ) : null}

              {messages.length === 0 ? (
                <div className="ps-0 sm:ps-12">
                  <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.samples}</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {samples.slice(0, 4).map((question, index) => (
                      <button
                        key={index}
                        type="button"
                        data-no-translate
                        onClick={() => send(question)}
                        disabled={locked}
                        className="text-[11px] text-primary-700 bg-primary-50 hover:bg-primary-100 border border-primary-100 px-2.5 py-1.5 rounded-full transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>

            <div className="border-t border-primary-100 p-2.5 sm:p-3 bg-white shrink-0">
              <div className="flex items-end gap-2">
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : fileRef.current?.click())} disabled={locked} className="p-2.5 rounded-xl text-primary-400 hover:text-primary-800 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed" title={c.attach}>
                  <Paperclip className="w-4 h-4" />
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : setCameraOpen(true))} disabled={locked} className="p-2.5 rounded-xl text-primary-400 hover:text-primary-800 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed" title={c.camera}>
                  <Camera className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={() => (locked ? notify(c.lockedBody) : setResearchOpen(true))}
                  disabled={locked}
                  className="p-2.5 rounded-xl text-primary-500 hover:text-primary-800 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed"
                  title={c.research.title}
                >
                  <BookMarked className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={() => (locked ? notify(c.lockedBody) : setVoiceOpen(true))}
                  disabled={locked}
                  className="p-2.5 rounded-xl text-accent-700 hover:text-accent-800 hover:bg-accent-50 disabled:opacity-40 disabled:cursor-not-allowed"
                  title={c.voiceMode}
                >
                  <Mic className="w-4 h-4" />
                </button>
                <textarea
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  disabled={locked}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && !event.shiftKey) {
                      event.preventDefault()
                      send(input)
                    }
                  }}
                  rows={1}
                  dir={isArabic(lang) ? 'rtl' : 'ltr'}
                  placeholder={locked ? c.lockedTitle : c.askPlaceholder}
                  maxLength={30000}
                  className="flex-1 resize-none rounded-xl border border-primary-200 bg-surface-50 px-3 py-3 text-sm text-primary-900 placeholder:text-primary-300 focus:outline-none focus:ring-2 focus:ring-primary-300 disabled:opacity-60 max-h-28"
                />
                <button
                  type="button"
                  onClick={() => send(input)}
                  disabled={locked || sending || !input.trim()}
                  className="p-3 rounded-xl bg-primary-800 text-white hover:bg-primary-700 disabled:opacity-40 transition-colors"
                  title={c.send}
                >
                  {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4 rtl:rotate-180" />}
                </button>
              </div>
              <div className="mt-1.5 flex items-center justify-between gap-2 px-1">
                <p className="text-[10px] text-primary-300 truncate">{c.disclaimer}</p>
                <span className="shrink-0 inline-flex items-center gap-1 text-[10px] font-semibold text-accent-700">
                  <Sparkles className="w-3 h-3" /> Ostade
                </span>
              </div>
            </div>

            {dragActive ? (
              <div className="absolute inset-0 z-10 bg-primary-950/70 backdrop-blur-sm flex flex-col items-center justify-center text-white gap-2 pointer-events-none">
                <FileText className="w-9 h-9 text-accent-300" />
                <p className="text-sm font-semibold">{c.drop}</p>
                <p className="text-[11px] text-white/60">{c.uploadHint}</p>
              </div>
            ) : null}
          </section>

          <aside className="hidden lg:flex flex-col gap-3 min-h-0 overflow-y-auto pe-0.5">
            <div className="bg-white rounded-2xl border border-primary-100 shadow-sm p-4">
              <div className="flex items-center gap-2">
                <span className="w-7 h-7 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center">
                  <FileText className="w-3.5 h-3.5" />
                </span>
                <h2 className="text-sm font-serif font-bold text-primary-900">{c.upload}</h2>
              </div>
              <p className="mt-1 text-[11px] text-primary-400">{c.uploadHint}</p>
              <div className="mt-3 grid grid-cols-2 gap-2">
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : fileRef.current?.click())} disabled={locked} className="inline-flex flex-col items-center gap-1.5 rounded-xl border border-dashed border-primary-200 bg-primary-50/60 px-2 py-3 text-[11px] font-medium text-primary-600 hover:border-primary-300 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed">
                  <Paperclip className="w-4 h-4" /> {c.attach}
                </button>
                <button type="button" onClick={() => (locked ? notify(c.lockedBody) : setCameraOpen(true))} disabled={locked} className="inline-flex flex-col items-center gap-1.5 rounded-xl border border-dashed border-primary-200 bg-primary-50/60 px-2 py-3 text-[11px] font-medium text-primary-600 hover:border-primary-300 hover:bg-primary-50 disabled:opacity-40 disabled:cursor-not-allowed">
                  <Camera className="w-4 h-4" /> {c.camera}
                </button>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-primary-100 shadow-sm p-4">
              <div className="flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-accent-600" />
                <h2 className="text-sm font-serif font-bold text-primary-900">{c.knowledge}</h2>
              </div>
              <ul className="mt-2.5 grid grid-cols-1 gap-1.5">
                {c.covered.map((item) => (
                  <li key={item} className="flex items-center gap-2 text-[11px] text-primary-600">
                    <CheckCircle2 className="w-3 h-3 text-emerald-500 shrink-0" /> {item}
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-[10px] leading-relaxed text-primary-400">{c.about}</p>
            </div>

            <div className="rounded-2xl border border-accent-200 bg-accent-50/70 p-4">
              <p className="flex items-center gap-1.5 text-[11px] font-semibold text-accent-900">
                <ShieldCheck className="w-4 h-4" /> {c.grounded}
              </p>
              <p className="mt-1 text-[10px] leading-relaxed text-accent-800/80">{c.disclaimer}</p>
              <a href="https://www.joradp.dz/" target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-[10px] font-semibold text-accent-800 underline underline-offset-2">
                {c.sources} <ExternalLink className="w-3 h-3" />
              </a>
              {info?.entries ? <p className="mt-2 text-[10px] text-accent-700/70">{info.entries} · {c.knowledge}</p> : null}
            </div>

            <button
              type="button"
              onClick={() => (locked ? notify(c.lockedBody) : setResearchOpen(true))}
              disabled={locked}
              className="text-start bg-white rounded-2xl border border-primary-100 shadow-sm p-4 hover:border-primary-300 transition-colors disabled:opacity-50"
            >
              <div className="flex items-center gap-2">
                <span className="w-7 h-7 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center">
                  <BookMarked className="w-3.5 h-3.5" />
                </span>
                <h2 className="text-sm font-serif font-bold text-primary-900">{c.research.title}</h2>
              </div>
              <p className="mt-2 text-[10px] leading-relaxed text-primary-400">{c.research.subtitle}</p>
              <span className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-primary-700">
                {c.research.run} <ArrowRight className="w-3 h-3 rtl:rotate-180" />
              </span>
            </button>

            <button
              type="button"
              onClick={() => setProviderOpen(true)}
              className="text-start bg-white rounded-2xl border border-primary-100 shadow-sm p-4 hover:border-primary-300 transition-colors"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="w-7 h-7 rounded-lg bg-primary-900 text-accent-300 flex items-center justify-center">
                    <Plus className="w-3.5 h-3.5" />
                  </span>
                  <h2 className="text-sm font-serif font-bold text-primary-900">{c.aiProvider}</h2>
                </div>
                <span
                  className={`rounded-full px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide ${
                    (agentSettings?.ready ?? info?.llm?.enabled)
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  {(agentSettings?.ready ?? info?.llm?.enabled) ? c.providerReady : c.providerNotReady}
                </span>
              </div>
              <p className="mt-2 text-[11px] font-semibold text-primary-700">
                {agentSettings?.label || info?.provider_label || c.provider}
              </p>
              <p className="text-[10px] text-primary-400 break-all" dir="ltr">
                {agentSettings?.display_model || info?.llm?.model_label || agentSettings?.model || info?.llm?.model || ''}
              </p>
              <p className="mt-1.5 text-[10px] leading-relaxed text-primary-400">{c.aiProviderHint}</p>
            </button>

            {billing?.trial_active ? (
              <Link href="/billing" className="block rounded-2xl border border-primary-200 bg-white p-4 hover:border-primary-300 transition-colors shadow-sm">
                <p className="text-[10px] uppercase tracking-wide text-primary-400 font-semibold">{c.trial}</p>
                <p className="mt-1 text-sm font-semibold text-primary-900">{billing.trial_days_left} {c.daysLeft}</p>
                <span className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-primary-700">
                  {c.plans} <ArrowRight className="w-3 h-3 rtl:rotate-180" />
                </span>
              </Link>
            ) : null}
          </aside>
        </div>
      </div>

      <input
        ref={fileRef}
        type="file"
        accept=".pdf,.docx,.txt,.md,.csv,.json,.png,.jpg,.jpeg,.webp,.tif,.tiff,.bmp"
        onChange={onPickFile}
        className="hidden"
      />

      <CameraModal open={cameraOpen} onClose={() => setCameraOpen(false)} onCapture={analyzeFile} c={c} />
      <ResearchModal open={researchOpen} onClose={() => setResearchOpen(false)} c={c} lang={lang} guest={guest} />
      <ProviderModal
        open={providerOpen}
        onClose={() => setProviderOpen(false)}
        providers={providers}
        settings={agentSettings}
        onSaved={onProviderSaved}
        c={c}
      />
      <OstadeOverlay
        open={voiceOpen}
        onClose={() => setVoiceOpen(false)}
        initialLang={lang}
        guest={guest}
        local={localProvider}
        providerLabel={agentSettings?.label || info?.provider_label || ''}
        onOpenProvider={() => {
          setVoiceOpen(false)
          setProviderOpen(true)
        }}
      />

      {toast ? (
        <div className="fixed bottom-5 left-1/2 -translate-x-1/2 z-[180] rounded-full bg-primary-900 text-white text-xs font-semibold px-4 py-2 shadow-xl">
          <CheckCircle2 className="w-3.5 h-3.5 inline me-1.5 text-emerald-300" /> {toast}
        </div>
      ) : null}
    </div>
  )
}
