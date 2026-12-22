import { Link } from 'react-router-dom'
import { CATEGORIES, CONDITIONS, formatPrice } from '../constants'

export function ListingImage({ listing, className = '' }) {
  if (listing.image_url) {
    return <img className={`listing-img ${className}`} src={listing.image_url} alt={listing.title} />
  }
  return <div className={`listing-img placeholder ${className}`}>{CATEGORIES[listing.category] ?? 'No photo'}</div>
}

export default function ListingCard({ listing }) {
  const sold = listing.status === 'sold'
  return (
    <Link to={`/listings/${listing.id}`} className={`listing-card ${sold ? 'is-sold' : ''}`}>
      <div className="listing-img-wrap">
        <ListingImage listing={listing} />
        {sold && <span className="sold-tag">SOLD</span>}
      </div>
      <div className="listing-body">
        <span className="price">{formatPrice(listing.price)}</span>
        <span className="listing-title ellipsis">{listing.title}</span>
        <span className="muted small">{listing.size} · {CONDITIONS[listing.condition]}</span>
      </div>
    </Link>
  )
}
