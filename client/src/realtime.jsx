// One websocket to the Message Service (/ws) while logged in.
// Pages listen with subscribe(fn). Reconnects after 1s, 2s, 4s ... max 10s.
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from './auth'

const RealtimeContext = createContext(null)

export function RealtimeProvider({ children }) {
  const { token, user } = useAuth()
  const navigate = useNavigate()
  const wsRef = useRef(null)
  const listenersRef = useRef(new Set())
  const activeChatRef = useRef(null)
  const [connected, setConnected] = useState(false)
  const [unread, setUnread] = useState({}) // partnerId -> number of unread messages
  const [toasts, setToasts] = useState([])

  const pushToast = useCallback((title, text, link, kind = '') => {
    const id = crypto.randomUUID()
    setToasts((t) => [...t, { id, title, text, link, kind }])
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 6000)
  }, [])

  useEffect(() => {
    if (!token || !user) return
    let stopped = false
    let retry = 0
    let timer

    function handleEvent(event) {
      listenersRef.current.forEach((fn) => fn(event))

      if (event.type === 'message') {
        const m = event.message
        const fromOther = m.sender_id !== user.id
        if (fromOther && activeChatRef.current !== m.sender_id) {
          setUnread((u) => ({ ...u, [m.sender_id]: (u[m.sender_id] || 0) + 1 }))
          pushToast(`New message from ${m.sender_name}`, m.content, `/messages/${m.sender_id}`)
        }
      } else if (event.type === 'notification' && event.event === 'listing_sold') {
        pushToast('Item sold', `${event.data.buyer_name} bought "${event.data.listing_title}"`, '/orders?tab=sales')
      } else if (event.type === 'error') {
        pushToast('Error', event.detail, null, 'error')
      }
    }

    function connect() {
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(`${protocol}://${window.location.host}/ws?token=${encodeURIComponent(token)}`)
      wsRef.current = ws
      ws.onopen = () => {
        retry = 0
        setConnected(true)
      }
      ws.onmessage = (e) => handleEvent(JSON.parse(e.data))
      ws.onclose = () => {
        setConnected(false)
        wsRef.current = null
        if (stopped) return
        timer = setTimeout(connect, Math.min(1000 * 2 ** retry, 10000))
        retry++
      }
    }

    connect()
    return () => {
      stopped = true
      clearTimeout(timer)
      wsRef.current?.close()
      setConnected(false)
      setUnread({})
    }
  }, [token, user, pushToast])

  const send = useCallback((payload) => {
    const ws = wsRef.current
    if (ws?.readyState !== WebSocket.OPEN) return false
    ws.send(JSON.stringify(payload))
    return true
  }, [])

  const subscribe = useCallback((fn) => {
    listenersRef.current.add(fn)
    return () => listenersRef.current.delete(fn)
  }, [])

  // messages of the open chat are not counted as unread
  const setActiveChat = useCallback((partnerId) => {
    activeChatRef.current = partnerId
    if (partnerId != null) setUnread((u) => ({ ...u, [partnerId]: 0 }))
  }, [])

  const totalUnread = Object.values(unread).reduce((a, b) => a + b, 0)

  return (
    <RealtimeContext.Provider value={{ connected, send, subscribe, unread, totalUnread, setActiveChat }}>
      {children}
      <div className="toasts">
        {toasts.map((t) => (
          <button
            key={t.id}
            className={`toast ${t.kind}`}
            onClick={() => {
              setToasts((all) => all.filter((x) => x.id !== t.id))
              if (t.link) navigate(t.link)
            }}
          >
            <strong>{t.title}</strong>
            <span>{t.text}</span>
          </button>
        ))}
      </div>
    </RealtimeContext.Provider>
  )
}

export const useRealtime = () => useContext(RealtimeContext)
