require('dotenv').config()
const express = require('express')
const cors = require('cors')
const crypto = require('crypto')
const fs = require('fs')
const path = require('path')
const { Resend } = require('resend')

const app = express()
app.use(express.json({
  verify: (req, res, buf) => { req.rawBody = buf.toString() },
}))
app.use(cors())

const PORT = process.env.PORT || 9877

// PayPal
const PAYPAL_CLIENT_ID = process.env.PAYPAL_CLIENT_ID
const PAYPAL_CLIENT_SECRET = process.env.PAYPAL_CLIENT_SECRET
const PAYPAL_SANDBOX = process.env.PAYPAL_SANDBOX === 'true'
const PAYPAL_API = PAYPAL_SANDBOX ? 'https://api-m.sandbox.paypal.com' : 'https://api-m.paypal.com'
const PAYPAL_WEBHOOK_ID = process.env.PAYPAL_WEBHOOK_ID

// Chargily Pay
const CHARGILY_SANDBOX = process.env.CHARGILY_SANDBOX !== 'false'
const CHARGILY_API = CHARGILY_SANDBOX ? 'https://pay.chargily.net/test/api/v2' : 'https://pay.chargily.net/api/v2'
const CHARGILY_SECRET_KEY = process.env.CHARGILY_SECRET_KEY
const CHARGILY_WEBHOOK_SECRET = process.env.CHARGILY_WEBHOOK_SECRET

// Resend
const RESEND_API_KEY = process.env.RESEND_API_KEY
const FROM_EMAIL = process.env.FROM_EMAIL || 'noreply@convertx.com'
const resend = RESEND_API_KEY ? new Resend(RESEND_API_KEY) : null

// Admin
const ADMIN_API_KEY = process.env.ADMIN_API_KEY

// URLs
const SERVER_URL = process.env.SERVER_URL || `http://localhost:${PORT}`
const FRONTEND_URL = process.env.FRONTEND_URL || 'http://localhost:3000'

// Paths
const KEYS_DIR = path.resolve(__dirname, '..', 'keys')
const DATA_DIR = path.join(__dirname, 'data')
const TRANSACTIONS_FILE = path.join(DATA_DIR, 'transactions.json')
const USED_KEYS_FILE = path.join(DATA_DIR, 'used-keys.json')
const NOTIFICATIONS_FILE = path.join(DATA_DIR, 'notifications.json')

if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR, { recursive: true })
;[TRANSACTIONS_FILE, USED_KEYS_FILE, NOTIFICATIONS_FILE].forEach(f => {
  if (!fs.existsSync(f)) fs.writeFileSync(f, '[]')
})

const PLANS = {
  pro: { code: 'PR', name: 'Pro', priceUSD: 19, priceDZD: 2000 },
  enterprise: { code: 'EN', name: 'Enterprise', priceUSD: 49, priceDZD: 5000 },
}

function readJSON(file, fallback = []) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')) } catch { return fallback }
}

function writeJSON(file, data) {
  fs.writeFileSync(file, JSON.stringify(data, null, 2))
}

function generateId() {
  return crypto.randomBytes(16).toString('hex')
}

async function getPayPalAccessToken() {
  const auth = Buffer.from(`${PAYPAL_CLIENT_ID}:${PAYPAL_CLIENT_SECRET}`).toString('base64')
  const res = await fetch(`${PAYPAL_API}/v1/oauth2/token`, {
    method: 'POST',
    headers: {
      Authorization: `Basic ${auth}`,
      'Content-Type': 'application/x-www-form-urlencoded',
    },
    body: 'grant_type=client_credentials',
  })
  if (!res.ok) throw new Error(`PayPal auth failed (${res.status})`)
  return (await res.json()).access_token
}

async function createPayPalOrder(amount, description, customId) {
  const token = await getPayPalAccessToken()
  const res = await fetch(`${PAYPAL_API}/v2/checkout/orders`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      intent: 'CAPTURE',
      purchase_units: [{
        description,
        amount: { currency_code: 'USD', value: amount.toFixed(2) },
        custom_id: customId,
      }],
    }),
  })
  if (!res.ok) throw new Error(`PayPal create order failed (${res.status})`)
  return res.json()
}

async function capturePayPalOrder(orderId) {
  const token = await getPayPalAccessToken()
  const res = await fetch(`${PAYPAL_API}/v2/checkout/orders/${orderId}/capture`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
  })
  if (!res.ok) throw new Error(`PayPal capture failed (${res.status})`)
  return res.json()
}

async function createChargilyCheckout(amount, currency, sessionId, metadata) {
  if (!CHARGILY_SECRET_KEY) throw new Error('Chargily secret key not configured')
  const res = await fetch(`${CHARGILY_API}/checkouts`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${CHARGILY_SECRET_KEY}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      amount,
      currency,
      success_url: `${FRONTEND_URL}/payment/result?id=${sessionId}`,
      failure_url: `${FRONTEND_URL}/payment/result?id=${sessionId}&status=failed`,
      webhook_endpoint: `${SERVER_URL}/api/webhooks/payments`,
      metadata,
    }),
  })
  if (!res.ok) throw new Error(`Chargily create checkout failed (${res.status})`)
  return res.json()
}

function assignKey(planCode, email, metadata = {}) {
  const used = readJSON(USED_KEYS_FILE)
  const existing = used.find(u => u.email === email)
  if (existing) return existing.key

  if (!fs.existsSync(KEYS_DIR)) throw new Error('Keys directory not found')

  const keyFiles = fs.readdirSync(KEYS_DIR)
    .filter(f => f.startsWith(`keys-${planCode}-`) && f.endsWith('.txt'))
    .sort()

  if (keyFiles.length === 0) throw new Error(`No key files found for plan: ${planCode}`)

  for (const file of keyFiles) {
    const content = fs.readFileSync(path.join(KEYS_DIR, file), 'utf8').trim()
    if (!content) continue
    const keys = content.split(/\r?\n/)
    const usedSet = new Set(used.map(u => u.key))
    for (const key of keys) {
      const trimmed = key.trim()
      if (trimmed && !usedSet.has(trimmed)) {
        used.push({ key: trimmed, email, plan: planCode, assignedAt: new Date().toISOString(), ...metadata })
        writeJSON(USED_KEYS_FILE, used)
        return trimmed
      }
    }
  }

  throw new Error(`No available keys for plan: ${planCode}`)
}

async function sendLicenseKeyEmail(email, key, planName, userName) {
  if (!resend) {
    console.log(`[EMAIL] Would send key ${key} to ${email}`)
    return
  }

  const html = `<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="font-family:Arial,sans-serif;background:#f5f5f5;margin:0;padding:32px">
<div style="max-width:480px;margin:0 auto;background:white;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.1)">
  <div style="background:linear-gradient(135deg,#4f46e5,#7c3aed);padding:32px;text-align:center">
    <h1 style="color:white;margin:0;font-size:24px">Welcome to ConvertX!</h1>
    <p style="color:rgba(255,255,255,0.8);margin-top:8px">${userName ? 'Hi ' + userName + ',' : ''} Your ${planName} plan is ready</p>
  </div>
  <div style="padding:32px">
    <p style="color:#666;margin:0 0 16px">Here is your license key:</p>
    <div style="background:#f0f0ff;border:2px solid #4f46e5;border-radius:12px;padding:16px;text-align:center;margin-bottom:16px">
      <code style="font-size:18px;font-weight:bold;color:#4f46e5;letter-spacing:2px;word-break:break-all">${key}</code>
    </div>
    <p style="color:#666;font-size:14px;margin:0 0 8px">To activate your license:</p>
    <ol style="color:#666;font-size:14px;padding-left:20px;margin:0">
      <li>Open ConvertX on your device</li>
      <li>Go to Dashboard &rarr; Settings</li>
      <li>Enter your license key</li>
      <li>Enjoy unlimited conversions!</li>
    </ol>
    <hr style="border:none;border-top:1px solid #eee;margin:24px 0">
    <p style="color:#999;font-size:12px;margin:0">Need help? Contact dev@convertx.com</p>
  </div>
</div></body></html>`

  await resend.emails.send({
    from: `ConvertX <${FROM_EMAIL}>`,
    to: [email],
    subject: `Your ConvertX License Key (${planName})`,
    html,
  })
}

function verifyChargilySignature(rawBody, signature) {
  if (!CHARGILY_WEBHOOK_SECRET) {
    console.warn('[CHARGILY] Webhook secret not configured, skipping verification')
    return true
  }
  const expected = crypto
    .createHmac('sha256', CHARGILY_WEBHOOK_SECRET)
    .update(rawBody, 'utf8')
    .digest('base64')
  try {
    return crypto.timingSafeEqual(Buffer.from(expected), Buffer.from(signature))
  } catch {
    return false
  }
}

function activateTransaction(tx, txs, methodExtra = {}) {
  if (!tx || tx.status === 'paid') return false

  const key = assignKey(tx.plan, tx.email, {
    name: tx.name,
    method: tx.method,
    ...methodExtra,
  })

  sendLicenseKeyEmail(tx.email, key, tx.planName, tx.name).catch(err => {
    console.error(`[EMAIL FAILED] for ${tx.email}:`, err.message)
  })

  tx.status = 'paid'
  tx.assignedKey = key
  tx.paidAt = new Date().toISOString()
  writeJSON(TRANSACTIONS_FILE, txs)

  const notifications = readJSON(NOTIFICATIONS_FILE)
  notifications.push({
    name: tx.name, email: tx.email, plan: tx.planName,
    method: tx.method, key,
    notifiedAt: new Date().toISOString(), fulfilled: true,
  })
  writeJSON(NOTIFICATIONS_FILE, notifications)

  console.log(`[ACTIVATED] ${tx.planName} for ${tx.email} via ${tx.method} — key: ${key}`)
  return true
}

// === Routes ===

app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok', timestamp: new Date().toISOString(),
    paypal: !!PAYPAL_CLIENT_ID, chargily: !!CHARGILY_SECRET_KEY, resend: !!resend,
  })
})

app.post('/api/payment/create-checkout', async (req, res) => {
  try {
    const { name, email, plan: planKey, method } = req.body
    if (!name || !email || !planKey || !method) {
      return res.status(400).json({ error: 'Missing required fields: name, email, plan, method' })
    }

    const plan = PLANS[planKey]
    if (!plan) return res.status(400).json({ error: 'Invalid plan' })
    if (!['paypal', 'edahabia', 'cib'].includes(method)) {
      return res.status(400).json({ error: 'Invalid payment method' })
    }

    const sessionId = generateId()

    if (method === 'paypal') {
      const order = await createPayPalOrder(
        plan.priceUSD,
        `ConvertX ${plan.name} Plan`,
        `${email}|${planKey}|${sessionId}`,
      )

      const txs = readJSON(TRANSACTIONS_FILE)
      txs.push({
        id: sessionId, email, name,
        plan: planKey, planName: plan.name,
        method: 'paypal', gateway: 'paypal',
        gatewaySessionId: order.id,
        amount: plan.priceUSD, currency: 'USD',
        status: 'pending',
        createdAt: new Date().toISOString(),
      })
      writeJSON(TRANSACTIONS_FILE, txs)

      return res.json({ gateway: 'paypal', sessionId, orderId: order.id })
    }

    // Edahabia / CIB → Chargily
    const amountCentimes = plan.priceDZD * 100
    const checkout = await createChargilyCheckout(
      amountCentimes, 'dzd', sessionId,
      { email, name, plan: planKey },
    )

    const txs = readJSON(TRANSACTIONS_FILE)
    txs.push({
      id: sessionId, email, name,
      plan: planKey, planName: plan.name,
      method, gateway: 'chargily',
      gatewaySessionId: checkout.id,
      amount: plan.priceDZD, currency: 'DZD',
      status: 'pending',
      createdAt: new Date().toISOString(),
    })
    writeJSON(TRANSACTIONS_FILE, txs)

    res.json({ gateway: 'chargily', sessionId, checkoutUrl: checkout.checkout_url })
  } catch (err) {
    console.error('create-checkout error:', err)
    res.status(500).json({ error: err.message })
  }
})

app.post('/api/payment/paypal-capture', async (req, res) => {
  try {
    const { orderId, sessionId } = req.body
    if (!orderId) return res.status(400).json({ error: 'Missing orderId' })

    const txs = readJSON(TRANSACTIONS_FILE)
    const tx = txs.find(t => t.gatewaySessionId === orderId || t.id === sessionId)

    if (!tx) return res.status(400).json({ error: 'Transaction not found' })
    if (tx.status === 'paid') return res.json({ success: true, alreadyProcessed: true, key: tx.assignedKey })

    const capture = await capturePayPalOrder(orderId)

    if (capture.status === 'COMPLETED') {
      activateTransaction(tx, txs, { orderId, paypalCaptureId: capture.id })
      return res.json({ success: true, key: tx.assignedKey, email: tx.email })
    }

    res.status(400).json({ error: 'PayPal capture not completed', status: capture.status })
  } catch (err) {
    console.error('paypal-capture error:', err)
    res.status(500).json({ error: err.message })
  }
})

app.post('/api/webhooks/payments', (req, res) => {
  const rawBody = req.rawBody || JSON.stringify(req.body)
  const chargilySig = req.headers['signature']
  const isPayPal = !!req.headers['paypal-auth-algo']

  res.status(200).json({ received: true })

  setImmediate(async () => {
    try {
      if (chargilySig) {
        await handleChargilyWebhook(rawBody, chargilySig, req.body)
      } else if (isPayPal) {
        await handlePayPalWebhook(req.body, req.headers)
      }
    } catch (err) {
      console.error('[WEBHOOK] Error:', err)
    }
  })
})

async function handleChargilyWebhook(rawBody, signature, payload) {
  if (!verifyChargilySignature(rawBody, signature)) {
    console.error('[CHARGILY] Invalid webhook signature')
    return
  }

  const checkout = payload
  if (checkout.status !== 'paid') {
    console.log(`[CHARGILY] Checkout ${checkout.id} status: ${checkout.status}, skipping`)
    return
  }

  const txs = readJSON(TRANSACTIONS_FILE)
  const tx = txs.find(t => t.gatewaySessionId === checkout.id)
  if (!tx) {
    console.error(`[CHARGILY] No transaction for checkout ${checkout.id}`)
    return
  }

  activateTransaction(tx, txs, { chargilyCheckoutId: checkout.id })
}

async function handlePayPalWebhook(payload, headers) {
  if (PAYPAL_WEBHOOK_ID) {
    const verified = await verifyPayPalWebhook(payload, headers)
    if (!verified) {
      console.error('[PAYPAL] Webhook verification failed')
      return
    }
  }

  const eventType = payload.event_type
  if (eventType !== 'CHECKOUT.ORDER.APPROVED' && eventType !== 'PAYMENT.CAPTURE.COMPLETED') return

  const resource = payload.resource
  const orderId = resource?.supplementary_data?.related_ids?.order_id || resource?.id

  if (!orderId) return

  const txs = readJSON(TRANSACTIONS_FILE)
  const tx = txs.find(t => t.gatewaySessionId === orderId)
  if (!tx || tx.status === 'paid') return

  try {
    const capture = await capturePayPalOrder(orderId)
    if (capture.status === 'COMPLETED') {
      activateTransaction(tx, txs, { orderId, paypalCaptureId: capture.id })
    }
  } catch (err) {
    console.error(`[PAYPAL] Capture failed for ${orderId}:`, err.message)
  }
}

async function verifyPayPalWebhook(payload, headers) {
  try {
    const token = await getPayPalAccessToken()
    const verificationBody = {
      webhook_id: PAYPAL_WEBHOOK_ID,
      event_body: payload,
      auth_algo: headers['paypal-auth-algo'],
      cert_url: headers['paypal-cert-url'],
      transmission_id: headers['paypal-transmission-id'],
      transmission_sig: headers['paypal-transmission-sig'],
      transmission_time: headers['paypal-transmission-time'],
    }
    const res = await fetch(`${PAYPAL_API}/v1/notifications/verify-webhook-signature`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify(verificationBody),
    })
    const result = await res.json()
    return result.verification_status === 'SUCCESS'
  } catch (err) {
    console.error('[PAYPAL] Webhook verification error:', err.message)
    return false
  }
}

app.get('/api/payment/status', (req, res) => {
  const { id } = req.query
  if (!id) return res.status(400).json({ error: 'Missing id' })

  const txs = readJSON(TRANSACTIONS_FILE)
  const tx = txs.find(t => t.id === id)
  if (!tx) return res.status(404).json({ error: 'Transaction not found' })

  res.json({
    status: tx.status,
    email: tx.email,
    plan: tx.planName,
    method: tx.method,
    amount: tx.amount,
    currency: tx.currency,
    createdAt: tx.createdAt,
    paidAt: tx.paidAt || null,
    key: tx.assignedKey || null,
  })
})

app.post('/api/admin/send-key', async (req, res) => {
  try {
    const apiKey = req.headers.authorization?.replace('Bearer ', '')
    if (!ADMIN_API_KEY || apiKey !== ADMIN_API_KEY) {
      return res.status(401).json({ error: 'Unauthorized' })
    }
    const { email, plan, name } = req.body
    if (!email || !plan) return res.status(400).json({ error: 'Missing email or plan' })

    const planConfig = PLANS[plan]
    if (!planConfig) return res.status(400).json({ error: 'Invalid plan' })

    const key = assignKey(planConfig.code, email, { name: name || '', method: 'admin' })
    await sendLicenseKeyEmail(email, key, planConfig.name, name)

    res.json({ success: true, email, key })
  } catch (err) {
    console.error('Admin send-key error:', err)
    res.status(500).json({ error: err.message })
  }
})

app.get('/api/admin/notifications', (req, res) => {
  const apiKey = req.headers.authorization?.replace('Bearer ', '')
  if (!ADMIN_API_KEY || apiKey !== ADMIN_API_KEY) {
    return res.status(401).json({ error: 'Unauthorized' })
  }
  const notifications = readJSON(NOTIFICATIONS_FILE)
  const used = readJSON(USED_KEYS_FILE)
  res.json({ notifications, assignedKeys: used.length })
})

app.use((req, res) => {
  res.status(404).json({ error: 'Not found' })
})

app.listen(PORT, () => {
  console.log(`ConvertX server running on http://localhost:${PORT}`)
  console.log(`  Keys dir: ${KEYS_DIR}`)
  console.log(`  PayPal API: ${PAYPAL_API} (${PAYPAL_SANDBOX ? 'sandbox' : 'production'})`)
  console.log(`  Chargily API: ${CHARGILY_API} (${CHARGILY_SANDBOX ? 'test' : 'live'})`)
  console.log(`  Resend: ${resend ? 'configured' : 'NOT configured'}`)
  console.log(`  Admin API: ${ADMIN_API_KEY ? 'protected' : 'NOT set'}`)
  console.log(`  SERVER_URL: ${SERVER_URL}`)
  console.log(`  FRONTEND_URL: ${FRONTEND_URL}`)
})
