// history comes from REST, new messages come over the websocket
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ListingImage } from '../components/ListingCard'
import { formatPrice, formatTime } from '../constants'
import { useRealtime } from '../realtime'

export default function Messages() {
  const { partnerId: partnerParam } = useParams()
  const partnerId = partnerParam ? Number(partnerParam) : null
  const [searchParams] = useSearchParams()
  const listingId = searchParams.get('listing') ? Number(searchParams.get('listing')) : null
  const { user } = useAuth()
  const { connected, send, subscribe, unread, setActiveChat } = useRealtime()
  const navigate = useNavigate()

  const [conversations, setConversations] = useState([])
  const [messages, setMessages] = useState([])
  const [partnerName, setPartnerName] = useState('')
  const [listing, setListing] = useState(null)
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const listRef = useRef(null)

  const loadConversations = useCallback(() => {
    api('/messages/conversations').then(setConversations).catch((err) => setError(err.message))
  }, [])

  useEffect(loadConversations, [loadConversations])

  useEffect(() => {
    setActiveChat(partnerId)
    setMessages([])
    setPartnerName('')
    if (partnerId == null) return
    if (partnerId === user.id) {
      navigate('/messages', { replace: true })
      return
    }
    api(`/messages/with/${partnerId}`).then(setMessages).catch((err) => setError(err.message))
    api(`/users/${partnerId}`).then((u) => setPartnerName(u.username)).catch(() => setPartnerName(`User #${partnerId}`))
    return () => setActiveChat(null)
  }, [partnerId, user.id, setActiveChat, navigate])

  // opened from a listing page
  useEffect(() => {
    setListing(null)
    if (!listingId) return
    api(`/listings/${listingId}`)
      .then((l) => {
        setListing(l)
        setText((t) => t || `Hi! Is "${l.title}" still available?`)
      })
      .catch(() => {})
  }, [listingId])

  useEffect(
    () =>
      subscribe((event) => {
        if (event.type !== 'message') return
        const m = event.message
        const inThisChat =
          (m.sender_id === partnerId && m.receiver_id === user.id) ||
          (m.sender_id === user.id && m.receiver_id === partnerId)
        if (inThisChat) setMessages((list) => (list.some((x) => x.id === m.id) ? list : [...list, m]))
        loadConversations()
      }),
    [subscribe, partnerId, user.id, loadConversations],
  )

  useEffect(() => {
    // scroll only the message list, not the page
    const el = listRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages])

  const submit = (e) => {
    e.preventDefault()
    const content = text.trim()
    if (!content) return
    if (!send({ type: 'message', to: partnerId, content, listing_id: listingId })) {
      setError('Not connected. Reconnecting…')
      return
    }
    setText('')
    setError('')
  }

  const partner = conversations.find((c) => c.partner_id === partnerId)

  return (
    <div className="chat">
      <aside className="chat-list">
        <h2>Inbox</h2>
        {conversations.length === 0 && <p className="muted small pad">No conversations yet. Open a listing and press "Message seller".</p>}
        {conversations.map((c) => (
          <Link key={c.partner_id} to={`/messages/${c.partner_id}`} className={`chat-item ${c.partner_id === partnerId ? 'active' : ''}`}>
            <div className="avatar">{c.partner_name[0].toUpperCase()}</div>
            <div className="grow ellipsis">
              <strong>{c.partner_name}</strong>
              <div className="muted small ellipsis">
                {c.last_message.sender_id === user.id ? 'You: ' : ''}{c.last_message.content}
              </div>
            </div>
            {unread[c.partner_id] > 0 && <span className="badge">{unread[c.partner_id]}</span>}
          </Link>
        ))}
      </aside>

      <section className="chat-main">
        {partnerId == null ? (
          <p className="empty">Select a conversation.</p>
        ) : (
          <>
            <header className="chat-head">
              <div className="avatar">{(partnerName || '?')[0].toUpperCase()}</div>
              <div>
                <strong>{partnerName}</strong>
                {partner && <div className="muted small">{partner.online ? 'online' : 'offline'}</div>}
              </div>
            </header>
            {listing && (
              <Link to={`/listings/${listing.id}`} className="chat-listing">
                <ListingImage listing={listing} className="thumb" />
                <div>
                  <strong>{listing.title}</strong>
                  <div className="muted small">{formatPrice(listing.price)}{listing.status === 'sold' && ' · Sold'}</div>
                </div>
              </Link>
            )}
            <div className="chat-messages" ref={listRef}>
              {messages.length === 0 && <p className="muted small center">No messages yet</p>}
              {messages.map((m) => (
                <div key={m.id} className={`bubble ${m.sender_id === user.id ? 'mine' : 'theirs'}`}>
                  {m.listing_id && m.listing_id !== listingId && (
                    <Link to={`/listings/${m.listing_id}`} className="bubble-ref">about listing #{m.listing_id}</Link>
                  )}
                  <span>{m.content}</span>
                  <time>{formatTime(m.created_at)}</time>
                </div>
              ))}
            </div>
            {error && <p className="error pad">{error}</p>}
            <form className="chat-input" onSubmit={submit}>
              <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Write a message…" maxLength={2000} autoFocus />
              <button className="btn" disabled={!connected || !text.trim()}>Send</button>
            </form>
          </>
        )}
      </section>
    </div>
  )
}
