// BlockBridge Voice API v1 — quick start for Node.js 22+ (no dependencies).
// Creates a temporary device key, verifies a Minecraft (Java Edition) account through a
// game address, prints the Minecraft servers that account is on, then exits.
//   node quickstart.mjs <MinecraftName>
//   BB_VOICE_URL overrides the endpoint (default: the public BlockBridge voice endpoint).
import { generateKeyPairSync, sign } from 'node:crypto'

const url = process.env.BB_VOICE_URL || 'wss://voice.blockbrg.com/voice/v1/ws'
const nick = process.argv[2] || ''
if (!/^[A-Za-z0-9_]{3,16}$/.test(nick)) {
  console.error('usage: node quickstart.mjs <MinecraftName>')
  process.exit(2)
}

// Device key: ECDSA P-256. This example keeps it in memory only and registers it
// with remember:false, so nothing is stored on either side. A real client stores it.
const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' })
const pub = publicKey.export({ type: 'spki', format: 'der' }).toString('base64url')

// The signed host comes from the URL we connect to, never from the BlockBridge server.
// URL.host is lowercase and includes the port only when it is not the default one.
const host = new URL(url).host
const ws = new WebSocket(url) // Node's WebSocket sends no Origin header, which a mod must not send
const send = (msg) => ws.send(JSON.stringify(msg))
let isDone = false

ws.onopen = () => send({ t: 'auth', v: 1, client: 'mod', mod: 'QuickStart', ver: '1.0.0', fresh: true })

ws.onmessage = (event) => {
  if (typeof event.data !== 'string') return // binary audio frames are not used here
  console.log('<- ' + event.data)
  const msg = JSON.parse(event.data)
  switch (msg.t) {
    case 'challenge': {
      const text = 'bb-voice-v1|' + host + '|' + msg.nonce
      const sig = sign('sha256', Buffer.from(text), { key: privateKey, dsaEncoding: 'ieee-p1363' }) // 64 bytes, not DER
      send({ t: 'sign', sig: sig.toString('base64url'), pub, remember: false })
      break
    }
    case 'keyok':
      send({ t: 'vauth', nick })
      break
    case 'vauth':
      console.log('Join this address in Minecraft (Java Edition): ' + msg.host + ' (expires in ' + msg.ttl + ' s)')
      break
    case 'vseen':
      console.log('First join received. Join the same address once more.')
      break
    case 'servers':
      console.log('Minecraft servers: ' + (msg.s.map((s) => s.n).join(', ') || '(none)'))
      isDone = true
      ws.close(1000)
      break
    case 'nickbad':
    case 'vauthoff':
      ws.close(1000)
      break
  }
}

// Refused before the WebSocket opened (HTTP 403, 404, 429) or no network: Node.js may report
// only 'error' here, without 'close', so handle both.
ws.onerror = (event) => {
  if (isDone) return
  console.error('closed: ' + (event.message || 'the connection was refused'))
  process.exit(1)
}

ws.onclose = (event) => {
  if (!isDone) console.error('closed: ' + event.code + ' ' + event.reason)
  process.exit(isDone ? 0 : 1)
}
