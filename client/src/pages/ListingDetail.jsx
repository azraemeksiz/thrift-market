import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ListingImage } from '../components/ListingCard'
import { CATEGORIES, CONDITIONS, formatDate, formatPrice } from '../constants'

export default function ListingDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [listing, setListing] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api(`/listings/${id}`).then(setListing).catch((err) => setError(err.message))
  }, [id])

  if (error && !listing) return <p className="error">{error}</p>
  if (!listing) return <p className="muted">Loading…</p>

  const isOwner = user?.id === listing.seller_id
  const isActive = listing.status === 'active'

  const buy = async () => {
    if (!confirm(`Buy "${listing.title}" for ${formatPrice(listing.price)}?`)) return
    setBusy(true)
    setError('')
    try {
      await api('/orders', { method: 'POST', body: { listing_id: listing.id } })
      setListing({ ...listing, status: 'sold' })
      setNotice('Purchase successful! You can find it under Orders.')
    } catch (err) {
      setError(err.message)
      if (err.status === 409) setListing({ ...listing, status: 'sold' })
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!confirm('Delete this listing?')) return
    try {
      await api(`/listings/${listing.id}`, { method: 'DELETE' })
      navigate('/my-listings')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <Link to="/" className="back">← All items</Link>
      <div className="detail">
        <div className="detail-img-wrap">
          <ListingImage listing={listing} />
          {!isActive && <span className="sold-tag">SOLD</span>}
        </div>
        <div className="detail-info">
          <h1>{listing.title}</h1>
          <div className="price big">{formatPrice(listing.price)}</div>

          <dl className="specs">
            <div><dt>Size</dt><dd>{listing.size}</dd></div>
            <div><dt>Condition</dt><dd>{CONDITIONS[listing.condition]}</dd></div>
            <div><dt>Category</dt><dd>{CATEGORIES[listing.category]}</dd></div>
            <div><dt>Listed</dt><dd>{formatDate(listing.created_at)}</dd></div>
          </dl>

          {listing.description && <p className="description">{listing.description}</p>}

          {notice && <p className="success">{notice}</p>}
          {error && <p className="error">{error}</p>}

          <div className="actions">
            {!user && isActive && (
              <Link className="btn btn-block" to="/login" state={{ from: `/listings/${id}` }}>Log in to buy</Link>
            )}
            {user && !isOwner && isActive && (
              <button className="btn btn-block" onClick={buy} disabled={busy}>Buy now</button>
            )}
            {user && !isOwner && (
              <Link className="btn btn-secondary btn-block" to={`/messages/${listing.seller_id}?listing=${listing.id}`}>
                Message seller
              </Link>
            )}
            {isOwner && isActive && (
              <div className="inline">
                <Link className="btn btn-secondary" to={`/listings/${listing.id}/edit`}>Edit listing</Link>
                <button className="btn btn-danger" onClick={remove}>Delete</button>
              </div>
            )}
            {!isActive && !notice && <p className="muted">This item has been sold.</p>}
          </div>

          <div className="seller">
            <div className="avatar">{listing.seller_name[0].toUpperCase()}</div>
            <div>
              <strong>{listing.seller_name}</strong>
              <div className="muted small">{isOwner ? 'This is your listing' : 'Seller'}</div>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
