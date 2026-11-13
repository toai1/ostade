'use client'

import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { applyDocumentLang, getLang, setLang as persistLang } from './locale'
import { FR } from './locales/fr'
import { AR } from './locales/ar'

const MAPS = { fr: FR, ar: AR }
const I18nContext = createContext(null)

// Strings that contain dynamic values cannot be looked up by exact match.
// Each rule receives the captured groups and returns the translated text.
const RULES = [
  {
    re: /^(\d+)-day free trial for new accounts$/,
    fr: (n) => `Essai gratuit de ${n} jours pour les nouveaux comptes`,
    ar: (n) => `تجربة مجانية ${n} أيام للحسابات الجديدة`,
  },
  {
    re: /^(\d+) posts?$/,
    fr: (n) => `${n} publication${Number(n) > 1 ? 's' : ''}`,
    ar: (n) => `${n} منشور`,
  },
  {
    re: /^(\d+) comments?$/,
    fr: (n) => `${n} commentaire${Number(n) > 1 ? 's' : ''}`,
    ar: (n) => `${n} تعليق`,
  },
  {
    re: /^(\d+) files? ready(.*)$/,
    fr: (n, rest) => `${n} fichier${Number(n) > 1 ? 's' : ''} prêt${Number(n) > 1 ? 's' : ''}${rest}`,
    ar: (n, rest) => `${n} ملف جاهز${rest}`,
  },
  {
    re: /^(\d+) file\(s\)(.*)$/,
    fr: (n, rest) => `${n} fichier(s)${rest}`,
    ar: (n, rest) => `${n} ملف${rest}`,
  },
  {
    re: /^(\d+) items? overlap in this view\. Open an item marked$/,
    fr: (n) => `${n} élément${Number(n) > 1 ? 's' : ''} se chevauche${Number(n) > 1 ? 'nt' : ''} dans cette vue. Ouvrez un élément marqué`,
    ar: (n) => `يوجد ${n} عنصر متداخل في هذا العرض. افتح عنصرًا يحمل علامة`,
  },
  {
    re: /^\+(\d+) more$/,
    fr: (n) => `+${n} de plus`,
    ar: (n) => `+${n} أخرى`,
  },
  {
    re: /^(\d+) unread$/,
    fr: (n) => `${n} non lu${Number(n) > 1 ? 's' : ''}`,
    ar: (n) => `${n} غير مقروء`,
  },
  {
    re: /^Published by (.+)$/,
    fr: (name) => `Publié par ${name}`,
    ar: (name) => `نشر بواسطة ${name}`,
  },
  {
    re: /^Delete "(.+)" from this device\?$/,
    fr: (name) => `Supprimer « ${name} » de cet appareil ?`,
    ar: (name) => `حذف «${name}» من هذا الجهاز؟`,
  },
  {
    re: /^Delete "(.+)"\?$/,
    fr: (name) => `Supprimer « ${name} » ?`,
    ar: (name) => `حذف «${name}»؟`,
  },
  {
    re: /^Remove "(.+)" from your schedule\?$/,
    fr: (name) => `Retirer « ${name} » de votre agenda ?`,
    ar: (name) => `إزالة «${name}» من جدولك؟`,
  },
  {
    re: /^· Bar (.+)$/,
    fr: (value) => `· Barreau ${value}`,
    ar: (value) => `· نقابة ${value}`,
  },
  {
    re: /^(.+) · Bar (.+)$/,
    fr: (head, value) => `${head} · Barreau ${value}`,
    ar: (head, value) => `${head} · نقابة ${value}`,
  },
  {
    re: /^(.+) \(you\)$/,
    fr: (name) => `${name} (vous)`,
    ar: (name) => `${name} (أنت)`,
  },
  {
    re: /^File too large\. Maximum size for (.+) plan is (\d+)MB$/,
    fr: (plan, mb) => `Fichier trop volumineux. La taille maximale pour l’offre ${plan} est de ${mb} Mo.`,
    ar: (plan, mb) => `الملف كبير جدًا. الحد الأقصى لحجم الملف في خطة ${plan} هو ${mb} ميغابايت.`,
  },
  {
    re: /^Daily limit reached\. Upgrade to (.+) for more conversions\.$/,
    fr: (plan) => `Limite quotidienne atteinte. Passez à l’offre ${plan} pour plus de conversions.`,
    ar: (plan) => `تم بلوغ الحد اليومي. قم بالترقية إلى ${plan} للمزيد من التحويلات.`,
  },
  {
    re: /^Request failed \((\d+)\)$/,
    fr: (code) => `Échec de la requête (${code})`,
    ar: (code) => `فشل الطلب (${code})`,
  },
  {
    re: /^([\d][\d,.\s]*) DZD$/,
    fr: (amount) => `${amount} DZD`,
    ar: (amount) => `${amount} د.ج`,
  },
  {
    re: /^Ostade will warn you (.+) with an in-app alert and a desktop notification while the app is running\.$/,
    fr: (when, map) =>
      `Ostade vous préviendra ${map?.[when] || when} avec une alerte dans l’application et une notification sur le bureau tant que l’application est ouverte.`,
    ar: (when, map) =>
      `سينبّهك Ostade ${map?.[when] || when} عبر تنبيه داخل التطبيق وإشعار على سطح المكتب أثناء تشغيل التطبيق.`,
  },
]

export function translateString(source, lang) {
  if (!source || lang === 'en') return source
  const map = MAPS[lang]
  if (!map) return source
  const leading = source.match(/^\s*/)[0]
  const trailing = source.match(/\s*$/)[0]
  const trimmed = source.trim()
  if (!trimmed) return source

  let translated = map[trimmed]
  if (!translated) {
    for (const rule of RULES) {
      const match = trimmed.match(rule.re)
      if (match) {
        translated = rule[lang](...match.slice(1), map)
        break
      }
    }
  }
  if (!translated) return source
  return `${leading}${translated}${trailing}`
}

// Kept outside the component so switching language never mistakes the
// already-translated text for the original English source.
const originals = new WeakMap()
const applied = new WeakMap()

function skipElement(element) {
  if (!element) return true
  return !!element.closest('[data-no-translate],script,style,textarea,code,pre,[contenteditable="true"]')
}

function skipAttributes(element) {
  if (!element) return true
  return !!element.closest('[data-no-translate],script,style,code,pre,[contenteditable="true"]')
}

function translateTextNode(node, lang, originalsMap, appliedMap) {
  const element = node.parentElement
  if (skipElement(element)) return
  const raw = node.nodeValue
  if (raw == null) return

  if (appliedMap.get(node) !== raw) {
    originalsMap.set(node, raw)
    appliedMap.delete(node)
  }
  const source = originalsMap.get(node)
  if (source == null) return

  const target = translateString(source, lang)
  if (target === raw) {
    appliedMap.delete(node)
    return
  }
  appliedMap.set(node, target)
  node.nodeValue = target
}

const ATTRS = ['placeholder', 'title', 'aria-label', 'alt']

function translateAttributes(element, lang, originalsMap, appliedMap) {
  if (skipAttributes(element)) return
  let store = originalsMap.get(element)
  if (!store) {
    store = new Map()
    originalsMap.set(element, store)
  }
  let written = appliedMap.get(element)
  if (!written) {
    written = new Map()
    appliedMap.set(element, written)
  }

  for (const attr of ATTRS) {
    if (!element.hasAttribute(attr)) continue
    const raw = element.getAttribute(attr)
    if (written.get(attr) !== raw) {
      store.set(attr, raw)
      written.delete(attr)
    }
    const source = store.get(attr)
    if (source == null) continue
    const target = translateString(source, lang)
    if (target !== raw) {
      written.set(attr, target)
      element.setAttribute(attr, target)
    }
  }
}

function translateTree(root, lang, originalsMap, appliedMap) {
  if (!root) return
  if (root.nodeType === Node.TEXT_NODE) {
    translateTextNode(root, lang, originalsMap, appliedMap)
    return
  }
  if (root.nodeType !== Node.ELEMENT_NODE && root.nodeType !== Node.DOCUMENT_FRAGMENT_NODE) return
  if (root.nodeType === Node.ELEMENT_NODE) translateAttributes(root, lang, originalsMap, appliedMap)

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, null)
  let current = walker.nextNode()
  while (current) {
    if (current.nodeType === Node.TEXT_NODE) translateTextNode(current, lang, originalsMap, appliedMap)
    else translateAttributes(current, lang, originalsMap, appliedMap)
    current = walker.nextNode()
  }
}

function DomTranslator({ lang }) {
  useEffect(() => {
    if (typeof document === 'undefined') return undefined
    const run = () => translateTree(document.body, lang, originals, applied)
    run()

    const observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        if (mutation.type === 'characterData') {
          translateTextNode(mutation.target, lang, originals, applied)
        } else if (mutation.type === 'childList') {
          mutation.addedNodes.forEach((node) => translateTree(node, lang, originals, applied))
        } else if (mutation.type === 'attributes') {
          translateAttributes(mutation.target, lang, originals, applied)
        }
      }
    })

    observer.observe(document.body, {
      subtree: true,
      childList: true,
      characterData: true,
      attributeFilter: ATTRS,
    })

    return () => observer.disconnect()
  }, [lang])

  return null
}

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState('en')

  useEffect(() => {
    const initial = getLang()
    applyDocumentLang(initial)
    setLangState(initial)
    const onChange = (event) => setLangState(event.detail || getLang())
    window.addEventListener('mizan-lang', onChange)
    return () => window.removeEventListener('mizan-lang', onChange)
  }, [])

  const value = useMemo(
    () => ({
      lang,
      dir: lang === 'ar' ? 'rtl' : 'ltr',
      setLang: (next) => setLangState(persistLang(next)),
      t: (source, vars) => {
        let text = translateString(source, lang)
        if (vars) {
          for (const [key, val] of Object.entries(vars)) text = text.replaceAll(`{${key}}`, String(val))
        }
        return text
      },
    }),
    [lang]
  )

  return (
    <I18nContext.Provider value={value}>
      {children}
      <DomTranslator lang={lang} />
    </I18nContext.Provider>
  )
}

export function useI18n() {
  return useContext(I18nContext) || { lang: 'en', dir: 'ltr', setLang: () => {}, t: (value) => value }
}
